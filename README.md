# TraceLock — Execution-Verified Code Comprehension Platform

**OpenVerse '26 · Round 3 Final Demo**  
**Team Rockstars · Vignan University**  
- **Team Leader:** Shaik Fouzia Firdouz
- **Team Member:** Shaik Mujahid Basha

TraceLock converts a Python repository into a personalized **5-minute live debugging defense** and outputs a **tamper-evident SHA-256 + HMAC-SHA256 signed Comprehension Receipt**.

Instead of asking *"Did you use AI?"*, TraceLock proves *"Can you trace, debug, and safely modify the exact code you shipped?"*

---

## Run Locally or Inside NexusCode IDE (Zero Dependencies)

Requires **Python 3.10+** (standard library only — no `pip install` or API keys needed).

```bash
git clone <YOUR_GITHUB_REPO_URL>
cd tracelock
python test_tracelock.py   # Verifies all 5 stages end to end
python server.py           # Starts web app at http://127.0.0.1:8765
```

To open in **NexusCode IDE**: open the cloned `tracelock` folder in your workspace and run the two commands above in the integrated terminal.

---

## Deploy Live Demo (Render Free Tier)

This repository includes `render.yaml`, `Procfile`, and `requirements.txt` for one-click cloud hosting:
1. Push this repository to GitHub.
2. Go to [render.com](https://render.com) → **New +** → **Web Service** → connect your GitHub repo (or use **Blueprint** to auto-read `render.yaml`).
3. Render automatically runs `python test_tracelock.py` during build and starts `python server.py` on `0.0.0.0:$PORT`.
4. Copy the generated `https://tracelock-xxxx.onrender.com` URL as your **Live Demo link** for Round 3.

---

## Automated Verification (`python test_tracelock.py`)

Verifies all 5 pipeline stages:
1. **AST & Dependency Mapping:** Parses Python files with `ast`, ranks load-bearing modules, and assigns role tags using weighted identity scoring (`module name > classes/functions > body`).
2. **Baseline Sandbox Run:** Executes all 6 unit tests on `sample_repos/paypulse_ledger` in a clean disposable temporary directory.
3. **Fault Injection (100% Kill Rate):** Injects all 3 built-in subtle bugs (`F-LEDGER-FEE-BYPASS`, `F-AUTH-EXPIRY-FLIP`, `F-FEES-MIN-DROP`), verifies each breaks real tests, and confirms restored patches pass again.
4. **Counterfactual Trace Engine:** Generates 3 call-path impact questions and verifies both perfect (`3/3`) and partial (`2/3`) grading.
5. **Cryptographic Receipt & Tamper Detection:** Verifies valid receipts pass and detects both a 1-point payload score edit and a 1-character signature flip.

## What Changed From Round 2 → Round 3

- **Fixed AST Role-Tag Heuristic** (documented on Page 10 of our Round 2 report): `core/ast_analyzer.py` now weights module, class, and function names above imports so `ledger.py` tags as `state-flow`, `api.py` as `api-route`, `fees.py` as `policy-logic`, `auth.py` as `auth-boundary`, and `audit.py` as `integrity-log`.
- **Cloud-Ready Deployment:** `server.py` now binds `HOST` (`0.0.0.0` default) and `PORT` env vars, plus `render.yaml`, `Procfile`, and `TRACELOCK_BASE_URL` support in `core/receipt.py`.
- **Clean GitHub Repo:** Added `.gitignore`, removed temporary browser artifacts, and added the Round 3 submission kit.

## Built Today vs. Production Roadmap

- **Built & Working Today:** Python AST & dependency graph analyzer, weighted criticality & role classification, 3 semantic fault injections + generic guard-flip fallback, isolated ephemeral temp-dir subprocess sandbox (sanitized env, path-traversal guard, 8s timeout), 3-question counterfactual trace engine (answer keys stripped server-side), live patch editor & test re-runner, SHA-256 + HMAC-SHA256 signed JSON receipt, deterministic visual digest matrix SVG, and live 1-byte tamper verifier.
- **Production Roadmap:** Multi-language `tree-sitter` parsing (JS/TS/Go/Java), hardened Docker/E2B microVM sandboxes with zero network egress and cgroups, Ed25519 asymmetric public-key signing, standard scannable QR codes with a hosted verification registry, and CampusCode / LMS / ATS integrations.
