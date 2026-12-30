// Captures real screenshots of the live TraceLock MVP UI using headless Chrome/Edge CDP (zero npm deps, Node 24+).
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

async function waitForUrl(url, timeoutMs = 10000) {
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
  async screenshot(outFile) {
    const { data } = await this.send("Page.captureScreenshot", {
      format: "png",
      captureBeyondViewport: true,
    });
    fs.writeFileSync(outFile, Buffer.from(data, "base64"));
    console.log("Saved", outFile);
  }
  close() {
    this.ws.close();
  }
}

async function main() {
  const mode = process.argv[2] || "shots";

  if (mode === "shots") {
    // 1. Start TraceLock Python server
    const server = spawn("python", ["server.py"], {
      cwd: ROOT,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let browser;
    let cdp;
    try {
      await waitForUrl("http://127.0.0.1:8765/api/health", 10000);

      // 2. Launch headless Chrome with CDP
      const userDir = path.join(ROOT, ".tmp_chrome_shots");
      fs.rmSync(userDir, { recursive: true, force: true });
      browser = spawn(BROWSER, [
        "--headless=new",
        "--disable-gpu",
        "--no-first-run",
        "--no-default-browser-check",
        "--window-size=1440,960",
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
      await cdp.send("Emulation.setDeviceMetricsOverride", {
        width: 1440,
        height: 920,
        deviceScaleFactor: 2,
        mobile: false,
      });
      await sleep(700);

      // Screen 1: Analyze & AST Map
      await cdp.eval(`document.getElementById("btnAnalyze").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("analysisResults").style.display === "grid") { clearInterval(t); r(true); } }, 150); })`);
      await sleep(400);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_01_ast_map.png"));

      // Screen 2: Fault Injection Sandbox (expand terminal box slightly so FAILED summary line is visible!)
      await cdp.eval(`document.getElementById("btnGotoFault").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("faultResults").style.display === "grid") { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`const tb = document.getElementById("faultTerminalBox"); tb.style.maxHeight = "none"; tb.scrollTop = 0;`);
      await sleep(350);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_02_fault_sandbox.png"));

      // Screen 3: Counterfactual Trace Defense + Live Patch Editor
      await cdp.eval(`document.getElementById("btnGotoTrace").click()`);
      await cdp.eval(`
        document.querySelector('input[name="q_Q1"][value="A"]').checked = true;
        document.querySelector('input[name="q_Q2"][value="B"]').checked = true;
        document.querySelector('input[name="q_Q3"][value="B"]').checked = true;
        document.getElementById("btnHintToggle").click();
      `);
      await sleep(400);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_03_trace_defense.png"));

      // Fix the real bug in the live editor and evaluate + sign!
      await cdp.eval(`
        const ed = document.getElementById("patchEditor");
        ed.value = ed.value.replace(
          "if self.balances[sender] < amount:",
          "if self.balances[sender] < total_debit:"
        );
        document.getElementById("btnEvaluate").click();
      `);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("view-receipt").classList.contains("active")) { clearInterval(t); r(true); } }, 150); })`);
      await cdp.eval(`const pb = document.getElementById("patchTerminalBox"); pb.style.maxHeight = "none";`);
      await sleep(400);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_04_signed_receipt.png"));

      // Save sample receipt JSON for embedding real digest in PDF
      const receiptText = await cdp.eval(`document.getElementById("verifyInput").value`);
      fs.writeFileSync(path.join(SHOTS_DIR, "sample_receipt.json"), receiptText, "utf8");

      // Screen 5: Live 1-Byte Tamper Detection
      await cdp.eval(`document.getElementById("btnTestTamper").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("verifyResult").style.display === "block") { clearInterval(t); r(true); } }, 150); })`);
      await sleep(400);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_05_tamper_detected.png"));

      // Also capture valid receipt verification state (wait until green .ok banner actually renders!)
      await cdp.eval(`document.getElementById("btnLoadValid").click()`);
      await cdp.eval(`new Promise(r => { const t = setInterval(() => { if (document.getElementById("verifyResult").classList.contains("ok")) { clearInterval(t); r(true); } }, 150); })`);
      await sleep(300);
      await cdp.screenshot(path.join(SHOTS_DIR, "shot_06_verify_valid.png"));

      console.log("ALL SCREENSHOTS CAPTURED.");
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
      await sleep(1200);
      await cdp.eval(`document.fonts ? document.fonts.ready : Promise.resolve()`);
      await sleep(400);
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
