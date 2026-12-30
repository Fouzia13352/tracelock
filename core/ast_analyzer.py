"""Real Python AST & dependency graph analyzer for load-bearing module discovery."""
from __future__ import annotations

import ast
import os
from dataclasses import dataclass, field
from pathlib import Path

CRITICAL_KEYWORDS = {
    "auth", "token", "verify", "secret", "role", "password", "hmac", "sign",
    "ledger", "balance", "transfer", "debit", "credit", "fee", "limit",
    "payment", "api", "route", "post", "audit", "hash", "chain",
}

SKIP_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules", ".pytest_cache", "dist", "build"}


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
    """Estimate McCabe cyclomatic complexity of a function/method AST node."""
    score = 1
    for child in ast.walk(node):
        if isinstance(child, (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp)):
            score += 1
        elif isinstance(child, ast.BoolOp):
            score += max(1, len(child.values) - 1)
        elif isinstance(child, ast.comprehension):
            score += 1 + len(child.ifs)
    return score


def _classify_role(
    mod_name: str,
    func_names: list[str] | str = "",
    class_names: list[str] | None = None,
    source_slice: str = "",
) -> str:
    """Classify module/function role using weighted identity signals (name > classes/functions > body)."""
    role_keywords: dict[str, tuple[str, ...]] = {
        "auth-boundary": ("auth", "token", "hmac", "role", "password", "login", "verify_token", "sign_token"),
        "api-route": ("api", "route", "handler", "endpoint", "controller", "post_", "get_", "put_", "delete_"),
        "integrity-log": ("audit", "hash", "chain", "verify_chain", "receipt", "signature"),
        "state-flow": ("ledger", "balance", "state", "transfer", "debit", "credit", "account"),
        "policy-logic": ("fee", "limit", "price", "calc", "rate", "quota", "discount"),
    }

    funcs_text = func_names if isinstance(func_names, str) else " ".join(func_names)
    classes_text = " ".join(class_names or [])

    primary = f"{mod_name}".lower()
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


def analyze_repository(repo_path: str | Path, top_k: int = 5) -> dict:
    """Parse all Python source files and return AST metrics, dependency graph, and top critical modules."""
    root = Path(repo_path).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Repository path not found: {root}")

    py_files: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            if fname.endswith(".py"):
                py_files.append(Path(dirpath) / fname)

    modules: dict[str, dict] = {}
    functions: list[FunctionInfo] = []
    import_edges: list[dict] = []
    source_files: dict[str, str] = {}
    test_files: list[str] = []

    known_modules = {p.stem for p in py_files}

    for fpath in py_files:
        rel = fpath.relative_to(root).as_posix()
        mod_name = fpath.stem
        is_test = mod_name.startswith("test_") or mod_name.endswith("_test")
        if is_test:
            test_files.append(rel)

        src = fpath.read_text(encoding="utf-8", errors="replace")
        source_files[rel] = src
        tree = ast.parse(src, filename=rel)

        imports: set[str] = set()
        classes: list[str] = []
        mod_funcs: list[str] = []

        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    base = alias.name.split(".")[0]
                    if base in known_modules and base != mod_name:
                        imports.add(base)
            elif isinstance(node, ast.ImportFrom) and node.module:
                base = node.module.split(".")[0]
                if base in known_modules and base != mod_name:
                    imports.add(base)
            elif isinstance(node, ast.ClassDef):
                classes.append(node.name)

        # Collect top-level functions and class methods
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
            "role_tag": _classify_role(mod_name, sorted(set(mod_funcs)), classes, ""),
        }

    # Compute fan-in (excluding test files for structural centrality, also track total fan-in)
    for edge in import_edges:
        if edge["target"] in modules:
            if not edge["is_test"]:
                modules[edge["target"]]["fan_in"] += 1

    # Score non-test modules for "load-bearing" criticality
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
        entry = {**mod, "criticality_score": score, "keyword_hits": kw_hits}
        scored_modules.append(entry)

    scored_modules.sort(key=lambda m: m["criticality_score"], reverse=True)
    critical_modules = scored_modules[:top_k]

    # Build function-level internal call edges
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

    # Reverse call lookup: who calls each function
    reverse_callers: dict[str, list[str]] = {}
    for ce in call_edges:
        reverse_callers.setdefault(ce["target"], []).append(ce["source"])

    return {
        "repo_name": root.name,
        "repo_path": str(root),
        "total_files": len(py_files),
        "source_file_count": len(py_files) - len(test_files),
        "test_files": test_files,
        "total_lines": sum(m["lines"] for m in modules.values() if not m["is_test"]),
        "total_functions": len(functions),
        "modules": list(modules.values()),
        "critical_modules": critical_modules,
        "import_edges": import_edges,
        "call_edges": call_edges,
        "reverse_callers": reverse_callers,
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
                "callers": reverse_callers.get(f"{fi.module}.{fi.name}", []),
            }
            for fi in sorted(functions, key=lambda x: (-x.complexity, x.module, x.line))
        ],
    }
