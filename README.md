# TraceLock v2 — Execution-Verified Code Comprehension Platform

**OpenVerse '26 · Round 3 Final Demo**  
**Team Rockstars · Vignan University** (Shaik Fouzia Firdouz & Shaik Mujahid Basha)  
**Live Demo:** https://tracelock-rgow.onrender.com/

TraceLock converts a **Python** or **JavaScript/TypeScript** repository into a personalized **5-minute live debugging defense** and outputs an **Ed25519 public-key–signed Comprehension Receipt**.

Instead of asking *"Did you use AI?"*, TraceLock proves *"Can you trace, debug, and safely modify the exact code you shipped?"*

## What's New in v2 (Addressing All 7 Core Engineering Areas)

1. **Hardened Sandbox Security (`core/sandbox.py`, `Dockerfile.sandbox`):**
   - Full Docker container runner (`--network=none`, `--read-only`, `--cpus=0.5`, `--memory=128m`, `--pids-limit=64`, `--cap-drop=ALL`, non-root user) when Docker is available.
   - Guarded disposable fallback when Docker isn't present: socket-level outbound network blocker, sanitized env (no secret leaks), path-traversal rejection, 8s timeout, read-only source guarantee, and automatic cleanup.
   - Live **"Run Self-Test"** button in the UI (`POST /api/security-check`) verifying all 4 probes live.
2. **Multi-Language Intelligent Analysis (`core/ast_analyzer.py`):**
   - Supports **Python AST** (`paypulse_ledger`) AND **JavaScript/TypeScript** (`cartguard_js`, using `node --test`).
   - Detects **entry points**, traces multi-hop BFS **execution paths**, and assigns weighted business-logic roles + impact descriptions.
3. **Harder-to-Fake Reasoning Defense (`core/trace_engine.py`):**
   - 5 distinct question types: **counterfactual reversal**, **concrete execution trace**, **bug diagnosis**, **adaptive follow-up**, and **patch consequence**.
   - Optional short technical rationale checked for concrete invariant facts (never penalizing writing style). Answer keys stay strictly server-side.
4. **Explainable Rubric & Evidence Confidence (`core/receipt.py`):**
   - Transparent 100-point rubric (`35%` trace, `15%` diagnosis/follow-up, `35%` live patch, `10%` patch consequence + rationale, `5%` baseline fault confirmation).
   - Separates **Technical Score (0–100)** from **Evidence Confidence** (`HIGH`/`MEDIUM`/`LOW`).
5. **Ed25519 Public-Key Verification (`core/ed25519.py`, `GET /api/public-key`):**
   - Pure-Python RFC 8032 **Ed25519** signing (verified against Test Vector 1, zero external deps!) + SHA-256 + Git commit SHA + assessment config + test summary.
   - Standalone **Public Verify** tab with server public key, receipt ID lookup, shareable verify link, and honest scope disclaimer (*"Proves what assessment was performed and recorded — not who typed the original repository."*).
6. **Reproducible Evaluation Benchmark (`eval_benchmark.py`):**
   - Measures real local metrics across both Python and JavaScript sample repos (no invented user claims).
7. **Responsive, Story-Driven UI/UX (`web/`):**
   - Live progress stepper, sample repo switcher pills, execution-path explorer, live security drawer, itemized rubric bars, and full mobile/desktop responsiveness.

## Run Locally or in NexusCode IDE (Zero Dependencies)

```bash
git clone https://github.com/Fouzia13352/tracelock.git
cd tracelock
python test_tracelock.py   # Runs RFC 8032 Ed25519 + security + Python + JS checks
python eval_benchmark.py   # Runs reproducible Python + JS benchmark metrics
python server.py           # Starts app at http://127.0.0.1:8765
```

For Docker-isolated sandbox mode locally:
```bash
docker build -f Dockerfile.sandbox -t tracelock-sandbox:latest .
python server.py
```
