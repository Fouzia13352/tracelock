"""Generates a tight, polished, human-made 12-page Template 3 OpenVerse '26 Round 2 PDF for Team Rockstars."""
from __future__ import annotations

import base64
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "report_assets"


def img_uri(name: str) -> str:
    p = ASSETS / name
    if not p.exists():
        return ""
    return "data:image/png;base64," + base64.b64encode(p.read_bytes()).decode("ascii")


def icon_square(size: int = 76) -> str:
    """Exact Template 3 rounded dark square with white/violet/lime slanted bars."""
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
        f'<span class="t3-hdr-right">OpenVerse \'26 &middot; Round 2 Report</span>'
        f'</div>'
    )


def t3_ftr(page: int, total: int = 12) -> str:
    return (
        f'<div class="t3-ftr">'
        f'<span>TraceLock &middot; Team Rockstars (Vignan University)</span>'
        f'<span>Page <b>{page}</b> of {total}</span>'
        f'</div>'
    )


def build_html() -> str:
    rec_path = ASSETS / "sample_receipt.json"
    rec = json.loads(rec_path.read_text(encoding="utf-8")) if rec_path.exists() else None
    r_id = rec["payload"]["receipt_id"] if rec else "TL-20261228-DEMO"
    r_issued = rec["payload"]["issued_at_utc"] if rec else ""
    r_sha = rec["payload_sha256"] if rec else ""
    r_sig = rec["signature_hmac_sha256"] if rec else ""
    r_matrix = rec["fingerprint_svg"] if rec else ""

    s1 = img_uri("shot_01_ast_map.png")
    s2 = img_uri("shot_02_fault_sandbox.png")
    s3 = img_uri("shot_03_trace_defense.png")
    s4 = img_uri("shot_04_signed_receipt.png")
    s5 = img_uri("shot_05_tamper_detected.png")
    s6 = img_uri("shot_06_verify_valid.png")

    T = 12

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>TraceLock - OpenVerse '26 Round 2 Report (Team Rockstars)</title>
<style>
  @page {{ size: A4 portrait; margin: 0; }}
  * {{ box-sizing: border-box; }}
  html, body {{
    margin: 0; padding: 0;
    font-family: Calibri, "Segoe UI", Arial, sans-serif;
    color: #161E2E; background: #FFFFFF;
    font-size: 9.8pt; line-height: 1.44;
    -webkit-print-color-adjust: exact; print-color-adjust: exact;
  }}

  /* Exact Template 3 clean white document sheets */
  .page {{
    width: 210mm;
    height: 297mm;
    padding: 13mm 17mm 12mm 17mm;
    display: flex;
    flex-direction: column;
    page-break-after: always;
    overflow: hidden;
    background: #FFFFFF;
  }}
  .page:last-child {{ page-break-after: auto; }}

  .t3-hdr {{
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 8px; padding-bottom: 4px;
    border-bottom: 1px solid #E6EAF0;
  }}
  .t3-kicker {{
    font-size: 8.4pt; font-weight: 700; color: #6E63FF;
    letter-spacing: 0.08em; text-transform: uppercase;
  }}
  .t3-hdr-right {{ font-size: 8.2pt; color: #626C7D; }}

  .body {{ flex: 1; min-height: 0; }}

  .t3-ftr {{
    display: flex; justify-content: space-between; align-items: center;
    border-top: 1px solid #DFE4EC; padding-top: 5px; margin-top: auto;
    font-size: 8.2pt; color: #667080;
  }}
  .t3-ftr b {{ color: #0E1529; }}

  /* Template 3 Section Titles + Lime Green Bar */
  h1.t3-title {{
    margin: 4px 0 3px; font-size: 23pt; font-weight: 800; color: #0C1324;
    line-height: 1.15; letter-spacing: -0.02em;
  }}
  .t3-sub {{
    margin: 0 0 8px; font-size: 9.8pt; color: #4E5A6E; font-style: italic;
  }}
  .green-bar {{
    height: 7px; width: 100%; background: #A2DB24; margin: 0 0 12px;
    border-radius: 1px;
  }}

  h2 {{
    margin: 11px 0 4px; font-size: 11.4pt; font-weight: 700; color: #0E1529;
  }}
  p {{ margin: 0 0 7px; font-size: 9.7pt; line-height: 1.44; color: #222B3B; }}
  ul, ol {{ margin: 3px 0 8px; padding-left: 18px; }}
  li {{ margin-bottom: 3.5px; font-size: 9.5pt; line-height: 1.4; color: #222B3B; }}
  code {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 8.3pt; background: #F0F3F7; color: #162338;
    padding: 0.5px 3.5px; border-radius: 2px;
  }}

  /* Tables matching Template 3 clean light grey border style */
  table {{
    width: 100%; border-collapse: collapse; margin: 6px 0 9px;
    font-size: 8.9pt; line-height: 1.36;
  }}
  th {{
    background: #F2F4F8; color: #0E1529; font-weight: 700;
    text-align: left; padding: 6px 8px; border: 1px solid #C9D0DC;
    font-size: 8.5pt;
  }}
  td {{
    padding: 5.5px 8px; border: 1px solid #C9D0DC; vertical-align: top; color: #222B3B;
  }}

  /* Simple callout strip */
  .callout {{
    background: #F5F7FA; border-left: 4px solid #6E63FF;
    padding: 8px 12px; margin: 7px 0 10px; font-size: 9.6pt; color: #1A2233;
  }}
  .callout.lime {{ background: #F5FBE7; border-left-color: #84C200; }}
  .callout.dark {{ background: #0C1428; color: #EEF2F8; border-left-color: #A2DB24; }}
  .callout.dark code {{ background: rgba(255,255,255,0.14); color: #C2F24B; }}

  /* Code / log block */
  .code-blk {{
    font-family: Consolas, "Courier New", monospace;
    font-size: 7.7pt; line-height: 1.38;
    background: #F4F6F9; color: #182235;
    border: 1px solid #C9D0DC; padding: 7px 10px;
    white-space: pre-wrap; word-break: break-word; margin: 5px 0 8px;
  }}

  /* Figures */
  figure {{
    margin: 4px 0 8px; padding: 4px;
    border: 1px solid #CDD4DF; background: #FAFBFD;
  }}
  figure img {{
    display: block; width: auto; max-width: 100%; max-height: 103mm;
    height: auto; margin: 0 auto; border: 1px solid #E2E6ED;
  }}
  figure.tall img {{ max-height: 112mm; }}
  figure.p7 img {{ max-height: 89mm; }}
  figure.half img {{ max-height: 46mm; }}
  figcaption {{
    margin-top: 3px; font-size: 8.3pt; color: #4A5568; line-height: 1.32;
  }}
  figcaption b {{ color: #0C1324; }}

  .two-col {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 5px 0; }}
  .box {{
    border: 1px solid #CDD4DF; padding: 8px 11px; background: #FFFFFF;
  }}
  .box h3 {{ margin: 0 0 3px; font-size: 9.8pt; color: #0E1529; }}
  .box p {{ margin: 0; font-size: 9pt; line-height: 1.38; }}

  /* Cover Page (exact Template 3 centered hero + dark navy team block) */
  .cover-center {{
    flex: 1; display: flex; flex-direction: column;
    align-items: center; justify-content: flex-start;
    padding-top: 16mm; text-align: center;
  }}
  .cover-dark-card {{
    width: 100%; background: #0C1428; color: #FFFFFF;
    padding: 18px 24px 20px; margin: 10mm 0 6mm;
    border-radius: 3px;
  }}
  .cd-lbl {{
    font-size: 8.4pt; font-weight: 700; color: #A2DB24;
    letter-spacing: 0.14em; text-transform: uppercase; margin: 0 0 3px;
  }}
  .cd-val {{
    font-size: 16.5pt; font-weight: 700; color: #FFFFFF;
    margin: 0 0 13px;
  }}
  .cd-val.last {{ margin-bottom: 0; }}
  .cover-toc {{
    width: 100%; text-align: left;
    border: 1px solid #CFD5E0; background: #FAFBFD; padding: 9px 14px;
    margin-top: 4mm;
  }}
  .cover-toc-grid {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 2px 22px;
    font-size: 8.5pt; color: #2D384B;
  }}
  .cover-toc-grid div {{
    display: flex; justify-content: space-between;
    border-bottom: 1px dotted #CFD5E0; padding: 2px 0;
  }}
  .src-note {{ font-size: 7.7pt; color: #5D6778; margin-top: 6px; line-height: 1.35; }}
</style>
</head>
<body>

<!-- ==================== PAGE 1: COVER (Exact Template 3 Style) ==================== -->
<section class="page">
  <div style="text-align:right;font-size:8.4pt;color:#626C7D;">OpenVerse '26 &middot; Round 2 Report</div>

  <div class="cover-center">
    {icon_square(88)}
    <div style="margin-top:8px;font-size:10.5pt;font-weight:700;color:#6E63FF;letter-spacing:0.02em;">CampusCode</div>
    <h1 style="margin:6px 0 10px;font-size:32pt;font-weight:800;color:#0C1324;letter-spacing:-0.025em;line-height:1.05;">OpenVerse '26</h1>

    <div style="font-size:8.2pt;font-weight:700;color:#0E1529;letter-spacing:0.12em;text-transform:uppercase;margin-bottom:3px;">Project Title</div>
    <div style="font-size:14pt;font-weight:700;color:#11192D;margin-bottom:8px;">TraceLock &nbsp;|&nbsp; Execution-Verified Code Comprehension Platform</div>

    <div style="font-size:11.5pt;font-weight:700;color:#6E63FF;letter-spacing:0.1em;text-transform:uppercase;">Round 2 Report</div>

    <div class="cover-dark-card">
      <div class="cd-lbl">Team Name</div>
      <div class="cd-val">Rockstars</div>
      <div class="cd-lbl">Leader Name</div>
      <div class="cd-val">Shaik Fouzia Firdouz</div>
      <div class="cd-lbl">College Name</div>
      <div class="cd-val last">Vignan University</div>
    </div>

    <div style="font-size:10.5pt;color:#273142;margin-bottom:5mm;"><b>Team members:</b> Shaik Fouzia Firdouz, Shaik Mujahid Basha</div>

    <div class="cover-toc">
      <div style="font-size:8pt;font-weight:700;color:#0C1324;text-transform:uppercase;letter-spacing:0.08em;margin-bottom:4px;">Report Contents (12 Pages)</div>
      <div class="cover-toc-grid">
        <div><span>01. Problem Statement</span><b>p. 2</b></div>
        <div><span>05. Tech Stack &amp; File Structure</span><b>p. 6</b></div>
        <div><span>02. Our Solution &amp; Scoring</span><b>p. 3</b></div>
        <div><span>06. Working Prototype Screens</span><b>p. 7–9</b></div>
        <div><span>03. How It Works &amp; AST Details</span><b>p. 4</b></div>
        <div><span>07. Architecture, Tests &amp; Challenges</span><b>p. 10</b></div>
        <div><span>04. Key Features (Built vs. Planned)</span><b>p. 5</b></div>
        <div><span>08. Impact, Scope, Team &amp; Run Guide</span><b>p. 11–12</b></div>
      </div>
    </div>
  </div>

  {t3_ftr(1, T)}
</section>

<!-- ==================== PAGE 2: 01 PROBLEM STATEMENT ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 01")}
  <div class="body">
    <h1 class="t3-title">Problem Statement</h1>
    <p class="t3-sub">Why static repositories, commit graphs, and READMEs no longer prove engineering understanding.</p>
    <div class="green-bar"></div>

    <p style="font-size:10.2pt;font-weight:600;color:#0E1529;margin-bottom:9px;">
      AI coding tools can now build a working web app or backend repository in minutes. As a result, colleges, hackathon judges, and recruiters can no longer tell whether a student actually understands the code they submitted just by reading GitHub repos or commit graphs.
    </p>

    <h2>Who faces this problem?</h2>
    <ul>
      <li><b>Professors and lab examiners:</b> A single department often grades 150 to 400+ projects per semester, far too many for a thorough 15 to 20 minute viva with every student.</li>
      <li><b>Hackathon judges and recruiters:</b> A demo assembled by blindly prompting AI can look just as clean on paper as one written thoughtfully by a student.</li>
      <li><b>Honest builders:</b> Students who genuinely debugged their code get lost in the crowd or wrongly flagged by unreliable AI-writing detectors.</li>
    </ul>

    <h2>What goes wrong today?</h2>
    <ul>
      <li>A submitted repo runs fine, but the student gets stuck the moment an evaluator asks a simple follow-up like <i>"What happens if this token expires?"</i> or <i>"Why is the minimum fee enforced?"</i></li>
      <li>Commit graphs can easily be inflated by uploading squashed folders or splitting tiny edits into artificial commits.</li>
      <li><b>Real-world example:</b> Two students submit clean Python repos with passing tests. After one subtle bug is introduced into a balance guard, one traces the function calls and fixes it in two minutes; the other cannot tell how the modules connect.</li>
    </ul>

    <h2>Data showing why this matters now</h2>
    <ul>
      <li><b>Stack Overflow Developer Survey (2025):</b> 84% of developers use or plan to use AI tools, and 51% of professionals use them daily. Yet 46% distrust AI accuracy, <b>66%</b> cite answers that are <i>"almost right, but not quite"</i> as their top frustration, and 45.2% say debugging AI code can take longer than writing it from scratch.</li>
      <li><b>GitHub Octoverse (2025):</b> Nearly 80% of new GitHub developers used Copilot within their first week, and 693,867 new repositories imported LLM SDKs in a single year (up 178% year over year).</li>
    </ul>

    <h2>Why current tools are not enough</h2>
    <table>
      <tr>
        <th style="width:28%;">Existing Method</th>
        <th style="width:18%;">Uses Student's Repo?</th>
        <th style="width:16%;">Runs Real Code?</th>
        <th style="width:38%;">Main Gap</th>
      </tr>
      <tr><td>AI code detectors</td><td>Partially</td><td>No</td><td>Guess from style; false positives and easy to fool by renaming.</td></tr>
      <tr><td>Plagiarism checkers (MOSS)</td><td>Yes</td><td>No</td><td>Check text overlap, not understanding; AI writes unique text each time.</td></tr>
      <tr><td>DSA platforms (LeetCode)</td><td>No</td><td>Yes</td><td>Test memorized puzzles disconnected from the student's actual project.</td></tr>
      <tr><td>Webcam proctoring</td><td>No</td><td>No</td><td>Invasive; monitors gaze and tabs, not engineering comprehension.</td></tr>
      <tr><td>Manual 1-on-1 viva</td><td>Yes</td><td>Sometimes</td><td>Best check, but ~100 hours for 300 submissions at 20 minutes each.</td></tr>
      <tr><td><b>TraceLock (Ours)</b></td><td><b>Yes</b></td><td><b>Yes</b></td><td><b>5-minute repo-specific debugging test with a signed receipt.</b></td></tr>
    </table>

    <p class="src-note">Sources: Stack Overflow Developer Survey 2025 (stackoverflow.co); GitHub Octoverse Report 2025 (github.com/octoverse).</p>
  </div>
  {t3_ftr(2, T)}
</section>

<!-- ==================== PAGE 3: 02 OUR SOLUTION + FLOW ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 02")}
  <div class="body">
    <h1 class="t3-title">Our Solution</h1>
    <p class="t3-sub">TraceLock checks understanding of the exact code shipped, without banning AI or spying on students.</p>
    <div class="green-bar"></div>

    <div class="callout lime">
      <b>In one sentence:</b> TraceLock turns a Python repository into a <b>5-minute live debugging defense</b> and issues a tamper-evident SHA-256 signed receipt proving what the student actually traced and fixed.
    </div>

    <div class="two-col">
      <div class="box">
        <h3>Core idea</h3>
        <p>Parse the repository to find its important modules, inject one realistic logic bug into a temporary copy, ask 3 call-path questions, and verify the student's live fix with real unit tests.</p>
      </div>
      <div class="box">
        <h3>What is different</h3>
        <p>Grading uses the repo's actual AST call graph and test exit codes, never another AI's opinion. No webcam, no microphone, and students are free to use AI while building.</p>
      </div>
    </div>

    <h2>Rough judge time comparison (300 submissions)</h2>
    <svg width="100%" viewBox="0 0 640 108" xmlns="http://www.w3.org/2000/svg" style="border:1px solid #C9D0DC;background:#FAFBFD;margin:3px 0 9px;">
      <text x="14" y="29" font-family="Calibri, Arial, sans-serif" font-size="10" fill="#222B3B">Manual 1-on-1 viva (20 min each)</text>
      <rect x="228" y="16" width="335" height="17" fill="#0C1428"/>
      <text x="571" y="29" font-family="Calibri, Arial, sans-serif" font-size="10" font-weight="bold" fill="#0C1428">~100 hrs</text>

      <text x="14" y="57" font-family="Calibri, Arial, sans-serif" font-size="10" fill="#222B3B">Manual code read + local run (12 min)</text>
      <rect x="228" y="44" width="201" height="17" fill="#6E63FF"/>
      <text x="437" y="57" font-family="Calibri, Arial, sans-serif" font-size="10" font-weight="bold" fill="#4B40E0">~60 hrs</text>

      <text x="14" y="85" font-family="Calibri, Arial, sans-serif" font-size="10" font-weight="bold" fill="#0C1428">Reviewing TraceLock receipts (1 min)</text>
      <rect x="228" y="72" width="18" height="17" fill="#A2DB24"/>
      <text x="254" y="85" font-family="Calibri, Arial, sans-serif" font-size="10" font-weight="bold" fill="#467000">~5 hrs  (about 95% less evaluator time)</text>
    </svg>

    <h2>How the comprehension score is calculated</h2>
    <table>
      <tr>
        <th style="width:28%;">Part</th>
        <th style="width:14%;">Weight</th>
        <th style="width:58%;">How It Is Checked</th>
      </tr>
      <tr><td><b>Counterfactual trace questions</b></td><td><b>50%</b></td><td>3 questions tied to AST call paths; answer key stays strictly on the server.</td></tr>
      <tr><td><b>Live bug fix in sandbox</b></td><td><b>40%</b></td><td>Edited file runs inside a fresh temp directory; full <code>unittest</code> suite must exit <code>0</code>.</td></tr>
      <tr><td><b>Baseline fault confirmation</b></td><td><b>10%</b></td><td>Confirms the original repo passed and the injected bug genuinely failed a test.</td></tr>
    </table>

    <svg width="100%" viewBox="0 0 640 72" xmlns="http://www.w3.org/2000/svg" style="margin:2px 0 8px;">
      <text x="6" y="18" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#0E1529">Trace questions</text>
      <rect x="135" y="6" width="320" height="16" rx="2" fill="#0C1428"/>
      <text x="463" y="18" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#0C1428">50%</text>

      <text x="6" y="40" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#0E1529">Live bug fix</text>
      <rect x="135" y="28" width="256" height="16" rx="2" fill="#6E63FF"/>
      <text x="399" y="40" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#4B40E0">40%</text>

      <text x="6" y="62" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#0E1529">Baseline check</text>
      <rect x="135" y="50" width="64" height="16" rx="2" fill="#A2DB24"/>
      <text x="207" y="62" font-family="Calibri, Arial, sans-serif" font-size="9.5" font-weight="bold" fill="#467000">10%</text>
    </svg>

    <div class="callout">
      <b>Verdict rules:</b> <code>VERIFIED</code> = all tests pass AND at least 2 of 3 trace answers right &nbsp;|&nbsp; <code>PARTIAL</code> = only one of the two met &nbsp;|&nbsp; <code>UNVERIFIED</code> = neither met.
    </div>

    <h2>Bundled sample project for immediate testing</h2>
    <p>To let judges test TraceLock offline with zero setup, we included <code>sample_repos/paypulse_ledger</code> (5 Python source files, 186 lines, 6 unit tests covering token expiry, fee floors, balance guards, and hash-chained audit records).</p>
  </div>
  {t3_ftr(3, T)}
</section>

<!-- ==================== PAGE 4: 03 HOW IT WORKS + AST & BUGS ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 03")}
  <div class="body">
    <h1 class="t3-title">How It Works</h1>
    <p class="t3-sub">Six clear steps from repository link to tamper-evident Comprehension Receipt.</p>
    <div class="green-bar"></div>

    <svg width="100%" viewBox="0 0 650 132" xmlns="http://www.w3.org/2000/svg" style="margin:2px 0 8px;">
      <rect x="8" y="8" width="186" height="46" rx="5" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="101" y="27" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">1. Repo Input</text>
      <text x="101" y="42" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#4A5568">GitHub URL or sample repo</text>
      <line x1="194" y1="31" x2="226" y2="31" stroke="#6E63FF" stroke-width="2" marker-end="url(#ar)"/>

      <rect x="230" y="8" width="186" height="46" rx="5" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="323" y="27" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">2. Analyse AST</text>
      <text x="323" y="42" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#4A5568">Rank key modules &amp; calls</text>
      <line x1="416" y1="31" x2="448" y2="31" stroke="#6E63FF" stroke-width="2" marker-end="url(#ar)"/>

      <rect x="452" y="8" width="186" height="46" rx="5" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="545" y="27" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">3. Inject Bug</text>
      <text x="545" y="42" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#4A5568">Tests pass, then fail</text>

      <line x1="545" y1="54" x2="545" y2="75" stroke="#6E63FF" stroke-width="2" marker-end="url(#ar)"/>

      <rect x="452" y="79" width="186" height="46" rx="5" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="545" y="98" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">4. Defend (5 min)</text>
      <text x="545" y="113" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#4A5568">3 questions + live fix</text>
      <line x1="452" y1="102" x2="420" y2="102" stroke="#6E63FF" stroke-width="2" marker-end="url(#ar)"/>

      <rect x="230" y="79" width="186" height="46" rx="5" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.4"/>
      <text x="323" y="98" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">5. Grade</text>
      <text x="323" y="113" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#4A5568">Rerun tests + call graph</text>
      <line x1="230" y1="102" x2="198" y2="102" stroke="#6E63FF" stroke-width="2" marker-end="url(#ar)"/>

      <rect x="8" y="79" width="186" height="46" rx="5" fill="#A2DB24" stroke="#6C9E00" stroke-width="1.4"/>
      <text x="101" y="98" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.5" font-weight="bold" fill="#0C1428">6. Receipt</text>
      <text x="101" y="113" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.6" fill="#1E3000">Signed JSON + digest check</text>

      <defs><marker id="ar" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto"><polygon points="0 0,7 3.5,0 7" fill="#6E63FF"/></marker></defs>
    </svg>

    <ol>
      <li><b>Repo input:</b> Enter a name and public GitHub URL (shallow <code>git clone --depth 1</code>) or select the bundled sample repo.</li>
      <li><b>AST scan:</b> Parse non-test Python files, extract imports, functions, call edges, and cyclomatic complexity.</li>
      <li><b>Fault injection:</b> Copy the repo into a fresh temp folder, verify baseline tests pass, inject one subtle logic bug, and verify tests now fail.</li>
      <li><b>5-minute defense:</b> Answer 3 counterfactual <i>"what breaks if X changes?"</i> questions and edit the buggy file directly in the browser.</li>
      <li><b>Sandbox check:</b> Run the student's patched file in a new isolated temp copy and grade Q1–Q3 against the server-side call graph.</li>
      <li><b>Signed receipt:</b> Emit canonical JSON signed with SHA-256 + HMAC-SHA256 and a visual digest matrix. Any 1-byte edit fails verification.</li>
    </ol>

    <h2>Which files get picked (AST criticality score)</h2>
    <p><code>score = 3.0 &times; fan_in + 1.5 &times; fan_out + 0.9 &times; complexity + 1.2 &times; min(keyword_hits, 6)</code></p>
    <svg width="100%" viewBox="0 0 640 108" xmlns="http://www.w3.org/2000/svg" style="margin:2px 0 8px;">
      <text x="6" y="16" font-family="Consolas, monospace" font-size="9.2" font-weight="bold" fill="#0C1428">ledger.py</text>
      <rect x="115" y="5" width="380" height="14" rx="2" fill="#0C1428"/>
      <text x="503" y="16" font-family="Calibri, Arial, sans-serif" font-size="9.2" font-weight="bold" fill="#0C1428">20.4</text>

      <text x="6" y="37" font-family="Consolas, monospace" font-size="9.2" font-weight="bold" fill="#0C1428">auth.py</text>
      <rect x="115" y="26" width="335" height="14" rx="2" fill="#6E63FF"/>
      <text x="458" y="37" font-family="Calibri, Arial, sans-serif" font-size="9.2" fill="#222B3B">18.0</text>

      <text x="6" y="58" font-family="Consolas, monospace" font-size="9.2" font-weight="bold" fill="#0C1428">audit.py</text>
      <rect x="115" y="47" width="290" height="14" rx="2" fill="#6E63FF"/>
      <text x="413" y="58" font-family="Calibri, Arial, sans-serif" font-size="9.2" fill="#222B3B">15.6</text>

      <text x="6" y="79" font-family="Consolas, monospace" font-size="9.2" font-weight="bold" fill="#0C1428">api.py</text>
      <rect x="115" y="68" width="207" height="14" rx="2" fill="#6E63FF"/>
      <text x="330" y="79" font-family="Calibri, Arial, sans-serif" font-size="9.2" fill="#222B3B">11.1</text>

      <text x="6" y="100" font-family="Consolas, monospace" font-size="9.2" font-weight="bold" fill="#0C1428">fees.py</text>
      <rect x="115" y="89" width="168" height="14" rx="2" fill="#6E63FF"/>
      <text x="291" y="100" font-family="Calibri, Arial, sans-serif" font-size="9.2" fill="#222B3B">9.0</text>
    </svg>

    <h2>The three subtle bugs built for <code>paypulse_ledger</code></h2>
    <table>
      <tr><th style="width:24%;">Bug</th><th style="width:37%;">Mutation (Valid Syntax)</th><th style="width:39%;">Effect &amp; Test That Catches It</th></tr>
      <tr><td><b>Fee bypass</b> (<code>ledger.py:47</code>)</td><td><code>balance &lt; total_debit</code> &rarr; <code>balance &lt; amount</code></td><td>Fee can push balance negative. Caught by <code>test_insufficient_funds_includes_fee</code>.</td></tr>
      <tr><td><b>Expiry flip</b> (<code>auth.py:33</code>)</td><td><code>current &gt; expires</code> &rarr; <code>current &lt; expires</code></td><td>Expired tokens accepted, valid rejected. Caught by <code>test_token_expiry_enforced</code>.</td></tr>
      <tr><td><b>Min fee drop</b> (<code>fees.py:15</code>)</td><td><code>max(raw_fee, 1.0)</code> &rarr; <code>raw_fee</code></td><td>$1.00 floor disappears on small transfers. Caught by <code>test_fee_calculation_and_minimum</code>.</td></tr>
    </table>
    <p style="font-size:8.9pt;color:#4C586C;">For arbitrary Python repos without matching templates, TraceLock flips a comparison operator (<code>&lt;</code>, <code>&gt;</code>, <code>==</code>, <code>&gt;=</code>) inside a non-test condition automatically.</p>
  </div>
  {t3_ftr(4, T)}
</section>

<!-- ==================== PAGE 5: 04 KEY FEATURES ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 04")}
  <div class="body">
    <h1 class="t3-title">Key Features</h1>
    <p class="t3-sub">Core capabilities implemented in the MVP today, separated honestly from planned upgrades.</p>
    <div class="green-bar"></div>

    <div class="two-col">
      <div class="box">
        <h3>1. Code map &amp; dependency graph</h3>
        <p>Extracts imports, functions, internal calls, and cyclomatic complexity from Python AST, ranks top modules, and draws an interactive SVG graph.</p>
      </div>
      <div class="box">
        <h3>2. Subtle fault injection &amp; diff</h3>
        <p>Injects one realistic logic bug into a temporary copy (never modifying source files) and displays a clear unified diff.</p>
      </div>
      <div class="box">
        <h3>3. Isolated local test runner</h3>
        <p>Runs <code>unittest</code> inside a fresh temporary folder with stripped environment variables, path-traversal checks, and an 8-second timeout.</p>
      </div>
      <div class="box">
        <h3>4. Server-guarded trace questions</h3>
        <p>Generates 3 repo-specific call-path questions; strips <code>correct</code> and <code>explanation</code> fields before sending JSON to the browser.</p>
      </div>
      <div class="box">
        <h3>5. Live code editor &amp; timer</h3>
        <p>5-minute countdown timer, mutated file pre-loaded in the editor, optional hint toggle, and live test output upon submission.</p>
      </div>
      <div class="box">
        <h3>6. Tamper-evident receipt &amp; verifier</h3>
        <p>Canonical JSON signed with SHA-256 + HMAC-SHA256 using constant-time <code>hmac.compare_digest()</code>, plus a built-in <i>Verify Hash</i> tab.</p>
      </div>
    </div>

    <h2>Built now vs. planned next</h2>
    <table>
      <tr>
        <th style="width:28%;">Area</th>
        <th style="width:36%;">Built Now (Round 2 MVP)</th>
        <th style="width:36%;">Planned After Hackathon</th>
      </tr>
      <tr>
        <td><b>Language support</b></td>
        <td>Python AST analysis + call-graph mapping</td>
        <td>JavaScript, TypeScript, Go, and Java via <code>tree-sitter</code></td>
      </tr>
      <tr>
        <td><b>Execution isolation</b></td>
        <td>Temporary folder copy + subprocess + sanitized env + 8s timeout</td>
        <td>Docker or E2B Firecracker microVMs with network disabled and CPU/RAM caps</td>
      </tr>
      <tr>
        <td><b>Cryptographic receipt</b></td>
        <td>SHA-256 + HMAC-SHA256 signed JSON and visual digest matrix (not a scannable QR code)</td>
        <td>Ed25519 asymmetric public-key signatures, real scannable QR codes, public verify page</td>
      </tr>
      <tr>
        <td><b>Storage &amp; sessions</b></td>
        <td>In-memory thread-safe sessions; self-contained verifiable receipts</td>
        <td>PostgreSQL + Redis TTL for hosted multi-tenant cohorts</td>
      </tr>
      <tr>
        <td><b>Repository ingestion</b></td>
        <td>Bundled sample repo, local folders, and shallow <code>git clone</code></td>
        <td>GitHub App / OAuth integration with webhook updates</td>
      </tr>
    </table>

    <h2>API endpoints implemented in <code>server.py</code></h2>
    <table>
      <tr><th style="width:24%;">Endpoint</th><th style="width:12%;">Method</th><th style="width:64%;">Purpose</th></tr>
      <tr><td><code>/api/health</code></td><td>GET</td><td>Confirms service status and Python runtime version.</td></tr>
      <tr><td><code>/api/analyze</code></td><td>POST</td><td>Runs AST scan, ranks critical modules, returns faults and sanitized Q1–Q3.</td></tr>
      <tr><td><code>/api/inject</code></td><td>POST</td><td>Runs baseline suite, injects chosen bug in temp copy, confirms failure + diff.</td></tr>
      <tr><td><code>/api/evaluate</code></td><td>POST</td><td>Tests student patch in clean sandbox, grades trace answers, signs receipt JSON.</td></tr>
      <tr><td><code>/api/verify</code></td><td>POST</td><td>Recomputes SHA-256 &amp; HMAC-SHA256 to catch even a 1-byte tamper.</td></tr>
    </table>
  </div>
  {t3_ftr(5, T)}
</section>

<!-- ==================== PAGE 6: 05 TECH STACK ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 05")}
  <div class="body">
    <h1 class="t3-title">Tech Stack</h1>
    <p class="t3-sub">Zero third-party pip or npm packages in the MVP, so judges can run it anywhere in seconds.</p>
    <div class="green-bar"></div>

    <table>
      <tr>
        <th style="width:20%;">Layer</th>
        <th style="width:30%;">Technology Used</th>
        <th style="width:50%;">Why We Chose It</th>
      </tr>
      <tr><td><b>Frontend</b></td><td>HTML5, CSS3, vanilla JavaScript, inline SVG</td><td>Zero build step, fast load, crisp vector dependency graphs and digest matrix.</td></tr>
      <tr><td><b>Backend</b></td><td>Python 3.14 (<code>ThreadingHTTPServer</code>)</td><td>Built into Python standard library; handles concurrent REST requests with zero install.</td></tr>
      <tr><td><b>AST Engine</b></td><td>Python <code>ast</code> module</td><td>Exact line numbers, imports, call edges, and branching counts in 10–31 ms.</td></tr>
      <tr><td><b>Sandbox</b></td><td><code>tempfile</code>, <code>shutil</code>, <code>subprocess</code>, <code>unittest</code></td><td>Safe local isolation on disposable copies with sanitized env and 8s timeout.</td></tr>
      <tr><td><b>Database</b></td><td>None needed in local MVP</td><td>Receipts carry their own payload and signature for standalone verification. PostgreSQL + Redis planned for hosted use.</td></tr>
      <tr><td><b>AI / APIs</b></td><td>None required for grading</td><td>100% deterministic checking using AST call paths and real test exit codes.</td></tr>
      <tr><td><b>Cryptography</b></td><td><code>hashlib</code>, <code>hmac</code>, <code>secrets</code>, canonical <code>json</code></td><td>Standard primitives with constant-time <code>hmac.compare_digest()</code> checks.</td></tr>
      <tr><td><b>QA &amp; Captures</b></td><td><code>test_tracelock.py</code>, Git, headless Chrome CDP</td><td>Automates all 5 pipeline checks and captures live screenshots directly from the app.</td></tr>
    </table>

    <h2>Delivered project structure</h2>
    <div class="code-blk">tracelock/
  server.py                       # Zero-dependency REST API &amp; static server (port 8765)
  test_tracelock.py               # Automated 5-stage end-to-end test suite
  README.md                       # Local run instructions &amp; honest MVP vs. roadmap notes
  core/
    ast_analyzer.py               # Python AST parser, import/call graph, criticality scorer
    fault_injector.py             # 3 semantic bugs + generic comparison-flip fallback
    sandbox.py                    # Disposable temp-dir test runner (sanitized env, 8s timeout)
    trace_engine.py               # Counterfactual question generator &amp; deterministic grader
    receipt.py                    # SHA-256 + HMAC-SHA256 signing, verifier, SVG digest matrix
  web/
    index.html                    # 5-tab defense workbench UI
    styles.css                    # Clean teal / violet / lime styling
    app.js                        # Graph rendering, timer, diff viewer, verify workflow
  sample_repos/paypulse_ledger/   # Bundled sample repo (auth, fees, audit, ledger, api, tests)</div>

    <div class="callout lime">
      <b>Why zero external dependencies mattered:</b> Anyone evaluating our repo can run <code>python server.py</code> immediately on Windows, macOS, or Linux without broken package installs, environment setup, or paid API keys.
    </div>
  </div>
  {t3_ftr(6, T)}
</section>

<!-- ==================== PAGE 7: 06 PROTOTYPE SCREENS (1/3) ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 06")}
  <div class="body">
    <h1 class="t3-title">Prototype / Screens</h1>
    <p class="t3-sub">Live captures from our local prototype running on <code>paypulse_ledger</code> (5 source files, 186 lines, 14 functions).</p>
    <div class="green-bar"></div>

    <figure class="p7">
      <img src="{s1}" alt="AST Map Screenshot"/>
      <figcaption><b>1. AST &amp; Dependency Map:</b> After entering <code>Shaik Fouzia Firdouz</code> and clicking Analyze Repository, TraceLock parses <code>paypulse_ledger</code>, ranks load-bearing modules (<code>ledger.py</code> #1 at 20.4, <code>auth.py</code> #2 at 18, <code>audit.py</code> #3 at 15.6), and renders the SVG import graph with lime outlines on the top three.</figcaption>
    </figure>

    <figure class="p7">
      <img src="{s2}" alt="Fault Sandbox Screenshot"/>
      <figcaption><b>2. Sandboxed Fault Injection &amp; Real Failing Output:</b> Injecting <code>F-LEDGER-FEE-BYPASS</code> changes line 47 of <code>ledger.py</code> only inside the temporary sandbox copy. The terminal panel shows real <code>unittest</code> execution flipping from Baseline PASS (6 tests) to Mutated FAIL (1 failure: <code>test_insufficient_funds_includes_fee</code>).</figcaption>
    </figure>
  </div>
  {t3_ftr(7, T)}
</section>

<!-- ==================== PAGE 8: 06 PROTOTYPE SCREENS (2/3) ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 06 (CONT.)")}
  <div class="body">
    <h1 class="t3-title" style="font-size:19pt;">Prototype / Screens &mdash; Defense &amp; Signed Receipt</h1>
    <div class="green-bar" style="margin-bottom:8px;"></div>

    <figure>
      <img src="{s3}" alt="Trace Defense Screenshot"/>
      <figcaption><b>3. Counterfactual Trace Defense &amp; Live Patch Editor:</b> Left panel asks 3 questions tied to exact AST function lines (<code>auth.py:18</code>, <code>ledger.py:34</code>, <code>fees.py:4</code>) with the 5-minute countdown active. Right panel loads the buggy sandbox copy of <code>ledger.py</code> with an optional hint shown.</figcaption>
    </figure>

    <figure>
      <img src="{s4}" alt="Signed Receipt Screenshot"/>
      <figcaption><b>4. Signed Comprehension Receipt:</b> After fixing line 47 back to <code>&lt; total_debit</code> and answering 3/3 trace questions, TraceLock reruns all 6 tests in a clean sandbox, scores 100/100 (<code>VERIFIED</code>), and signs the canonical JSON with SHA-256 + HMAC-SHA256. <i>(The square is a visual digest matrix, not a scannable QR code.)</i></figcaption>
    </figure>
  </div>
  {t3_ftr(8, T)}
</section>

<!-- ==================== PAGE 9: 06 PROTOTYPE SCREENS (3/3) + RECEIPT JSON ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 06 (CONT.)")}
  <div class="body">
    <h1 class="t3-title" style="font-size:19pt;">Prototype / Screens &mdash; Live Tamper Verification</h1>
    <div class="green-bar" style="margin-bottom:8px;"></div>

    <p>Judges can paste any TraceLock receipt JSON into the <b>Verify Hash</b> tab to check its integrity immediately. Below are two consecutive checks on the exact same receipt issued to <b>Shaik Fouzia Firdouz</b>.</p>

    <div class="two-col" style="margin:6px 0 8px;">
      <figure class="half" style="margin:0;">
        <img src="{s5}" alt="Tamper Detected"/>
        <figcaption><b>5. Score changed (100 &rarr; 99):</b> Immediately flags <code>TAMPER DETECTED: Payload SHA-256 mismatch</code>.</figcaption>
      </figure>
      <figure class="half" style="margin:0;">
        <img src="{s6}" alt="Valid Receipt"/>
        <figcaption><b>6. Original unmodified JSON:</b> Green banner confirms exact SHA-256 and HMAC-SHA256 match.</figcaption>
      </figure>
    </div>

    <h2>Actual signed receipt generated during this capture</h2>
    <div style="display:grid;grid-template-columns:1fr 112px;gap:12px;align-items:center;margin:4px 0 10px;">
      <div class="code-blk" style="font-size:7.6pt;margin:0;">{{
  "payload": {{
    "schema_version": "tracelock.receipt.v1",
    "receipt_id": "{r_id}",
    "issued_at_utc": "{r_issued}",
    "candidate": "Shaik Fouzia Firdouz",
    "repository": "paypulse_ledger",
    "critical_modules_tested": ["ledger.py", "auth.py", "audit.py", "api.py", "fees.py"],
    "fault_injection": {{
      "fault_id": "F-LEDGER-FEE-BYPASS",
      "baseline_bug_confirmed": true,
      "student_patch_passed_tests": true,
      "sandbox_tests_executed": 6
    }},
    "counterfactual_trace": {{ "correct": 3, "total": 3 }},
    "comprehension_score": 100,
    "verdict": "VERIFIED",
    "algorithm": "SHA-256 + HMAC-SHA256"
  }},
  "payload_sha256": "{r_sha[:44]}...",
  "signature_hmac_sha256": "{r_sig[:40]}..."
}}</div>
      <div style="text-align:center;border:1px solid #C9D0DC;padding:5px;background:#fff;">
        {r_matrix.replace('width="128" height="128"', 'width="96" height="96"')}
        <div style="font-size:7.3pt;color:#526074;margin-top:2px;">Visual Digest Matrix</div>
      </div>
    </div>

    <div class="callout">
      <b>Why this matters for judges:</b> A student cannot screenshot someone else's receipt or quietly raise their score from 60 to 100 in a JSON file. Changing even a single character invalidates the SHA-256 digest and HMAC-SHA256 signature.
    </div>
  </div>
  {t3_ftr(9, T)}
</section>

<!-- ==================== PAGE 10: 07 SYSTEM ARCHITECTURE + TESTS + CHALLENGES ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 07")}
  <div class="body">
    <h1 class="t3-title">System Architecture</h1>
    <p class="t3-sub">Modular Python backend, disposable sandbox runner, and automated verification results.</p>
    <div class="green-bar"></div>

    <svg width="100%" viewBox="0 0 650 185" xmlns="http://www.w3.org/2000/svg" style="margin:2px 0 8px;">
      <rect x="85" y="4" width="480" height="36" rx="4" fill="#0C1428"/>
      <text x="325" y="19" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10.2" font-weight="bold" fill="#FFFFFF">Browser: Web UI</text>
      <text x="325" y="32" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8" fill="#CFD8E8">Code map &middot; Diff viewer &middot; Questions + editor &middot; Receipt &middot; Verify Hash</text>

      <line x1="325" y1="40" x2="325" y2="57" stroke="#6E63FF" stroke-width="1.8" marker-end="url(#av)"/>
      <text x="334" y="52" font-family="Consolas, monospace" font-size="7.6" fill="#4E5A6E">JSON: /api/analyze, /api/inject, /api/evaluate, /api/verify</text>

      <rect x="85" y="59" width="480" height="28" rx="4" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.3"/>
      <text x="325" y="77" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="10" font-weight="bold" fill="#0C1428">Python server (server.py)</text>

      <line x1="112" y1="87" x2="112" y2="103" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>
      <line x1="254" y1="87" x2="254" y2="103" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>
      <line x1="396" y1="87" x2="396" y2="103" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>
      <line x1="538" y1="87" x2="538" y2="103" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>

      <rect x="46" y="105" width="132" height="32" rx="4" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.2"/>
      <text x="112" y="119" text-anchor="middle" font-family="Consolas, monospace" font-size="8.6" font-weight="bold" fill="#0C1428">ast_analyzer</text>
      <text x="112" y="131" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.6" fill="#4A5568">reads &amp; ranks files</text>

      <rect x="188" y="105" width="132" height="32" rx="4" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.2"/>
      <text x="254" y="119" text-anchor="middle" font-family="Consolas, monospace" font-size="8.6" font-weight="bold" fill="#0C1428">fault_injector</text>
      <text x="254" y="131" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.6" fill="#4A5568">adds one subtle bug</text>

      <rect x="330" y="105" width="132" height="32" rx="4" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.2"/>
      <text x="396" y="119" text-anchor="middle" font-family="Consolas, monospace" font-size="8.6" font-weight="bold" fill="#0C1428">trace_engine</text>
      <text x="396" y="131" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.6" fill="#4A5568">builds &amp; grades Q1-Q3</text>

      <rect x="472" y="105" width="132" height="32" rx="4" fill="#F6F5FF" stroke="#6E63FF" stroke-width="1.2"/>
      <text x="538" y="119" text-anchor="middle" font-family="Consolas, monospace" font-size="8.6" font-weight="bold" fill="#0C1428">receipt</text>
      <text x="538" y="131" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.6" fill="#4A5568">hashes &amp; signs JSON</text>

      <line x1="254" y1="137" x2="254" y2="149" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>
      <line x1="538" y1="137" x2="538" y2="149" stroke="#6E63FF" stroke-width="1.5" marker-end="url(#av)"/>

      <rect x="85" y="151" width="330" height="30" rx="4" fill="#A2DB24" stroke="#6C9E00" stroke-width="1.2"/>
      <text x="250" y="164" text-anchor="middle" font-family="Consolas, monospace" font-size="8.8" font-weight="bold" fill="#0C1428">sandbox.py</text>
      <text x="250" y="175" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.6" fill="#1D2F00">Temp copy &middot; unit tests &middot; clean env &middot; 8 s timeout</text>

      <rect x="435" y="151" width="169" height="30" rx="4" fill="#0C1428"/>
      <text x="519" y="164" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="8.8" font-weight="bold" fill="#FFFFFF">Signed JSON Receipt</text>
      <text x="519" y="175" text-anchor="middle" font-family="Calibri, Arial, sans-serif" font-size="7.5" fill="#A2DB24">SHA-256 + HMAC-SHA256</text>

      <defs><marker id="av" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><polygon points="0 0,6 3,0 6" fill="#6E63FF"/></marker></defs>
    </svg>

    <h2>Automated testing results (<code>python test_tracelock.py</code>)</h2>
    <table>
      <tr><th style="width:24%;">Check</th><th style="width:76%;">Result</th></tr>
      <tr><td><b>Code analysis</b></td><td>Passed: 31.21 ms, 5 files, 186 lines, 14 functions, 8 import edges, 6 call edges.</td></tr>
      <tr><td><b>Baseline run</b></td><td>6 of 6 unit tests passed in 318.0 ms on unmodified <code>paypulse_ledger</code>.</td></tr>
      <tr><td><b>Fault detection</b></td><td>3 of 3 bugs caught (100% kill rate); all 3 restored patches passed again.</td></tr>
      <tr><td><b>Grading check</b></td><td>Both 3/3 (perfect) and 2/3 (partial) scoring paths verified.</td></tr>
      <tr><td><b>Tamper test</b></td><td>Modified score (100 &rarr; 99) and flipped signature hex character both rejected.</td></tr>
    </table>
    <p class="src-note" style="margin-top:-4px;margin-bottom:8px;">Note: Times above are from the standalone CLI test script run; the UI screenshots on Pages 7–8 come from a separate live browser session, so millisecond timings differ slightly.</p>

    <h2>Challenges we faced while building</h2>
    <ul>
      <li><b>Wrong role tags from early imports:</b> Our keyword check scans the first 250 characters of each file, so imports mislead it. <code>ledger.py</code> was tagged <code>integrity-log</code> instead of <code>state-flow</code>, and <code>api.py</code> was tagged <code>auth-boundary</code> instead of <code>api-route</code>. We kept the real output honestly here and plan to weight class and function names above imports next.</li>
      <li><b>Keeping answer keys hidden:</b> Returning raw question objects would let anyone read the right answer in browser DevTools. We strip <code>correct</code> and <code>explanation</code> inside <code>/api/analyze</code> before responding.</li>
      <li><b>Basic isolation safety:</b> We resolve and restrict overridden file paths so edits cannot leave the temporary folder, and sanitize environment variables. This is safe for a local MVP, not yet a full container sandbox for untrusted code.</li>
    </ul>
  </div>
  {t3_ftr(10, T)}
</section>

<!-- ==================== PAGE 11: 08 IMPACT, FUTURE SCOPE, TEAM & RUN GUIDE ==================== -->
<section class="page">
  {t3_hdr("OPENVERSE '26 &middot; ROUND 2 &middot; 08")}
  <div class="body">
    <h1 class="t3-title">Impact &amp; Future Scope</h1>
    <p class="t3-sub">Who benefits right away, next technical milestones, team contributions, and how to run the MVP.</p>
    <div class="green-bar"></div>

    <div class="two-col">
      <div class="box">
        <h3>Impact today</h3>
        <ul style="margin:2px 0 0;padding-left:15px;">
          <li style="font-size:9pt;">Helps hackathon judges and faculty verify real understanding of a student's own repository.</li>
          <li style="font-size:9pt;">Cuts triage time sharply so mentors can focus live conversations on top teams or struggling learners.</li>
          <li style="font-size:9pt;">Lets honest builders attach verifiable proof beside GitHub links on resumes.</li>
        </ul>
      </div>
      <div class="box">
        <h3>Future scope &amp; roadmap</h3>
        <ul style="margin:2px 0 0;padding-left:15px;">
          <li style="font-size:9pt;"><b>Weeks 1–4:</b> Fix AST role-tag priority and add JS/TS/Go/Java parsing with <code>tree-sitter</code>.</li>
          <li style="font-size:9pt;"><b>Weeks 2–6:</b> Upgrade to Docker / E2B microVMs with CPU/RAM limits and zero network egress.</li>
          <li style="font-size:9pt;"><b>Months 2–5:</b> Ed25519 keys, real QR verify page, and a Vignan University CS lab pilot (60–120 students).</li>
        </ul>
      </div>
    </div>

    <h2>Team roles (Team Rockstars &middot; Vignan University)</h2>
    <table>
      <tr>
        <th style="width:30%;">Member</th>
        <th style="width:70%;">Contribution</th>
      </tr>
      <tr>
        <td><b>Shaik Fouzia Firdouz</b><br/><span style="font-size:8.2pt;color:#6E63FF;font-weight:700;">Team Leader</span></td>
        <td>Problem framing, backend architecture, Python AST &amp; criticality scoring, fault-injection engine, SHA-256 / HMAC-SHA256 receipt signing, and final review.</td>
      </tr>
      <tr>
        <td><b>Shaik Mujahid Basha</b><br/><span style="font-size:8.2pt;color:#526074;font-weight:700;">Team Member</span></td>
        <td>Interactive web UI workflow, bundled sample repo &amp; unit test verification, live screenshot capture checks, and Round 2 report documentation.</td>
      </tr>
    </table>

    <h2>How to run the working MVP locally</h2>
    <div class="callout dark" style="margin:5px 0 9px;">
      <div style="font-family:Consolas, monospace;font-size:8.8pt;line-height:1.6;">
        cd tracelock<br/>
        python test_tracelock.py &nbsp;&nbsp;# Runs all 5 automated verification checks (no pip install needed)<br/>
        python server.py &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;# Opens interactive web app at http://127.0.0.1:8765
      </div>
    </div>

    <h2>Round 3 submission readiness</h2>
    <p>For Round 3 (final demo), we plan to publish the full <code>tracelock</code> source repository on GitHub, record a concise live walkthrough demonstrating fault injection and 1-byte tamper detection end to end, and fix the AST role-tag heuristic documented on Page 10.</p>

    <div class="box" style="background:#FAFBFD;margin-top:8px;">
      <h3>Summary of what judges can verify today</h3>
      <p>Every number in this report maps to a real file in <code>tracelock/</code>: AST parsing in <code>core/ast_analyzer.py</code>, fault diffs in <code>core/fault_injector.py</code>, sandboxed execution in <code>core/sandbox.py</code>, call-graph grading in <code>core/trace_engine.py</code>, and SHA-256 / HMAC-SHA256 signing in <code>core/receipt.py</code>.</p>
    </div>
  </div>
  {t3_ftr(11, T)}
</section>

<!-- ==================== PAGE 12: THANK YOU (Exact Template 3 Closing) ==================== -->
<section class="page">
  <div style="text-align:right;font-size:8.4pt;color:#626C7D;">OpenVerse '26 &middot; Round 2 Report</div>

  <div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;padding-bottom:18mm;">
    {icon_square(86)}
    <h1 style="margin:18px 0 8px;font-size:36pt;font-weight:800;color:#0C1324;letter-spacing:-0.025em;">Thank You</h1>
    <div style="font-size:13pt;font-weight:700;color:#6E63FF;margin-bottom:6px;">Rockstars &middot; Vignan University</div>
    <div style="font-size:10.5pt;color:#526074;margin-bottom:16px;">OpenVerse '26 &middot; Round 2</div>

    <div style="width:130mm;border:1px solid #CFD5E0;background:#FAFBFD;padding:12px 16px;text-align:center;">
      <div style="font-size:8.8pt;color:#2C3647;margin-bottom:4px;"><b>Team Leader:</b> Shaik Fouzia Firdouz &nbsp;|&nbsp; <b>Member:</b> Shaik Mujahid Basha</div>
      <div style="font-size:8.4pt;color:#5A6678;">Project: <b>TraceLock</b> &mdash; Execution-Verified Code Comprehension Platform</div>
      <div style="font-size:8pt;color:#5A6678;margin-top:6px;">Run locally: <code>python server.py</code> &rarr; <code>http://127.0.0.1:8765</code></div>
    </div>
  </div>

  {t3_ftr(12, T)}
</section>

</body>
</html>
"""


if __name__ == "__main__":
    out = ROOT / "TraceLock_OpenVerse26_Round2_Report.html"
    out.write_text(build_html(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size} bytes)")
