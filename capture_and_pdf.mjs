// Captures full TraceLock v2 screenshots (desktop + tablet + mobile) and prints PDF via headless Chrome/Edge CDP.
import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const ROOT = "C:/Users/yasin/.gemini/antigravity/scratch/tracelock";
const SHOTS_DIR = path.join(ROOT, "report_assets");
fs.mkdirSync(SHOTS_DIR, { recursive: true });

const CHROME_PATHS = [
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
];
const BROWSER = CHROME_PATHS.find((p) => fs.existsSync(p));
if (!BROWSER) throw new Error("No Chrome or Edge binary found");

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function waitForUrl(url, timeoutMs = 12000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    try {
      const res = await fetch(url);
      if (res.ok) return res;
    } catch {}
    await sleep(250);
  }
  throw new Error(`Timed out waiting for ${url}`);
}

class CDP {
  constructor(wsUrl) {
    this.ws = new WebSocket(wsUrl);
    this.id = 0;
    this.pending = new Map();
    this.ready = new Promise((resolve, reject) => {
      this.ws.addEventListener("open", resolve);
      this.ws.addEventListener("error", reject);
    });
    this.ws.addEventListener("message", (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && this.pending.has(msg.id)) {
        const { resolve, reject } = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        if (msg.error) reject(new Error(msg.error.message));
        else resolve(msg.result);
      }
    });
  }
  async send(method, params = {}) {
    await this.ready;
    const id = ++this.id;
    return new Promise((resolve, reject) => {
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  async eval(expr) {
    const res = await this.send("Runtime.evaluate", {
      expression: expr,
      awaitPromise: true,
      returnByValue: true,
    });
    if (res.exceptionDetails) {
      throw new Error(`Eval error: ${JSON.stringify(res.exceptionDetails)}`);
    }
    return res.result?.value;
  }
  async setViewport(width, height, scale = 1.5, mobile = false) {
    await this.send("Emulation.setDeviceMetricsOverride", {
      width,
      height,
      deviceScaleFactor: scale,
      mobile,
    });
    await sleep(250);
  }
  async screenshot(outFile, full = true) {
    const { data } = await this.send("Page.captureScreenshot", {
      format: "png",
      captureBeyondViewport: full,
    });
    fs.writeFileSync(outFile, Buffer.from(data, "base64"));
    console.log("Saved", path.basename(outFile));
  }
  close() {
    this.ws.close();
  }
}

async function main() {
  const mode = process.argv[2] || "shots";

  if (mode === "shots") {
    const server = spawn("python", ["server.py"], {
      cwd: ROOT,
      env: { ...process.env, HOST: "127.0.0.1", PORT: "8765" },
      stdio: ["ignore", "pipe", "pipe"],
    });
    let browser;
    let cdp;
    try {
      await waitForUrl("http://127.0.0.1:8765/api/health", 10000);
      const userDir = path.join(ROOT, ".tmp_chrome_shots");
      fs.rmSync(userDir, { recursive: true, force: true });
      browser = spawn(BROWSER, [
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--window-size=1440,920",
        "--remote-debugging-port=9233",
        `--user-data-dir=${userDir}`,
        "about:blank",
      ]);
      await waitForUrl("http://127.0.0.1:9233/json/version", 10000);
      const tabRes = await fetch("http://127.0.0.1:9233/json/new?http://127.0.0.1:8765/", { method: "PUT" });
      const tab = await tabRes.json();
      cdp = new CDP(tab.webSocketDebuggerUrl);
      await cdp.send("Page.enable");
      await cdp.send("Runtime.enable");
      await cdp.setViewport(1440, 920, 1.5, false);
      await sleep(600);

      // 1. Empty initial state (before analysis)
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_01_empty_state.png"));

      // 2. Honest empty Receipt tab ("No receipt generated")
      await cdp.eval(`document.querySelector('.step-pill[data-view="receipt"]').click()`);
      await sleep(250);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_02_receipt_empty.png"));

      // 3. JavaScript repo analysis (cartguard_js)
      await cdp.eval(`document.querySelector('.step-pill[data-view="analyze"]').click()`);
      await cdp.eval(`document.querySelector('.sample-pill[data-repo="cartguard_js"]').click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("langChip").textContent === "javascript") { clearInterval(t); r(true); } }, 150); })`);
      await sleep(300);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_04_js_ast.png"));

      // 4. Python repo analysis + Live Security Self-Test Drawer
      await cdp.eval(`document.querySelector('.sample-pill[data-repo="paypulse_ledger"]').click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("langChip").textContent === "python") { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`document.getElementById("btnRunSecurity").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("secTitle").textContent.includes("4/4")) { clearInterval(t); r(true); } }, 150); })`);
      await sleep(300);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_03_py_ast_security.png"));

      // Close security drawer & go to Fault Sandbox
      await cdp.eval(`document.getElementById("btnCloseSecurity").click()`);
      await cdp.eval(`document.getElementById("btnGotoFault").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("faultResults").style.display === "grid" && document.getElementById("faultTerminalBox").textContent.includes("FAILED")) { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`document.getElementById("faultTerminalBox").style.maxHeight = "none";`);
      await sleep(300);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_05_fault_sandbox.png"));

      // 5. Trace Defense + Prominent Patch Editor + Quick Test Patch (PASS!)
      await cdp.eval(`document.getElementById("btnGotoTrace").click()`);
      await cdp.eval(`
        ['Q1:A','Q2:B','Q3:B','Q4:B','Q5:A'].forEach(pair => {
          const [q, a] = pair.split(':');
          document.querySelector('input[name="q_' + q + '"][value="' + a + '"]').checked = true;
          document.querySelector('input[name="q_' + q + '"][value="' + a + '"]').dispatchEvent(new Event('change'));
        });
        document.getElementById("rationaleInput").value = "Restoring total_debit ensures the fee cannot push the sender balance negative.";
        document.getElementById("btnHintToggle").click();
        const ed = document.getElementById("patchEditor");
        ed.value = ed.value.replace("if self.balances[sender] < amount:", "if self.balances[sender] < total_debit:");
        ed.dispatchEvent(new Event('input'));
        document.getElementById("btnTestPatch").click();
      `);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("lfStatus").classList.contains("pass")) { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`document.getElementById("lfOutput").style.maxHeight = "none";`);
      await sleep(300);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_06_trace_editor_feedback.png"));

      // 6. Sign Ed25519 Receipt
      await cdp.eval(`document.getElementById("btnEvaluate").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("receiptShell").style.display === "grid") { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`document.getElementById("patchTerminalBox").style.maxHeight = "none";`);
      await sleep(350);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_07_ed25519_receipt.png"));

      const receiptText = await cdp.eval(`document.getElementById("verifyInput").value`);
      fs.writeFileSync(path.join(SHOTS_DIR, "sample_receipt.json"), receiptText, "utf8");

      // 7. Public Verify — 1-Byte Tamper Detected
      await cdp.eval(`document.getElementById("btnTestTamper").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("verifyResult").classList.contains("bad")) { clearInterval(t); r(true); } }, 150); })`);
      await sleep(250);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_08_public_verify_tamper.png"));

      // 8. Public Verify — Valid Ed25519 Receipt
      await cdp.eval(`document.getElementById("btnLoadValid").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("verifyResult").classList.contains("ok")) { clearInterval(t); r(true); } }, 150); })`);
      await sleep(250);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_09_public_verify_valid.png"));

      // 9. Responsive checks: Tablet (768px) & Mobile (390px)
      await cdp.eval(`document.querySelector('.step-pill[data-view="analyze"]').click()`);
      await cdp.setViewport(768, 1024, 1.5, false);
      const tabletOverflow = await cdp.eval(`document.documentElement.scrollWidth > window.innerWidth`);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_resp_tablet.png"));

      await cdp.eval(`document.querySelector('.step-pill[data-view="receipt"]').click()`);
      await cdp.setViewport(390, 844, 2, true);
      const mobileOverflow = await cdp.eval(`document.documentElement.scrollWidth > window.innerWidth`);
      await cdp.screenshot(path.join(SHOTS_DIR, "v2_resp_mobile.png"));

      console.log("RESPONSIVE OVERFLOW:", JSON.stringify({ tabletOverflow, mobileOverflow }));
      console.log("ALL V2 SCREENSHOTS CAPTURED.");
    } finally {
      if (cdp) cdp.close();
      if (browser) browser.kill();
      server.kill();
    }
  } else if (mode === "pdf") {
    const htmlPath = process.argv[3];
    const pdfPath = process.argv[4];
    const userDir = path.join(ROOT, ".tmp_chrome_pdf");
    fs.rmSync(userDir, { recursive: true, force: true });
    const browser = spawn(BROWSER, [
      "--headless=new",
      "--disable-gpu",
      "--no-first-run",
      "--no-default-browser-check",
      "--allow-file-access-from-files",
      "--remote-debugging-port=9234",
      `--user-data-dir=${userDir}`,
      "about:blank",
    ]);
    let cdp;
    try {
      await waitForUrl("http://127.0.0.1:9234/json/version", 10000);
      const fileUrl = "file:///" + path.resolve(htmlPath).replace(/\\/g, "/");
      const tabRes = await fetch(`http://127.0.0.1:9234/json/new?${encodeURIComponent(fileUrl)}`, { method: "PUT" });
      const tab = await tabRes.json();
      cdp = new CDP(tab.webSocketDebuggerUrl);
      await cdp.send("Page.enable");
      await cdp.send("Runtime.enable");
      await sleep(1000);
      await cdp.eval(`document.fonts ? document.fonts.ready : Promise.resolve()`);
      await sleep(300);
      const { data } = await cdp.send("Page.printToPDF", {
        printBackground: true,
        preferCSSPageSize: true,
        displayHeaderFooter: false,
        marginTop: 0,
        marginBottom: 0,
        marginLeft: 0,
        marginRight: 0,
      });
      fs.writeFileSync(pdfPath, Buffer.from(data, "base64"));
      console.log("PDF written to", pdfPath, "bytes:", Buffer.from(data, "base64").length);
    } finally {
      if (cdp) cdp.close();
      browser.kill();
    }
  }
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
