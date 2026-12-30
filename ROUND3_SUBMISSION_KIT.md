# OpenVerse '26 — Round 3 Submission Kit (Team Rockstars)

Use this checklist to submit cleanly on **CampusCode → OpenVerse '26 → Round 3**.

---

## 1. Google Drive Folder Checklist
Create a single folder named `TraceLock_Rockstars_OpenVerse26_Round3` and upload:
- `TraceLock_OpenVerse26_Round2_Report.pdf` (your 12-page report)
- Your **Demo Video** (`.mp4`, 2–3 minutes — record following the script below)
- `screenshots/` — copy the 6 PNGs from `report_assets/` (`shot_01` through `shot_06`) + `sample_receipt.json`

Set folder sharing to: **Anyone with the link → Viewer**.

---

## 2. Two-Minute Demo Video Script (Simple & Natural)

- **0:00 – 0:20 (Intro & Problem):**  
  *"Hi everyone, we're Team Rockstars from Vignan University — Shaik Fouzia Firdouz and Shaik Mujahid Basha. AI tools can generate full repos in minutes, so static code and commit graphs no longer prove a student understands what they built. We built TraceLock — a 5-minute, execution-verified code comprehension check."*
- **0:20 – 0:45 (Tab 01 — AST Map):**  
  Click **Analyze Repository**. Show the 5 parsed files (`paypulse_ledger`), ranked scores (`ledger.py` #1 at `20.4`), the **fixed role tags** (`state-flow`, `auth-boundary`, `integrity-log`, `api-route`, `policy-logic`), and the SVG dependency graph.
- **0:45 – 1:10 (Tab 02 — Fault Sandbox):**  
  Click **Proceed to Fault Injection**. Show the unified diff (`balance < total_debit` → `balance < amount`) and the real test transition from **Baseline PASS (6 tests)** to **FAIL (`test_insufficient_funds_includes_fee`)**.
- **1:10 – 1:40 (Tab 03 — Trace Defense & Live Fix):**  
  Select answers `A`, `B`, `B` for Q1–Q3. Show the optional hint toggle, fix line 47 in the editor back to `total_debit`, and click **Run Sandbox & Sign Receipt**.
- **1:40 – 2:10 (Tab 04 — Receipt & Verify Hash):**  
  Show `100/100 VERIFIED`, the SHA-256 + HMAC-SHA256 hashes, and `OK` on all 6 tests. Click **Simulate 1-Byte Tamper** to show the red **TAMPER DETECTED** banner, then click **Reset to Valid Receipt** to show the green **VALID RECEIPT** banner.
- **2:10 – 2:25 (CLI Test & Close):**  
  Briefly run `python test_tracelock.py` in your NexusCode IDE terminal showing all 5 stages passing (`100%` fault kill rate). Thank the judges!

---

## 3. Ready-to-Paste "Note for Organizer"

> Team Rockstars (Vignan University) — Shaik Fouzia Firdouz (Leader) & Shaik Mujahid Basha.
>
> TraceLock is a working, zero-dependency Python MVP that verifies real code comprehension through AST dependency mapping, subtle fault injection in a disposable sandbox, counterfactual call-path questions (answer keys hidden server-side), live patch testing, and SHA-256 + HMAC-SHA256 signed receipts with instant tamper detection.
>
> Updates from Round 2 to Round 3:
> 1. Fixed the AST role-tag heuristic we flagged on Page 10 of our Round 2 report (now weights module/class/function names above imports: `ledger.py` -> `state-flow`, `api.py` -> `api-route`, `fees.py` -> `policy-logic`, `auth.py` -> `auth-boundary`, `audit.py` -> `integrity-log`).
> 2. Added cloud deployment support (`HOST`/`PORT`, `render.yaml`, `Procfile`, `TRACELOCK_BASE_URL`) for the live demo link.
> 3. Run locally anytime with zero pip installs: `python test_tracelock.py` and `python server.py` (bundled with `sample_repos/paypulse_ledger` so judges can test immediately).

---

## 4. Push to GitHub & Open in NexusCode IDE

```bash
cd C:\Users\yasin\.gemini\antigravity\scratch\tracelock
git status
# Create an empty public repo on GitHub named "tracelock", then run:
git remote add origin https://github.com/<YOUR_USERNAME>/tracelock.git
git branch -M main
git push -u origin main
```

Then open **NexusCode IDE** → **Clone / Import** your GitHub URL (or open the local folder directly) and run `python test_tracelock.py` and `python server.py`.
