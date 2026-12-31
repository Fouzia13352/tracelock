"""Generates the unified TraceLock v2 Round 3 Final Report PDF (13 A4 pages) for OpenVerse '26 — Team Rockstars."""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "report_assets"
TOTAL_PAGES = 13


def img_uri(name: str) -> str:
    p = ASSETS / name
    if not p.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def icon_square(size: int = 76) -> str:
    r = round(size * 0.22)
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">'
        f'<rect width="100" height="100" rx="{round(r * 100 / size)}" fill="#0D0F12"/>'
        f'<g transform="skewX(-15) translate(22,0)">'
        f'<rect x="14" y="21" width="13" height="58" rx="3" fill="#FFFFFF"/>'
        f'<rect x="35" y="21" width="13" height="58" rx="3" fill="#6E63FF"/>'
        f'<rect x="56" y="21" width="13" height="58" rx="3" fill="#8CD600"/>'
        f'</g></svg>'
    )


def t3_hdr(label: str) -> str:
    return (
        f'<div class="t3-hdr">'
        f'<span class="t3-kicker">{label}</span>'
        f'<span class="t3-hdr-right">OpenVerse \'26 &middot; Round 3 Final Report</span>'
        f'</div>'
    )


def t3_ftr(page: int) -> str:
    return (
        f'<div class="t3-ftr">'
        f'<span>TraceLock v2 &middot; Team Rockstars (Vignan University)</span>'
        f'<span>Page <b>{page}</b> of {TOTAL_PAGES}</span>'
        f'</div>'
    )


def build_html() -> str:
    rec_path = ASSETS / "sample_receipt.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    r_id = rec["payload"]["receipt_id"] if rec else "TL-20261231-30610415"
    r_issued = rec["payload"]["issued_at_utc"] if rec else ""
    r_commit = rec["payload"]["git_commit_sha"] if rec else "8f3a19e"
    r_sha = rec["payload_sha256"] if rec else ""
    r_ed = rec["signature_ed25519"] if rec else ""
    r_kid = rec["public_key_id"] if rec else ""
    r_matrix = rec["fingerprint_svg"] if rec else ""

    s_empty = img_uri("v2_01_empty_state.png")
    s_nr = img_uri("v3_nr_analyze_top.png")
    s_py = img_uri("v2_03_py_ast_security.png")
    s_js = img_uri("v2_04_js_ast.png")
    s_trace = img_uri("v2_06_trace_editor_feedback.png")
    s_rec = img_uri("v2_07_ed25519_receipt.png")
    s_bad = img_uri("v2_08_public_verify_tamper.png")
    s_ok = img_uri("v2_09_public_verify_valid.png")

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>TraceLock v2 - OpenVerse '26 Round 3 Final Report (Team Rockstars)</title>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    color: #161E2E; background: #FFFFFF;
    font-size: 9.6pt; line-height: 1.42;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}
  .page {{
    width: 210mm; height: 297mm; padding: 13mm 17mm 12mm 17mm;
    display: flex; flex-direction: column;
    page-break-after: always; overflow: hidden; background: #FFFFFF;
  }}
  .page:last-child {{ page-break-after: auto; }}
  .t3-hdr {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 8px; padding-bottom: 4px; border-bottom: 1px solid #E6EAF0;
  }}
  .t3-kicker {{ font-size: 8.2pt; font-weight: 700; color: #6E63FF; letter-spacing: 0.08em; text-transform: uppercase; }}
  .t3-hdr-right {{ font-size: 8pt; color: #626C7D; }}
  .body {{ flex: 1; min-height: 0; }}
  .t3-ftr {{
    display: flex; justify-content: space-between; align-items: center;
    border-top: 1px solid #DFE4EC; padding-top: 5px; margin-top: auto;
    font-size: 8.1pt; color: #667080;
  }}
  .t3-ftr b {{ color: #0E1529; }}
  h1.t3-title {{ margin: 3px 0 3px; font-size: 21.5pt; font-weight: 800; color: #0C1324; line-height: 1.15; letter-spacing: -0.02em; }}
  .t3-sub {{ margin: 0 0 8px; font-size: 9.5pt; color: #4E5A6E; font-style: italic; }}
  .green-bar {{ height: 7px; width: 100%; background: #A2DB24; margin: 0 0 11px; border-radius: 1px; }}
  h2 {{ margin: 9.5px 0 4px; font-size: 10.9pt; font-weight: 700; color: #0E1529; }}
  p {{ margin: 0 0 6px; font-size: 9.4pt; line-height: 1.42; color: #222B3B; }}
  ul, ol {{ margin: 2px 0 7px; padding-left: 18px; }}
  li {{ margin-bottom: 3px; font-size: 9.1pt; line-height: 1.37; color: #222B3B; }}
  code {{ font-family: Consolas, "Courier New", monospace; font-size: 8pt; background: #F0F3F7; color: #162338; padding: 0.5px 3.5px; border-radius: 2px; }}
  table {{ width: 100%; border-collapse: collapse; margin: 5px 0 8px; font-size: 8.4pt; line-height: 1.33; }}
  th {{ background: #F2F4F8; color: #0E1529; font-weight: 700; text-align: left; padding: 5px 6.5px; border: 1px solid #C9D0DC; font-size: 8pt; }}
  td {{ padding: 4.5px 6.5px; border: 1px solid #C9D0DC; vertical-align: top; color: #222B3B; }}
  .callout {{ background: #F5F7FA; border-left: 4px solid #6E63FF; padding: 7.5px 11px; margin: 6px 0 8px; font-size: 9pt; color: #1A2233; }}
  .callout.lime {{ background: #F5FBE7; border-left-color: #84C200; }}
  .callout.dark {{ background: #0C1428; color: #EEF2F8; border-left-color: #A2DB24; }}
  .callout.dark code {{ background: rgba(255,255,255,0.14); color: #C2F24B; }}
  .code-blk {{ font-family: Consolas, "Courier New", monospace; font-size: 7.3pt; line-height: 1.36; background: #F4F6F9; color: #182235; border: 1px solid #C9D0DC; padding: 7px 9px; white-space: pre-wrap; word-break: break-word; margin: 4px 0 7px; }}
  figure {{ margin: 4px 0 7px; padding: 4px; border: 1px solid #CDD4DF; background: #FAFBFD; }}
  figure img {{ display: block; width: auto; max-width: 100%; max-height: 92mm; height: auto; margin: 0 auto; border: 1px solid #E2E6ED; }}
  figure.half img {{ max-height: 45mm; }}
  figcaption {{ margin-top: 3px; font-size: 7.9pt; color: #4A5568; line-height: 1.3; }}
  figcaption b {{ color: #0C1324; }}
  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 9px; margin: 4px 0; }}
  .box {{ border: 1px solid #CDD4DF; padding: 7px 10px; background: #FFFFFF; }}
  .box h3 {{ margin: 0 0 2px; font-size: 9.4pt; color: #0E1529; }}
  .box p {{ margin: 0; font-size: 8.7pt; line-height: 1.35; }}
  .phase {{ display: grid; grid-template-columns: 104px 1fr; gap: 9px; padding: 6.5px 9px; border: 1px solid #CFD5E0; border-left: 4px solid #6E63FF; background: #FAFBFD; margin-bottom: 6px; }}
  .phase.done {{ border-left-color: #84C200; background: #F8FCF0; }}
  .phase-tag {{ font-size: 7.9pt; font-weight: 800; color: #0E1529; text-transform: uppercase; letter-spacing: 0.05em; }}
  .phase-sub {{ font-size: 7.5pt; color: #5B6678; margin-top: 1px; }}
  .phase-body h3 {{ margin: 0 0 2px; font-size: 9.5pt; color: #0C1324; }}
  .phase-body p {{ margin: 0; font-size: 8.5pt; line-height: 1.35; color: #263142; }}
  .cover-center {{ flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; padding-top: 12mm; text-align: center; }}
  .cover-dark-card {{ width: 100%; background: #0C1428; color: #FFFFFF; padding: 17px 22px 18px; margin: 8mm 0 5mm; border-radius: 3px; }}
  .cd-lbl {{ font-size: 8.2pt; font-weight: 700; color: #A2DB24; letter-spacing: 0.14em; text-transform: uppercase; margin: 0 0 2px; }}
  .cd-val {{ font-size: 16pt; font-weight: 700; color: #FFFFFF; margin: 0 0 11px; }}
  .cd-val.last {{ margin-bottom: 0; }}
  .cover-toc {{ width: 100%; text-align: left; border: 1px solid #CFD5E0; background: #FAFBFD; padding: 8px 13px; margin-top: 4mm; }}
  .cover-toc-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 2px 20px; font-size: 8.2pt; color: #2D384B; }}
  .cover-toc-grid div {{ display: flex; justify-content: space-between; border-bottom: 1px dotted #CFD5E0; padding: 2px 0; }}
  .src-note {{ font-size: 7.4pt; color: #5D6778; margin-top: 4px; line-height: 1.32; }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER ==================== -->
<section class="page">
  <div style="text-align:right;font-size:8.3pt;color:#626C7D;">OpenVerse '26 &middot; Final Project Report (Round 3)</div>
  <div class="cover-center">
    {icon_square(84)}
    <div style="margin-top:8px;font-size:10.5pt;font-weight:700;color:#6E63FF;">CampusCode</div>
    <h1 style="margin:6px 0 8px;font-size:31pt;font-weight:800;color:#0C1324;letter-spacing:-0.025em;">OpenVerse '26</h1>
    <div style="font-size:8pt;font-weight:700;color:#0E1529;letter-spacing:0.12em;text-transform:uppercase;margin-bottom:3px;">Project Title</div>
    <div style="font-size:13.8pt;font-weight:700;color:#11192D;margin-bottom:7px;">TraceLock v2 &nbsp;|&nbsp; Execution-Backed Code Comprehension Platform</div>
    <div style="font-size:11pt;font-weight:700;color:#6E63FF;letter-spacing:0.1em;text-transform:uppercase;">Final Demo Report &mdash; Idea to Final Testing</div>

    <div class="cover-dark-card">
      <div class="cd-lbl">Team Name</div>
      <div class="cd-val">Rockstars</div>
      <div class="cd-lbl">Leader Name</div>
      <div class="cd-val">Shaik Fouzia Firdouz</div>
      <div class="cd-lbl">College Name</div>
      <div class="cd-val last">Vignan University</div>
    </div>

    <div style="font-size:9.9pt;color:#273142;margin-bottom:4mm;">
      <b>Team members:</b> Shaik Fouzia Firdouz, Shaik Mujahid Basha<br/>
      <span style="font-size:8.7pt;color:#4E5A6E;">Live Demo: <b>https://tracelock-rgow.onrender.com/</b> &nbsp;&middot;&nbsp; GitHub: <b>github.com/Fouzia13352/tracelock</b></span>
    </div>

    <div class="cover-toc">
      <div style="font-size:7.8pt;font-weight:700;color:#0C1324;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:3px;">Report Contents (13 Pages &mdash; Round 3 Final Edition)</div>
      <div class="cover-toc-grid">
        <div><span>01. Problem &amp; Existing Solutions</span><b>p. 2</b></div>
        <div><span>07. Zero-Dep Stack &amp; Ed25519</span><b>p. 7</b></div>
        <div><span>02. Our Solution &amp; Scoring Rubric</span><b>p. 3</b></div>
        <div><span>08. Live UI: Empty &amp; NeuroRoute</span><b>p. 8</b></div>
        <div><span>03. Journey: Idea to Final Testing</span><b>p. 4</b></div>
        <div><span>09. Live UI: Python, Security &amp; JS</span><b>p. 9</b></div>
        <div><span>04. How It Works (Python &amp; JS)</span><b>p. 5</b></div>
        <div><span>10. Live UI: Trace, Editor &amp; Receipt</span><b>p. 10</b></div>
        <div><span>05. Key Features &amp; API Surface</span><b>p. 6</b></div>
        <div><span>11. Public Verify &amp; Problems Faced</span><b>p. 11</b></div>
        <div><span>06. Final Testing, Benchmarks &amp; Team</span><b>p. 12</b></div>
        <div><span>12. Thank You &amp; Submission Links</span><b>p. 13</b></div>
      </div>
    </div>
  </div>
  {t3_ftr(1)}
</section>

<!-- ==================== PAGE 2: PROBLEM & EXISTING SOLUTIONS ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 01 PROBLEM & EXISTING SOLUTIONS")}
  <div class="body">
    <h1 class="t3-title">Problem Statement &amp; Existing Solutions</h1>
    <p class="t3-sub">Why static repositories, commit graphs, and READMEs no longer give reliable evidence of understanding.</p>
    <div class="green-bar"></div>
    <p style="font-size:9.9pt;font-weight:600;color:#0E1529;margin-bottom:7px;">
      AI coding tools can generate complete, working web apps and backend repositories in minutes. Colleges, hackathon judges, and recruiters can no longer tell whether a student understands the software they submitted just by reading GitHub repos or commit graphs.
    </p>
    <h2>Who faces this problem?</h2>
    <ul>
      <li><b>Professors and lab examiners:</b> A single department often grades 150 to 400+ projects per semester, far too many for deep 15 to 20 minute vivas with every student.</li>
      <li><b>Hackathon judges and recruiters:</b> A demo assembled by prompting AI looks just as polished on paper as one debugged and understood thoroughly by a student.</li>
      <li><b>Honest builders:</b> Students who genuinely understand their code get buried in the crowd or wrongly flagged by unreliable AI-style detectors.</li>
    </ul>
    <h2>Why current industry data makes this urgent</h2>
    <ul>
      <li><b>Stack Overflow Developer Survey (2025):</b> 84% of developers use or plan to use AI tools, and 51% of professionals use them daily. Yet 46% distrust AI accuracy, <b>66%</b> cite solutions that are <i>"almost right, but not quite"</i> as their top frustration, and 45.2% say debugging AI code can take longer than writing it from scratch.</li>
      <li><b>GitHub Octoverse (2025):</b> Nearly 80% of new GitHub developers used Copilot within their first week, and 693,867 new repositories imported LLM SDKs in a single year (up 178% year over year).</li>
    </ul>
    <h2>Existing solutions and why they fall short</h2>
    <table>
      <tr><th style="width:27%;">Existing Approach</th><th style="width:17%;">Uses Real Repo?</th><th style="width:15%;">Runs Code?</th><th style="width:41%;">Why It Fails</th></tr>
      <tr><td>AI code detectors</td><td>Partially</td><td>No</td><td>Guess authorship from writing style; high false positives and easy workarounds.</td></tr>
      <tr><td>Plagiarism checkers (MOSS)</td><td>Yes</td><td>No</td><td>Only measure copy-paste overlap; AI produces unique phrasing every run.</td></tr>
      <tr><td>DSA platforms (LeetCode)</td><td>No</td><td>Yes</td><td>Test memorized puzzles disconnected from the student's actual project.</td></tr>
      <tr><td>Webcam proctoring</td><td>No</td><td>No</td><td>Invasive; watches behavior rather than giving evidence of understanding.</td></tr>
      <tr><td>Manual 1-on-1 viva</td><td>Yes</td><td>Sometimes</td><td>Accurate, but takes ~100 hours for 300 submissions at 20 minutes each.</td></tr>
      <tr><td><b>TraceLock v2 (Ours)</b></td><td><b>Yes</b></td><td><b>Yes</b></td><td><b>5-min repo-specific defense with Ed25519-signed execution evidence.</b></td></tr>
    </table>
    <p class="src-note">Sources: Stack Overflow Developer Survey 2025 (stackoverflow.co); GitHub Octoverse Report 2025 (github.com/octoverse).</p>
  </div>
  {t3_ftr(2)}
</section>

<!-- ==================== PAGE 3: OUR SOLUTION & SCORING ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 02 OUR SOLUTION & SCORING")}
  <div class="body">
    <h1 class="t3-title">Our Solution &amp; Scoring Rubric</h1>
    <p class="t3-sub">Instead of asking &ldquo;Did you use AI?&rdquo;, TraceLock asks &ldquo;Can you trace, debug, and safely modify your own code?&rdquo;</p>
    <div class="green-bar"></div>

    <div class="callout lime">
      <b>In one sentence:</b> TraceLock converts a <b>Python</b> or <b>JavaScript/TypeScript</b> repository into a personalized 5-minute live debugging defense and emits a tamper-evident <b>Ed25519-signed Comprehension Receipt</b>.
    </div>

    <div class="two-col">
      <div class="box"><h3>What a receipt DOES prove</h3><p>Which repo/commit was assessed, which critical modules were tested, whether the injected fault genuinely failed against a passing baseline, whether the candidate's patch passed, and the exact Q1&ndash;Q5 score.</p></div>
      <div class="box"><h3>What a receipt does NOT claim</h3><p>It does <b>not</b> prove who originally typed the repository, and it does <b>not</b> penalize students for AI-assisted coding or writing style.</p></div>
    </div>

    <h2>Explainable 100-point rubric (exact code formula in <code>core/receipt.py</code>)</h2>
    <p>In our early v1 prototype we used a 50 / 40 / 10 split with 3 questions. In <b>TraceLock v2</b>, we upgraded to <b>5 distinct reasoning questions</b> plus an optional short technical explanation:</p>
    <table>
      <tr><th style="width:31%;">Criterion</th><th style="width:11%;">Weight</th><th style="width:58%;">How It Is Scored</th></tr>
      <tr><td><b>Counterfactual &amp; Execution Trace</b></td><td><b>35 pts</b></td><td>Q1 (condition reversal) &amp; Q2 (concrete input trace) graded against server call graph.</td></tr>
      <tr><td><b>Bug Diagnosis &amp; Adaptive Follow-Up</b></td><td><b>15 pts</b></td><td>Q3 (failing test diagnosis) &amp; Q4 (downstream follow-up question).</td></tr>
      <tr><td><b>Live Sandbox Bug Fix</b></td><td><b>35 pts</b></td><td>Patched file runs inside disposable sandbox; full test suite must exit <code>0</code>.</td></tr>
      <tr><td><b>Patch Consequence Understanding</b></td><td><b>10 pts</b></td><td>Q5 (post-fix behavior) + optional technical rationale (invariant facts only, never style).</td></tr>
      <tr><td><b>Baseline Fault Confirmation</b></td><td><b>5 pts</b></td><td>Confirms unmodified repo passed and injected mutant genuinely failed.</td></tr>
    </table>

    <div class="callout">
      <b>Verdict rule (v2):</b> <code>VERIFIED</code> = live patch passes tests <b>AND</b> at least 60% of questions correct (<b>3/5</b> on Python/JS sample repos, <b>2/3</b> on generic repos) &nbsp;|&nbsp; <code>PARTIAL</code> = only one met &nbsp;|&nbsp; <code>UNVERIFIED</code> = neither met.<br/>
      <b>Separate Evidence Confidence (<code>HIGH</code>/<code>MEDIUM</code>/<code>LOW</code>):</b> Tracks 4 signals (baseline confirmed, &ge;4 tests, &ge;4 questions, Docker container mode) so weak or missing test suites are surfaced transparently.
    </div>

    <h2>Three repositories tested end-to-end</h2>
    <table>
      <tr><th style="width:24%;">Repository</th><th style="width:14%;">Language</th><th style="width:18%;">Test Runner</th><th style="width:44%;">What It Demonstrates</th></tr>
      <tr><td><code>paypulse_ledger</code></td><td>Python</td><td><code>unittest</code> (6 tests)</td><td>Full live loop: token expiry, fee guard, ledger debit, hash-chained audit log.</td></tr>
      <tr><td><code>cartguard_js</code></td><td>JavaScript</td><td><code>node --test</code> (4 tests)</td><td>Multi-language loop: session check, stock guard, coupon &amp; tax math.</td></tr>
      <tr><td><code>NeuroRoute</code> (GitHub)</td><td>Python</td><td>0 tests (AST demo)</td><td>Real public repo: 13 files, 2,835 LOC, 52 call edges, 4 paths, <code>executor.py</code> (75.0).</td></tr>
    </table>
  </div>
  {t3_ftr(3)}
</section>

<!-- ==================== PAGE 4: JOURNEY — IDEA TO FINAL TESTING ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 03 BUILD JOURNEY")}
  <div class="body">
    <h1 class="t3-title">From Idea to Final Testing</h1>
    <p class="t3-sub">How Team Rockstars designed, built, broke, fixed, deployed, and tested TraceLock step by step.</p>
    <div class="green-bar"></div>

    <div class="phase done">
      <div><div class="phase-tag">Phase 1</div><div class="phase-sub">Round 1 &amp; 2</div></div>
      <div class="phase-body">
        <h3>Problem Framing &amp; First Working Concept</h3>
        <p>Started from a real campus observation: AI tools write entire semester projects, leaving professors unable to run 300 manual vivas. We chose to flip the question from <i>authorship detection</i> to <i>execution-backed comprehension</i> and drafted the initial architecture specification and Round 2 report.</p>
      </div>
    </div>

    <div class="phase done">
      <div><div class="phase-tag">Phase 2</div><div class="phase-sub">TraceLock v1 MVP</div></div>
      <div class="phase-body">
        <h3>Python Core Pipeline &amp; First Demo</h3>
        <p>Built the zero-dependency Python HTTP server (<code>server.py</code>), Python <code>ast</code> analyzer, 3-fault injector on <code>paypulse_ledger</code>, temporary-directory test runner, 3 counterfactual questions, and SHA-256 + HMAC-SHA256 receipts. Deployed to Render via <code>render.yaml</code> and pushed to GitHub.</p>
      </div>
    </div>

    <div class="phase done">
      <div><div class="phase-tag">Phase 3</div><div class="phase-sub">v2 Major Upgrade</div></div>
      <div class="phase-body">
        <h3>Hardening All 7 Core Engineering Areas</h3>
        <p>Upgraded to <b>TraceLock v2</b>: (1) Docker-ready sandbox (<code>Dockerfile.sandbox</code>) + socket-blocked subprocess fallback with 4 live self-test probes; (2) JS/TS support with <code>cartguard_js</code> + BFS execution paths; (3) expanded Q1&ndash;Q5 reasoning + optional rationale check; (4) explainable 35/15/35/10/5 rubric + Evidence Confidence; (5) pure-Python RFC 8032 <b>Ed25519</b> public-key signing &amp; Public Verify page; (6) <code>eval_benchmark.py</code>; (7) refreshed UI/UX.</p>
      </div>
    </div>

    <div class="phase done">
      <div><div class="phase-tag">Phase 4</div><div class="phase-sub">UX &amp; Honesty Polish</div></div>
      <div class="phase-body">
        <h3>Progress Timeline, Honest Empty States &amp; Quick Test Patch</h3>
        <p>Added the persistent 5-stage <b>Live Assessment Progress Timeline</b>, replaced blank dashes and placeholder scores with honest states (<code>Pending</code>, <code>NO RECEIPT GENERATED</code>), redesigned the dark <b>Live Sandbox Patch Editor</b> with embedded <code>Quick Test Patch</code> (<code>POST /api/test-patch</code>), softened copy to <i>&ldquo;give evidence of understanding&rdquo;</i>, and verified layouts at 1440px, 768px, and 390px.</p>
      </div>
    </div>

    <div class="phase done">
      <div><div class="phase-tag">Phase 5</div><div class="phase-sub">Final Testing &amp; Video</div></div>
      <div class="phase-body">
        <h3>Live Render E2E, Real GitHub Repo &amp; Option A Screencast</h3>
        <p>Ran automated tests (<code>test_tracelock.py</code>), AST import audit (zero non-stdlib Python imports), full live Render E2E tests on <b>both</b> <code>paypulse_ledger</code> and <code>cartguard_js</code>, and analyzed our real public <b>NeuroRoute</b> repo (<code>13</code> files, <code>2,835</code> LOC, <code>52</code> call edges, <code>executor.py</code> score <code>75</code>). Recorded the final 2m 50s voiced live browser screencast (<b>Option A</b>) directly inside TraceLock v2.</p>
      </div>
    </div>

    <div class="callout lime" style="margin-top:8px;">
      <b>Key engineering milestone:</b> Every single number, screenshot, bug fix, and signature in this report and in our 2m 50s demo video comes from real executions of commit <code>8f3a19e</code> running live on <code>https://tracelock-rgow.onrender.com/</code>.
    </div>
  </div>
  {t3_ftr(4)}
</section>

<!-- ==================== PAGE 5: HOW IT WORKS ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 04 HOW IT WORKS")}
  <div class="body">
    <h1 class="t3-title">How TraceLock Works (Python &amp; JS/TS)</h1>
    <p class="t3-sub">A persistent 5-stage Live Assessment Progress Timeline guides users from repo URL to verified receipt.</p>
    <div class="green-bar"></div>

    <svg width="100%" viewBox="0 0 650 100" xmlns="http://www.w3.org/2000/svg" style="margin:2px 0 8px;">
      <rect x="6" y="14" width="114" height="68" rx="6" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="63" y="39" text-anchor="middle" font-family="Calibri,Arial" font-size="9.5" font-weight="bold" fill="#0C1428">1. Analyze Repo</text>
      <text x="63" y="54" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">AST + entry points</text>
      <text x="63" y="66" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">+ execution paths</text>
      <line x1="120" y1="48" x2="134" y2="48" stroke="#6E63FF" stroke-width="2"/>

      <rect x="136" y="14" width="114" height="68" rx="6" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="193" y="39" text-anchor="middle" font-family="Calibri,Arial" font-size="9.5" font-weight="bold" fill="#0C1428">2. Fault Verified</text>
      <text x="193" y="54" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">Baseline PASS</text>
      <text x="193" y="66" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">&rarr; Mutated FAIL</text>
      <line x1="250" y1="48" x2="264" y2="48" stroke="#6E63FF" stroke-width="2"/>

      <rect x="266" y="14" width="114" height="68" rx="6" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="323" y="39" text-anchor="middle" font-family="Calibri,Arial" font-size="9.5" font-weight="bold" fill="#0C1428">3. Q1&ndash;Q5 Defense</text>
      <text x="323" y="54" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">Trace + diagnosis</text>
      <text x="323" y="66" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#4A5568">+ follow-up + why</text>
      <line x1="380" y1="48" x2="394" y2="48" stroke="#6E63FF" stroke-width="2"/>

      <rect x="396" y="14" width="114" height="68" rx="6" fill="#0C1428"/>
      <text x="453" y="39" text-anchor="middle" font-family="Calibri,Arial" font-size="9.5" font-weight="bold" fill="#A2DB24">4. Live Patch</text>
      <text x="453" y="54" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#DCE6E5">Quick Test Patch</text>
      <text x="453" y="66" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#DCE6E5">inside sandbox</text>
      <line x1="510" y1="48" x2="524" y2="48" stroke="#84C200" stroke-width="2"/>

      <rect x="526" y="14" width="118" height="68" rx="6" fill="#A2DB24" stroke="#6C9E00" stroke-width="1.4"/>
      <text x="585" y="39" text-anchor="middle" font-family="Calibri,Arial" font-size="9.5" font-weight="bold" fill="#0C1428">5. Ed25519 Signed</text>
      <text x="585" y="54" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#1E3000">Public-key receipt</text>
      <text x="585" y="66" text-anchor="middle" font-family="Calibri,Arial" font-size="7.8" fill="#1E3000">+ Public Verify</text>
    </svg>

    <h2>Intelligent module ranking &amp; business-logic roles</h2>
    <p>Weighted identity scoring prioritizes module name (<code>&times;5</code>) &gt; classes/functions (<code>&times;3</code>) &gt; body (<code>&times;1</code>), accurately labeling every critical module across both bundled sample repos:</p>
    <div class="two-col">
      <div class="box">
        <h3><code>paypulse_ledger</code> (Python)</h3>
        <ul style="margin:2px 0 0;padding-left:15px;">
          <li style="font-size:8.6pt;"><code>ledger.py</code> &rarr; <b>state-flow</b> (20.4)</li>
          <li style="font-size:8.6pt;"><code>auth.py</code> &rarr; <b>auth-boundary</b> (18.0)</li>
          <li style="font-size:8.6pt;"><code>audit.py</code> &rarr; <b>integrity-log</b> (15.6)</li>
          <li style="font-size:8.6pt;"><code>api.py</code> &rarr; <b>api-route</b> (11.1)</li>
          <li style="font-size:8.6pt;"><code>fees.py</code> &rarr; <b>policy-logic</b> (9.0)</li>
        </ul>
      </div>
      <div class="box">
        <h3><code>cartguard_js</code> (JavaScript)</h3>
        <ul style="margin:2px 0 0;padding-left:15px;">
          <li style="font-size:8.6pt;"><code>inventory.mjs</code> &rarr; <b>state-flow</b> (12.0)</li>
          <li style="font-size:8.6pt;"><code>auth.mjs</code> &rarr; <b>auth-boundary</b> (11.1)</li>
          <li style="font-size:8.6pt;"><code>pricing.mjs</code> &rarr; <b>policy-logic</b> (9.9)</li>
          <li style="font-size:8.6pt;"><code>checkout.mjs</code> &rarr; <b>api-route</b> (8.4)</li>
        </ul>
      </div>
    </div>

    <h2>Built-in subtle logic faults (6 curated + generic operator-flip fallback)</h2>
    <table>
      <tr><th style="width:27%;">Fault ID &amp; File</th><th style="width:35%;">Mutation (Valid Syntax)</th><th style="width:38%;">Failure Caught by Tests</th></tr>
      <tr><td><code>F-LEDGER-FEE-BYPASS</code> (<code>ledger.py</code>)</td><td><code>&lt; total_debit</code> &rarr; <code>&lt; amount</code></td><td>Fee overdraft; caught by <code>test_insufficient_funds_includes_fee</code>.</td></tr>
      <tr><td><code>F-AUTH-EXPIRY-FLIP</code> (<code>auth.py</code>)</td><td><code>current &gt; expires</code> &rarr; <code>&lt;</code></td><td>Accepts expired tokens; caught by <code>test_token_expiry_enforced</code>.</td></tr>
      <tr><td><code>F-FEES-MIN-DROP</code> (<code>fees.py</code>)</td><td><code>max(raw_fee, 1.0)</code> &rarr; <code>raw_fee</code></td><td>Drops $1 floor; caught by <code>test_fee_calculation_and_minimum</code>.</td></tr>
      <tr><td><code>F-JS-STOCK-GUARD</code> (<code>inventory.mjs</code>)</td><td><code>available &lt; qty</code> &rarr; <code>&gt;</code></td><td>Allows oversell; caught by <code>node --test</code> stock check.</td></tr>
      <tr><td><code>F-JS-TAX-BASE</code> (<code>pricing.mjs</code>)</td><td><code>subtotal - discount</code> &rarr; <code>subtotal</code></td><td>Overcharges tax on discounted orders; caught by pricing test.</td></tr>
      <tr><td><code>F-JS-AUTH-EXPIRY</code> (<code>auth.mjs</code>)</td><td><code>nowMs &gt; expiresAt</code> &rarr; <code>&lt;</code></td><td>Accepts expired checkout sessions; caught by auth test.</td></tr>
    </table>
    <p style="font-size:8.5pt;color:#4E5A6E;">For arbitrary public repositories (such as <code>NeuroRoute</code>), TraceLock automatically discovers conditional comparison flips (e.g., <code>==</code> &rarr; <code>!=</code> in <code>benchmark.py</code> and <code>cache.py</code>) as injectable fault candidates.</p>
  </div>
  {t3_ftr(5)}
</section>

<!-- ==================== PAGE 6: KEY FEATURES & API ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 05 FEATURES & API")}
  <div class="body">
    <h1 class="t3-title">Key Features &amp; API Surface</h1>
    <p class="t3-sub">Everything working in TraceLock v2 today, separated clearly from future production upgrades.</p>
    <div class="green-bar"></div>
    <table>
      <tr><th style="width:25%;">Capability</th><th style="width:39%;">Built Now (TraceLock v2)</th><th style="width:36%;">Future Production Upgrade</th></tr>
      <tr><td><b>Language analysis</b></td><td>Python AST + JS/TS parser, entry points, BFS execution paths, business-impact tags.</td><td>Full <code>tree-sitter</code> grammars for Go, Java, C++, and Rust.</td></tr>
      <tr><td><b>Sandbox security</b></td><td>Docker-ready (<code>Dockerfile.sandbox</code>) + guarded subprocess (socket egress block, clean env, path guard, 8s timeout, auto-cleanup) + 4/4 live self-test.</td><td>Mandatory Firecracker microVMs (E2B / gVisor) on multi-tenant cloud hosts.</td></tr>
      <tr><td><b>Trace Defense</b></td><td>5 question types (counterfactual, execution-trace, diagnosis, follow-up, patch consequence) + rationale check + prominent editor &amp; <code>Quick Test Patch</code>.</td><td>LLM-assisted distractors validated strictly against AST ground truth.</td></tr>
      <tr><td><b>Receipt signing</b></td><td>Pure-Python RFC 8032 <b>Ed25519</b> + SHA-256 + Git commit SHA + rubric + Evidence Confidence + Public Verify page.</td><td>Hosted immutable registry + real scannable Reed-Solomon QR codes.</td></tr>
      <tr><td><b>Empty &amp; responsive UI</b></td><td>Honest empty states (<code>NO RECEIPT GENERATED</code>, <code>Pending</code>), persistent 5-stage progress timeline, tested at 1440px / 768px / 390px.</td><td>Optional dark IDE theme toggle &amp; LMS plugins.</td></tr>
    </table>

    <h2>REST API endpoints in <code>server.py</code></h2>
    <table>
      <tr><th style="width:24%;">Endpoint</th><th style="width:10%;">Method</th><th style="width:66%;">Function</th></tr>
      <tr><td><code>/api/health</code></td><td>GET</td><td>Returns version, Python runtime, active sandbox capabilities, and Ed25519 public key.</td></tr>
      <tr><td><code>/api/public-key</code></td><td>GET</td><td>Publishes server Ed25519 public key hex &amp; key ID for independent verification.</td></tr>
      <tr><td><code>/api/security-check</code></td><td>POST</td><td>Runs 4 live sandbox isolation probes (traversal, network block, secret env, immutability).</td></tr>
      <tr><td><code>/api/analyze</code></td><td>POST</td><td>Parses Python or JS/TS repo (or clones public GitHub URL), strips answer keys from Q1&ndash;Q5.</td></tr>
      <tr><td><code>/api/inject</code></td><td>POST</td><td>Runs baseline tests, injects one bug into disposable copy, returns diff &amp; failing output.</td></tr>
      <tr><td><code>/api/test-patch</code></td><td>POST</td><td>Runs <b>Quick Test Patch</b> live beneath the editor before signing the final receipt.</td></tr>
      <tr><td><code>/api/evaluate</code></td><td>POST</td><td>Scores Q1&ndash;Q5 + rationale + sandbox patch, signs canonical v2 Ed25519 receipt.</td></tr>
      <tr><td><code>/api/receipts/&lt;id&gt;</code></td><td>GET</td><td>Fetches a session receipt by ID for shareable <code>?verify=TL-...</code> links.</td></tr>
      <tr><td><code>/api/verify</code></td><td>POST</td><td>Verifies Ed25519 (v2) or legacy HMAC-SHA256 (v1) signatures &amp; catches 1-byte tampering.</td></tr>
    </table>
  </div>
  {t3_ftr(6)}
</section>

<!-- ==================== PAGE 7: ZERO-DEP STACK & ED25519 ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 06 TECH STACK & ZERO DEPS")}
  <div class="body">
    <h1 class="t3-title">Zero-Dependency Stack &amp; Ed25519</h1>
    <p class="t3-sub">Automated AST import audit confirms zero third-party Python packages &mdash; including Ed25519.</p>
    <div class="green-bar"></div>

    <div class="callout lime">
      <b>&ldquo;Zero third-party packages&rdquo; verified:</b> Python's stdlib does not ship Ed25519, so we implemented RFC 8032 Ed25519 directly in pure Python (<code>core/ed25519.py</code>, 128 lines using only <code>hashlib.sha512</code> and modular integer arithmetic) and verified it against <b>RFC 8032 Section 7.1 Test Vector 1</b>. Our AST import audit across <code>server.py</code> and <code>core/*.py</code> reported <b><code>NON-STDLIB IMPORTS: []</code></b>. <i>(Node.js 18+ is used only to run JavaScript sample repo tests.)</i>
    </div>

    <table>
      <tr><th style="width:20%;">Layer</th><th style="width:30%;">Technology Used</th><th style="width:50%;">Details</th></tr>
      <tr><td><b>Frontend</b></td><td>HTML5, CSS3, Vanilla JS, SVG</td><td>Responsive grid (1440 / 768 / 390px), timeline, prominent editor, zero bundler.</td></tr>
      <tr><td><b>Backend</b></td><td>Python 3.14 <code>ThreadingHTTPServer</code></td><td>Thread-safe REST API with <code>Cache-Control: no-store</code>; deploys on Render.</td></tr>
      <tr><td><b>Static Analysis</b></td><td>Python <code>ast</code> + JS/TS parser</td><td>Extracts calls, entry points, execution paths, and business-logic role tags.</td></tr>
      <tr><td><b>Sandboxes</b></td><td>Docker-ready + guarded subprocess</td><td>Python <code>unittest</code> &amp; Node.js <code>node --test</code> (both live on Render).</td></tr>
      <tr><td><b>Cryptography</b></td><td><code>core/ed25519.py</code> + <code>hashlib</code> + <code>hmac</code></td><td>Asymmetric Ed25519 public-key signing + SHA-256 + float/int canonicalization.</td></tr>
      <tr><td><b>Testing &amp; QA</b></td><td><code>test_tracelock.py</code>, <code>eval_benchmark.py</code></td><td>RFC 8032 vector, 4 security probes, Python/JS faults, JS JSON round-trip test.</td></tr>
    </table>

    <h2>Repository layout</h2>
    <div class="code-blk">tracelock/
  server.py                       # REST API + static server (HOST/PORT aware, no-store)
  test_tracelock.py               # E2E suite (Ed25519 TV1, security, Python, JS, tamper)
  eval_benchmark.py               # Reproducible multi-language benchmark harness
  Dockerfile.sandbox              # Non-root container image (--network=none --read-only)
  docker-compose.yml / render.yaml / Procfile / requirements.txt
  core/
    ed25519.py                    # Pure-Python RFC 8032 Ed25519 (zero pip deps)
    ast_analyzer.py               # Python AST + JS/TS parser + BFS execution paths
    fault_injector.py             # 6 curated Python/JS faults + generic flip fallback
    sandbox.py                    # Docker-ready + socket-guard subprocess + 4 self-tests
    trace_engine.py               # Q1-Q5 multi-type engine + rationale fact check
    receipt.py                    # Canonical JSON + Ed25519 + 100-pt rubric + Confidence
  sample_repos/paypulse_ledger/   # Python fintech sample (6 unittest tests)
  sample_repos/cartguard_js/      # JavaScript checkout sample (4 node --test tests)
  web/                            # Responsive v2 UI (index.html, styles.css, app.js)</div>
  </div>
  {t3_ftr(7)}
</section>

<!-- ==================== PAGE 8: SCREENS 1 — EMPTY & NEUROROUTE ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 07 LIVE UI CAPTURES (1/3)")}
  <div class="body">
    <h1 class="t3-title">Honest Start &amp; Real GitHub Repo Analysis</h1>
    <p class="t3-sub">Clean initial state followed by live analysis of our public <code>NeuroRoute</code> repository.</p>
    <div class="green-bar"></div>
    <figure>
      <img src="{s_empty}" alt="Initial empty state"/>
      <figcaption><b>1. Initial State &amp; Live Assessment Progress Timeline:</b> All 5 stages start honestly labeled (<i>Awaiting analysis</i> &rarr; <i>Pending step 1</i> &rarr; <i>0 / 5 answered</i> &rarr; <i>Not tested yet</i> &rarr; <i>No receipt yet</i>) with <code>Pending</code> stat cards instead of dashes or fake scores.</figcaption>
    </figure>
    <figure>
      <img src="{s_nr}" alt="Live NeuroRoute repository analysis"/>
      <figcaption><b>2. Live Analysis of <code>github.com/Fouzia13352/neuroroute</code>:</b> Cloned and parsed live on Render &mdash; <b>13</b> source files, <b>2,835</b> lines parsed, <b>52</b> function-call edges, <b>4</b> execution paths (449.9 ms live capture; ~411 ms benchmark run), with <code>backend/app/engine/executor.py</code> ranked #1 (score <b>75</b>).</figcaption>
    </figure>
  </div>
  {t3_ftr(8)}
</section>

<!-- ==================== PAGE 9: SCREENS 2 — PYTHON + SECURITY & JS ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 07 LIVE UI CAPTURES (2/3)")}
  <div class="body">
    <h1 class="t3-title">Multi-Language Analysis &amp; Security Probes</h1>
    <p class="t3-sub">Real captures from both bundled repositories plus the 4/4 live sandbox security self-test.</p>
    <div class="green-bar"></div>
    <figure>
      <img src="{s_py}" alt="Python AST and security self-test"/>
      <figcaption><b>3. Python Analysis + Live Security Self-Test Drawer:</b> All 4 isolation probes pass live (path traversal, outbound network block, secret env isolation, repo immutability). Exact role tags and traced entry-point paths appear cleanly under the SVG graph.</figcaption>
    </figure>
    <figure>
      <img src="{s_js}" alt="JavaScript AST analysis"/>
      <figcaption><b>4. JavaScript Checkout Analysis (<code>cartguard_js</code>):</b> All 4 modules (<code>checkout.mjs</code>, <code>auth.mjs</code>, <code>inventory.mjs</code>, <code>pricing.mjs</code>) parsed with traced paths from <code>checkout.processCheckout</code> and real <code>node --test</code> execution.</figcaption>
    </figure>
  </div>
  {t3_ftr(9)}
</section>

<!-- ==================== PAGE 10: SCREENS 3 — TRACE, EDITOR & RECEIPT ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 07 LIVE UI CAPTURES (3/3)")}
  <div class="body">
    <h1 class="t3-title">Trace Defense, Live Patch Editor &amp; Receipt</h1>
    <p class="t3-sub">Prominent dark editor paired with live test feedback, followed by the Ed25519-signed receipt.</p>
    <div class="green-bar"></div>
    <figure>
      <img src="{s_trace}" alt="Trace Defense and prominent live patch editor"/>
      <figcaption><b>5. Multi-Type Q1&ndash;Q5 + Prominent Live Patch Editor:</b> Color-coded badges separate counterfactual, trace, diagnosis, follow-up, and consequence questions. Right panel pairs the dark editor with live <b>Quick Test Patch</b> feedback (<code>PASS (6/6)</code>).</figcaption>
    </figure>
    <figure>
      <img src="{s_rec}" alt="Ed25519 signed receipt"/>
      <figcaption><b>6. Ed25519 Receipt with Explainable Rubric:</b> Displays <code>100/100 VERIFIED</code>, separate <code>HIGH CONFIDENCE (3/4)</code> badge, itemized 5-criterion bars, Ed25519 signature, Public Key ID, and honest scope disclaimer.</figcaption>
    </figure>
  </div>
  {t3_ftr(10)}
</section>

<!-- ==================== PAGE 11: PUBLIC VERIFY & PROBLEMS FACED ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 08 PUBLIC VERIFY & PROBLEMS FACED")}
  <div class="body">
    <h1 class="t3-title">Public Verify &amp; Problems Faced</h1>
    <p class="t3-sub">Independent Ed25519 verification plus the 6 real engineering problems we hit and solved.</p>
    <div class="green-bar"></div>

    <div class="two-col" style="margin:3px 0 6px;">
      <figure class="half" style="margin:0;">
        <img src="{s_bad}" alt="Public verify tamper detected"/>
        <figcaption><b>7a. Score mutated (100 &rarr; 99):</b> Flags <code>TAMPER DETECTED: Payload SHA-256 mismatch</code>.</figcaption>
      </figure>
      <figure class="half" style="margin:0;">
        <img src="{s_ok}" alt="Public verify valid Ed25519"/>
        <figcaption><b>7b. Original JSON:</b> Green banner confirms valid <b>Ed25519 + SHA-256</b> against server public key.</figcaption>
      </figure>
    </div>

    <h2>Problems faced during development &amp; how we solved them</h2>
    <table>
      <tr><th style="width:27%;">Problem Faced</th><th style="width:32%;">Root Cause</th><th style="width:41%;">Solution Implemented</th></tr>
      <tr><td><b>1. Early role mislabeling</b></td><td>Import keywords outweighed module identity in Round 2 (e.g., <code>ledger.py</code> tagged wrong).</td><td>Rewrote classifier with weighted scoring: module name <code>&times;5</code> &gt; classes/funcs <code>&times;3</code> &gt; body <code>&times;1</code>. All 5 Python &amp; 4 JS roles exact.</td></tr>
      <tr><td><b>2. JS module collision</b></td><td><code>checkout.test.mjs</code> and <code>checkout.mjs</code> both stripped to <code>"checkout"</code> via <code>.split(".")[0]</code>.</td><td>Switched test files to <code>fpath.stem</code> and excluded <code>.test.</code>/<code>.spec.</code> from graph nodes.</td></tr>
      <tr><td><b>3. Ed25519 round-trip failure</b></td><td>Python emitted <code>35.0</code> while browser <code>JSON.parse()</code> emitted <code>35</code>, breaking SHA-256 digests.</td><td>Added <code>_norm_nums()</code> canonical normalization inside <code>core/receipt.py</code> + regression test.</td></tr>
      <tr><td><b>4. No stdlib Ed25519</b></td><td>Wanted asymmetric public-key signing without adding third-party pip packages.</td><td>Implemented pure-Python RFC 8032 Ed25519 (<code>core/ed25519.py</code>, 128 lines); verified on Test Vector 1.</td></tr>
      <tr><td><b>5. Cloud sandbox &amp; test limits</b></td><td>Render free tier has no nested Docker daemon and <code>NeuroRoute</code> currently ships 0 unit tests.</td><td>Built guarded subprocess mode (4/4 live probes pass) + Docker-ready image for full hosts; honestly run live test loop on <code>paypulse_ledger</code> &amp; <code>cartguard_js</code>.</td></tr>
      <tr><td><b>6. Mobile wrap &amp; stale cache</b></td><td>390px receipt hex wrapped 1 char per line; browsers cached old v1 assets.</td><td>Stacked <code>.crypto-block</code> vertically on small screens and added <code>Cache-Control: no-store</code> to all responses.</td></tr>
    </table>

    <div style="display:grid;grid-template-columns:1fr 86px;gap:10px;align-items:center;margin-top:4px;">
      <div class="code-blk" style="font-size:6.9pt;margin:0;">Sample Receipt: {r_id}  |  Commit: {r_commit}  |  Issued: {r_issued}
Key ID: {r_kid}  |  Algorithm: Ed25519 + SHA-256
SHA-256: {r_sha}
Ed25519: {r_ed[:84]}...</div>
      <div style="text-align:center;border:1px solid #C9D0DC;padding:3px;background:#fff;">
        {r_matrix.replace('width="128" height="128"', 'width="70" height="70"')}
      </div>
    </div>
  </div>
  {t3_ftr(11)}
</section>

<!-- ==================== PAGE 12: FINAL TESTING, BENCHMARKS & TEAM ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; 09 FINAL TESTING & TEAM")}
  <div class="body">
    <h1 class="t3-title">Final Testing, Benchmarks &amp; Team</h1>
    <p class="t3-sub">Actual verified test outputs &mdash; zero invented user claims.</p>
    <div class="green-bar"></div>

    <h2>1. Local benchmark results (<code>python eval_benchmark.py</code>)</h2>
    <table>
      <tr><th style="width:25%;">Metric</th><th style="width:37%;"><code>paypulse_ledger</code> (Python)</th><th style="width:38%;"><code>cartguard_js</code> (JavaScript)</th></tr>
      <tr><td>Analysis time</td><td><b>10.09 ms</b> (5 source files)</td><td><b>4.02 ms</b> (4 source files)</td></tr>
      <tr><td>Entry point detected</td><td><code>api.post_transfer</code></td><td><code>checkout.processCheckout</code></td></tr>
      <tr><td>Execution paths found</td><td>4 multi-hop paths</td><td>3 multi-hop paths</td></tr>
      <tr><td>Baseline test suite</td><td>6 / 6 PASS (<code>unittest</code>)</td><td>4 / 4 PASS (<code>node --test</code>)</td></tr>
      <tr><td>Fault kill &amp; recovery rate</td><td><b>3 / 3 (100%)</b></td><td><b>3 / 3 (100%)</b></td></tr>
      <tr><td>Ed25519 sign + verify</td><td>8.46 ms (RFC 8032 verified)</td><td>8.38 ms (RFC 8032 verified)</td></tr>
    </table>

    <h2>2. Live Render end-to-end verification (<code>tracelock-rgow.onrender.com</code>)</h2>
    <table>
      <tr><th style="width:24%;">Test Target</th><th style="width:16%;">Analyze</th><th style="width:20%;">Fault &rarr; Patch</th><th style="width:40%;">Result &amp; Tamper Check</th></tr>
      <tr><td><code>paypulse_ledger</code></td><td>9.9 ms (5 files)</td><td>6/6 &rarr; FAIL &rarr; 6/6</td><td><code>VERIFIED 100/100</code> (<code>TL-20261230-2D95C562</code>) &middot; Valid=True, Tamper rejected=True</td></tr>
      <tr><td><code>cartguard_js</code></td><td>2.3 ms (4 files)</td><td>4/4 &rarr; FAIL &rarr; 4/4</td><td><code>VERIFIED 100/100</code> (<code>TL-20261230-BAF86678</code>) &middot; Valid=True, Tamper rejected=True</td></tr>
      <tr><td><code>NeuroRoute</code> (GitHub)</td><td>449.9&ndash;594.9 ms</td><td>0 unit tests</td><td>13 files, 2,835 LOC, 52 call edges, 4 paths, <code>executor.py</code> score <b>75.0</b></td></tr>
      <tr><td>Security Self-Test</td><td><code>/api/security-check</code></td><td>4 / 4 probes</td><td>Traversal, network block, secret env, repo immutability all PASS</td></tr>
    </table>

    <h2>3. Responsive viewport verification &amp; future pilot</h2>
    <p>Automated Chrome CDP checks confirmed zero horizontal overflow at <b>Laptop (1440px)</b>, <b>Tablet (768px)</b>, and <b>Mobile (390px)</b> across the timeline, SVG graph, editor, and receipt JSON. Next, we plan a small controlled pilot with CS lab students at Vignan University to measure completion rate and patch success by familiarity level.</p>

    <h2>4. Team roles (Team Rockstars &middot; Vignan University)</h2>
    <table>
      <tr><th style="width:30%;">Member</th><th style="width:70%;">Contributions</th></tr>
      <tr><td><b>Shaik Fouzia Firdouz</b> (Leader)</td><td>Problem framing, Python/JS static analyzer, sandbox security probes, pure-Python Ed25519 signer, rubric design, live Render deployment, and final testing.</td></tr>
      <tr><td><b>Shaik Mujahid Basha</b></td><td>Responsive UI/UX, sample repositories &amp; unit tests, screenshot &amp; screencast capture, documentation, and report polish.</td></tr>
    </table>
  </div>
  {t3_ftr(12)}
</section>

<!-- ==================== PAGE 13: THANK YOU ==================== -->
<section class="page">
  <div style="text-align:right;font-size:8.3pt;color:#626C7D;">OpenVerse '26 &middot; TraceLock v2</div>
  <div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding-bottom:16mm;">
    {icon_square(86)}
    <h1 style="margin:18px 0 6px;font-size:34pt;font-weight:800;color:#0C1324;letter-spacing:-0.025em;">Thank You</h1>
    <div style="font-size:12pt;font-weight:700;color:#0E1529;margin-bottom:4px;">&ldquo;We don&rsquo;t judge who wrote the code. <span style="color:#6E63FF;">We verify who understands it.</span>&rdquo;</div>
    <div style="font-size:11pt;font-weight:700;color:#6E63FF;margin:10px 0 4px;">Rockstars &middot; Vignan University</div>
    <div style="font-size:10pt;color:#526074;margin-bottom:16px;">OpenVerse '26 &middot; Final Demo (Round 3)</div>
    <div style="width:146mm;border:1px solid #CFD5E0;background:#FAFBFD;padding:12px 16px;text-align:center;">
      <div style="font-size:8.8pt;color:#2C3647;margin-bottom:4px;"><b>Leader:</b> Shaik Fouzia Firdouz &nbsp;|&nbsp; <b>Member:</b> Shaik Mujahid Basha</div>
      <div style="font-size:8.4pt;color:#5A6678;">Live Demo: <b>https://tracelock-rgow.onrender.com/</b> &nbsp;(open 1&ndash;2 min early to wake Render)</div>
      <div style="font-size:8.4pt;color:#5A6678;">GitHub: <b>https://github.com/Fouzia13352/tracelock</b></div>
      <div style="font-size:8pt;color:#5A6678;margin-top:6px;">Run locally: <code>python test_tracelock.py</code> &nbsp;&amp;&nbsp; <code>python server.py</code> &nbsp;(zero pip installs)</div>
    </div>
  </div>
  {t3_ftr(13)}
</section>

</body>
</html>
"""


if __name__ == "__main__":
    out = ROOT / "TraceLock_v2_OpenVerse26_Report.html"
    out.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size} bytes)")
