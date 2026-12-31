"""Multi-language static analyzer (Python AST + JavaScript/TypeScript parser) with execution-path tracing."""
from __future__ import annotations

import ast
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

CRITICAL_KEYWORDS = {
    "auth", "token", "verify", "secret", "role", "password", "hmac", "sign", "session", "validate",
    "ledger", "balance", "transfer", "debit", "credit", "fee", "limit", "discount", "tax", "total",
    "payment", "checkout", "stock", "inventory", "reserve", "api", "route", "post", "audit", "hash", "chain",
}

ROLE_IMPACT = {
    "auth-boundary": "Guards access control and session validity; faults risk unauthorized execution.",
    "api-route": "Entry-point handler orchestrating downstream validation, state, and policy calls.",
    "state-flow": "Mutates core balances or inventory state; faults corrupt consistency invariants.",
    "policy-logic": "Computes pricing, fees, taxes, or limits; faults cause financial or policy drift.",
    "integrity-log": "Records tamper-evident audit trails; faults break verifiability and forensics.",
    "core-logic": "Contains primary application logic and conditional branching.",
}

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", "dist", "build", "report_assets", "DRIVE_UPLOAD_FOLDER"}
JS_EXTS = {".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx"}


@dataclass
class FunctionInfo:
    name: str
    module: str
    file: str
    line: int
    end_line: int
    complexity: int
    calls: list[str] = field(default_factory=list)
    args: list[str] = field(default_factory=list)
    role_tag: str = "core-logic"


def _cyclomatic_complexity(node: ast.AST) -> int:
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(1, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            score += 1 + len(child.ifs)
    return score


def _js_complexity(body: str) -> int:
    return 1 + len(re.findall(r"\b(?:if|else if|for|while|case|catch)\b|&&|\|\||\?", body))


def _classify_role(
    mod_name: str,
    func_names: list[str] | str = "",
    class_names: list[str] | None = None,
    source_slice: str = "",
) -> str:
    """Weighted identity classifier: module name (5) > classes/functions (3) > body slice (1)."""
    role_keywords: dict[str, tuple[str, ...]] = {
        "auth-boundary": ("auth", "token", "hmac", "role", "password", "login", "session", "validate_session", "verify_token", "sign_token"),
        "api-route": ("api", "route", "handler", "endpoint", "controller", "checkout", "post_", "get_", "processcheckout"),
        "integrity-log": ("audit", "hash", "chain", "verify_chain", "receipt", "signature"),
        "state-flow": ("ledger", "balance", "state", "transfer", "debit", "credit", "account", "inventory", "stock", "reserve"),
        "policy-logic": ("fee", "limit", "price", "pricing", "calc", "rate", "quota", "discount", "tax", "total"),
    }
    funcs_text = func_names if isinstance(func_names, str) else " ".join(func_names)
    classes_text = " ".join(class_names or [])
    primary = mod_name.lower()
    secondary = f"{classes_text} {funcs_text}".lower()
    body = source_slice[:220].lower()

    best_role = "core-logic"
    best_score = 0
    for role, keywords in role_keywords.items():
        score = 0
        for kw in keywords:
            if kw in primary:
                score += 5
            if kw in secondary:
                score += 3
            if kw in body:
                score += 1
        if score > best_score:
            best_score = score
            best_role = role
    return best_role


def _extract_call_name(call_node: ast.Call) -> str | None:
    if isinstance(call_node.func, ast.Name):
        return call_node.func.id
    if isinstance(call_node.func, ast.Attribute):
        return call_node.func.attr
    return None


def _trace_execution_paths(entry_points: list[str], call_edges: list[dict], max_paths: int = 4) -> list[list[str]]:
    """Trace multi-hop BFS execution paths starting from detected entry-point functions."""
    adj: dict[str, list[str]] = {}
    for edge in call_edges:
        adj.setdefault(edge["source"], []).append(edge["target"])

    paths: list[list[str]] = []
    for entry in entry_points:
        queue: list[list[str]] = [[entry]]
        while queue and len(paths) < max_paths:
            path = queue.pop(0)
            last = path[-1]
            nxt = [t for t in adj.get(last, []) if t not in path]
            if not nxt:
                if len(path) >= 2:
                    paths.append(path)
            else:
                for target in nxt[:3]:
                    if len(path) < 5:
                        queue.append([*path, target])
                    elif len(path) >= 2:
                        paths.append(path)
    return paths


def _analyze_python_repo(root: Path, py_files: list[Path], top_k: int) -> dict:
    modules: dict[str, dict] = {}
    functions: list[FunctionInfo] = []
    import_edges: list[dict] = []
    test_files: list[str] = []
    known_modules = {p.stem for p in py_files}

    for fpath in py_files:
        rel = fpath.relative_to(root).as_posix()
        mod_name = fpath.stem
        is_test = mod_name.startswith("test_") or mod_name.endswith("_test")
        if is_test:
            test_files.append(rel)

        src = fpath.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=rel)

        imports: set[str] = set()
        classes: list[str] = []
        mod_funcs: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for part in alias.name.split("."):
                        if part in known_modules and part != mod_name:
                            imports.add(part)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    parts = [p for p in node.module.split(".") if p]
                    tail = parts[-1] if parts else ""
                    if tail in known_modules and tail != mod_name:
                        imports.add(tail)
                    else:
                        for part in parts:
                            if part in known_modules and part != mod_name:
                                imports.add(part)
                for alias in node.names:
                    if alias.name in known_modules and alias.name != mod_name:
                        imports.add(alias.name)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)

        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                calls = sorted({c for c in (_extract_call_name(n) for n in ast.walk(node) if isinstance(n, ast.Call)) if c})
                mod_funcs.append(node.name)
                if not is_test:
                    lines = src.splitlines()
                    snippet = "\n".join(lines[node.lineno - 1:min(len(lines), node.lineno + 6)])
                    functions.append(FunctionInfo(
                        name=node.name,
                        module=mod_name,
                        file=rel,
                        line=node.lineno,
                        end_line=getattr(node, "end_lineno", node.lineno),
                        complexity=_cyclomatic_complexity(node),
                        calls=calls,
                        args=[a.arg for a in node.args.args if a.arg != "self"],
                        role_tag=_classify_role(node.name, [node.name], None, snippet),
                    ))

        for target in sorted(imports):
            import_edges.append({"source": mod_name, "target": target, "is_test": is_test})

        role = _classify_role(mod_name, sorted(set(mod_funcs)), classes, "")
        modules[mod_name] = {
            "name": mod_name,
            "file": rel,
            "is_test": is_test,
            "lines": len(src.splitlines()),
            "imports": sorted(imports),
            "classes": classes,
            "functions": sorted(set(mod_funcs)),
            "fan_in": 0,
            "fan_out": len(imports),
            "complexity": sum(f.complexity for f in functions if f.module == mod_name),
            "role_tag": role,
            "business_impact": ROLE_IMPACT.get(role, ROLE_IMPACT["core-logic"]),
        }

    return _finalize_analysis(root, "python", py_files, test_files, modules, functions, import_edges, top_k)


def _analyze_js_repo(root: Path, js_files: list[Path], top_k: int) -> dict:
    modules: dict[str, dict] = {}
    functions: list[FunctionInfo] = []
    import_edges: list[dict] = []
    test_files: list[str] = []
    known_modules = {p.name.split(".")[0] for p in js_files if ".test." not in p.name and ".spec." not in p.name}

    func_re = re.compile(r"(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)\s*\(([^)]*)\)")
    imp_re = re.compile(r"""(?:import\s+.*?\s+from\s+|require\s*\(\s*)['"]\.\/([^'"]+)['"]""")
    call_re = re.compile(r"\b([A-Za-z_]\w*)\s*\(")

    for fpath in js_files:
        rel = fpath.relative_to(root).as_posix()
        is_test = ".test." in fpath.name or ".spec." in fpath.name or fpath.stem.startswith("test_")
        mod_name = fpath.stem if is_test else fpath.name.split(".")[0]
        if is_test:
            test_files.append(rel)

        src = fpath.read_text(encoding="utf-8", errors="replace")
        imports: set[str] = set()
        for m in imp_re.finditer(src):
            target = Path(m.group(1)).name.split(".")[0]
            if target in known_modules and target != mod_name:
                imports.add(target)

        mod_funcs: list[str] = []
        lines = src.splitlines()
        for idx, line in enumerate(lines, start=1):
            fm = func_re.search(line)
            if fm:
                fname = fm.group(1)
                args = [a.strip().split("=")[0].strip() for a in fm.group(2).split(",") if a.strip()]
                mod_funcs.append(fname)
                if not is_test:
                    slice_body = "\n".join(lines[idx - 1:min(len(lines), idx + 20)])
                    calls = sorted({c for c in call_re.findall(slice_body) if c not in {fname, "if", "for", "while", "catch", "switch", "Number", "Math", "Error"}})
                    functions.append(FunctionInfo(
                        name=fname,
                        module=mod_name,
                        file=rel,
                        line=idx,
                        end_line=min(len(lines), idx + 15),
                        complexity=_js_complexity(slice_body),
                        calls=calls,
                        args=args,
                        role_tag=_classify_role(fname, [fname], None, slice_body),
                    ))

        for target in sorted(imports):
            import_edges.append({"source": mod_name, "target": target, "is_test": is_test})

        role = _classify_role(mod_name, sorted(set(mod_funcs)), None, "")
        modules[mod_name] = {
            "name": mod_name,
            "file": rel,
            "is_test": is_test,
            "lines": len(lines),
            "imports": sorted(imports),
            "classes": [],
            "functions": sorted(set(mod_funcs)),
            "fan_in": 0,
            "fan_out": len(imports),
            "complexity": sum(f.complexity for f in functions if f.module == mod_name),
            "role_tag": role,
            "business_impact": ROLE_IMPACT.get(role, ROLE_IMPACT["core-logic"]),
        }

    return _finalize_analysis(root, "javascript", js_files, test_files, modules, functions, import_edges, top_k)


def _finalize_analysis(
    root: Path,
    language: str,
    all_files: list[Path],
    test_files: list[str],
    modules: dict[str, dict],
    functions: list[FunctionInfo],
    import_edges: list[dict],
    top_k: int,
) -> dict:
    for edge in import_edges:
        if edge["target"] in modules and not edge["is_test"]:
            modules[edge["target"]]["fan_in"] += 1

    scored_modules = []
    for mod in modules.values():
        if mod["is_test"]:
            continue
        kw_hits = sum(1 for kw in CRITICAL_KEYWORDS if kw in (mod["name"] + " " + " ".join(mod["functions"])).lower())
        score = round(
            mod["fan_in"] * 3.0
            + mod["fan_out"] * 1.5
            + mod["complexity"] * 0.9
            + min(kw_hits, 6) * 1.2,
            2,
        )
        scored_modules.append({**mod, "criticality_score": score, "keyword_hits": kw_hits})
    scored_modules.sort(key=lambda m: m["criticality_score"], reverse=True)
    critical_modules = scored_modules[:top_k]

    internal_func_map: dict[str, list[str]] = {}
    for fi in functions:
        internal_func_map.setdefault(fi.name, []).append(f"{fi.module}.{fi.name}")

    call_edges = []
    seen_calls = set()
    for fi in functions:
        src_id = f"{fi.module}.{fi.name}"
        for callee in fi.calls:
            if callee in internal_func_map:
                for dst_id in internal_func_map[callee]:
                    if dst_id != src_id and (src_id, dst_id) not in seen_calls:
                        seen_calls.add((src_id, dst_id))
                        call_edges.append({"source": src_id, "target": dst_id})

    reverse_callers: dict[str, list[str]] = {}
    for ce in call_edges:
        reverse_callers.setdefault(ce["target"], []).append(ce["source"])

    # Detect entry points: functions with outgoing calls and zero internal callers (or api-route role)
    all_func_ids = [f"{fi.module}.{fi.name}" for fi in functions]
    entry_points = [
        f"{fi.module}.{fi.name}"
        for fi in functions
        if (not reverse_callers.get(f"{fi.module}.{fi.name}") and any(e["source"] == f"{fi.module}.{fi.name}" for e in call_edges))
        or fi.role_tag == "api-route"
    ]
    if not entry_points and all_func_ids:
        entry_points = all_func_ids[:2]
    entry_points = list(dict.fromkeys(entry_points))
    execution_paths = _trace_execution_paths(entry_points, call_edges, max_paths=4)

    return {
        "repo_name": root.name,
        "repo_path": str(root),
        "language": language,
        "total_files": len(all_files),
        "source_file_count": len(all_files) - len(test_files),
        "test_files": test_files,
        "total_lines": sum(m["lines"] for m in modules.values() if not m["is_test"]),
        "total_functions": len(functions),
        "modules": list(modules.values()),
        "critical_modules": critical_modules,
        "import_edges": import_edges,
        "call_edges": call_edges,
        "reverse_callers": reverse_callers,
        "entry_points": entry_points,
        "execution_paths": execution_paths,
        "functions": [
            {
                "id": f"{fi.module}.{fi.name}",
                "name": fi.name,
                "module": fi.module,
                "file": fi.file,
                "line": fi.line,
                "end_line": fi.end_line,
                "complexity": fi.complexity,
                "args": fi.args,
                "calls": fi.calls,
                "role_tag": fi.role_tag,
                "business_impact": ROLE_IMPACT.get(fi.role_tag, ROLE_IMPACT["core-logic"]),
                "callers": reverse_callers.get(f"{fi.module}.{fi.name}", []),
            }
            for fi in sorted(functions, key=lambda x: (-x.complexity, x.module, x.line))
        ],
    }


def analyze_repository(repo_path: str | Path, top_k: int = 5) -> dict:
    """Auto-detect Python or JavaScript/TypeScript repository and perform static analysis + path tracing."""
    root = Path(repo_path).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Repository path not found: {root}")

    py_files: list[Path] = []
    js_files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            p = Path(dirpath) / fname
            if p.suffix == ".py":
                py_files.append(p)
            elif p.suffix in JS_EXTS:
                js_files.append(p)

    if py_files:
        return _analyze_python_repo(root, py_files, top_k)
    if js_files:
        return _analyze_js_repo(root, js_files, top_k)
    raise ValueError("No supported Python (.py) or JavaScript/TypeScript (.js/.mjs/.ts) files found.")
