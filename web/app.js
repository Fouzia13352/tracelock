(() => {
  const state = {
    sessionId: null,
    analysis: null,
    faults: [],
    questions: [],
    selectedFaultId: null,
    lastInject: null,
    lastReceipt: null,
    patchTestedPassed: null,
    timerHandle: null,
    secondsLeft: 300,
    sandboxInfo: null,
  };

  const $ = (id) => document.getElementById(id);

  function switchView(name) {
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    document.querySelectorAll(".step-pill").forEach((b) => b.classList.remove("active"));
    $(`view-${name}`)?.classList.add("active");
    document.querySelector(`.step-pill[data-view="${name}"]`)?.classList.add("active");
  }

  function markDone(name) {
    document.querySelector(`.step-pill[data-view="${name}"]`)?.classList.add("done");
  }

  function countAnswered() {
    let done = 0;
    state.questions.forEach((q) => {
      if (document.querySelector(`input[name="q_${q.id}"]:checked`)) done++;
    });
    return done;
  }

  function setTimelineStage(stageKey, statusClass, subText) {
    const el = document.querySelector(`.tl-step[data-stage="${stageKey}"]`);
    if (!el) return;
    el.classList.remove("active", "done", "failed", "upcoming");
    el.classList.add(statusClass);
    const node = el.querySelector(".tl-node");
    const order = { analyze: "1", fault: "2", questions: "3", patch: "4", receipt: "5" };
    if (node) node.textContent = statusClass === "done" ? "✓" : order[stageKey];
    const subId = {
      analyze: "tlSubAnalyze",
      fault: "tlSubFault",
      questions: "tlSubQuestions",
      patch: "tlSubPatch",
      receipt: "tlSubReceipt",
    }[stageKey];
    if (subId && subText !== undefined) $(subId).textContent = subText;
  }

  function updateTimeline() {
    const answered = countAnswered();
    const totalQ = state.questions.length;
    const dot = $("timelineLiveDot");

    if (!state.analysis) {
      setTimelineStage("analyze", "active", "Awaiting analysis");
      setTimelineStage("fault", "upcoming", "Pending step 1");
      setTimelineStage("questions", "upcoming", "Pending step 2");
      setTimelineStage("patch", "upcoming", "Not tested yet");
      setTimelineStage("receipt", "upcoming", "No receipt yet");
      $("timelineStatusText").textContent = "Next: Analyze a Python or JavaScript repository";
      dot.classList.remove("complete");
      return;
    }

    setTimelineStage("analyze", "done", `${state.analysis.repo_name} (${state.analysis.language})`);

    if (!state.lastInject) {
      setTimelineStage("fault", "active", "Ready to inject");
      setTimelineStage("questions", "upcoming", `0 / ${totalQ} ready`);
      setTimelineStage("patch", "upcoming", "Pending step 2");
      setTimelineStage("receipt", "upcoming", "No receipt yet");
      $("timelineStatusText").textContent = "Next: Inject a subtle logic bug in Step 02";
      dot.classList.remove("complete");
      return;
    }

    setTimelineStage("fault", state.lastInject.fault_detected ? "done" : "failed", state.lastInject.fault_detected ? "PASS → FAIL confirmed" : "Unconfirmed");

    if (state.lastReceipt) {
      setTimelineStage("questions", answered === totalQ ? "done" : "active", `${answered} / ${totalQ} answered`);
      setTimelineStage("patch", state.lastReceipt.payload.test_summary.student_patch_passed_tests ? "done" : "failed", state.lastReceipt.payload.test_summary.student_patch_passed_tests ? "All tests passed" : "Tests failed");
      setTimelineStage("receipt", "done", state.lastReceipt.payload.receipt_id);
      $("timelineStatusText").textContent = `Completed — ${state.lastReceipt.payload.verdict} (${state.lastReceipt.payload.comprehension_score}/100)`;
      dot.classList.add("complete");
      return;
    }

    setTimelineStage("questions", answered === totalQ && totalQ > 0 ? "done" : "active", `${answered} / ${totalQ} answered`);
    if (state.patchTestedPassed === true) {
      setTimelineStage("patch", "done", "Quick test passed");
    } else if (state.patchTestedPassed === false) {
      setTimelineStage("patch", "failed", "Quick test failing");
    } else {
      setTimelineStage("patch", answered > 0 ? "active" : "upcoming", "Not tested yet");
    }
    setTimelineStage("receipt", answered === totalQ && state.patchTestedPassed === true ? "active" : "upcoming", "No receipt yet");
    $("timelineStatusText").textContent = answered < totalQ
      ? `In progress: ${totalQ - answered} question(s) left + live patch`
      : state.patchTestedPassed === true
        ? "Next: Click Finish & Sign Ed25519 Receipt"
        : "Next: Fix the bug in Step 03 and test your patch";
    dot.classList.remove("complete");
  }

  document.querySelectorAll(".step-pill").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });
  document.querySelectorAll("[data-jump]").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.jump));
  });
  document.querySelectorAll(".tl-step").forEach((li) => {
    li.addEventListener("click", () => switchView(li.dataset.nav));
  });

  document.querySelectorAll(".sample-pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      document.querySelectorAll(".sample-pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
      $("repoInput").value = pill.dataset.repo;
      analyzeRepo();
    });
  });

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function updateEditorLineCount() {
    const text = $("patchEditor").value;
    const count = text ? text.split("\n").length : 0;
    $("editorLineCount").textContent = `${count} lines`;
  }
  $("patchEditor").addEventListener("input", updateEditorLineCount);

  async function initHealth() {
    try {
      const res = await fetch("/api/health");
      const data = await res.json();
      state.sandboxInfo = data.sandbox;
      if (data.sandbox) {
        const modeLabel = data.sandbox.mode === "docker-container" ? "Docker Isolated" : "Guarded Sandbox";
        $("sandboxModeBadge").textContent = `${modeLabel} · Run Self-Test`;
      }
      if (data.public_key) {
        $("pkId").textContent = data.public_key.key_id;
        $("pkHex").textContent = data.public_key.public_key_hex;
      }
    } catch {
      $("pkId").textContent = "Unavailable (server offline)";
      $("pkHex").textContent = "Start server.py to load active Ed25519 key.";
    }

    const params = new URLSearchParams(window.location.search);
    const verifyId = params.get("verify");
    if (verifyId) {
      $("lookupReceiptId").value = verifyId;
      switchView("verify");
      lookupReceipt(verifyId);
    }
    updateTimeline();
  }

  async function runSecurityTest() {
    $("securityDrawer").style.display = "block";
    $("secTitle").textContent = "Executing live sandbox isolation probes...";
    $("secGrid").innerHTML = "";
    const res = await fetch("/api/security-check", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const data = await res.json();
    $("secTitle").textContent = data.all_passed
      ? `All ${data.checks.length}/${data.checks.length} Live Security Probes Passed`
      : "One or more security probes failed";
    $("secGrid").innerHTML = data.checks
      .map(
        (c) => `
      <div class="sec-item ${c.passed ? "" : "fail"}">
        <strong>${c.passed ? "✓" : "✗"} ${esc(c.name)}</strong>
        <span>${esc(c.detail)}</span>
      </div>`
      )
      .join("");
    const cap = data.capabilities || {};
    $("secFoot").innerHTML = `Active mode: <code>${esc(cap.mode)}</code> &middot; Network: <code>${esc(cap.network_enforcement)}</code> &middot; Limits: <code>${esc(cap.cpu_memory_limits)}</code> &middot; Production Docker image: <code>Dockerfile.sandbox</code>`;
  }

  function renderDiff(diffText) {
    $("faultDiffBox").innerHTML = diffText
      .split("\n")
      .map((line) => {
        if (line.startsWith("+") && !line.startsWith("+++")) return `<span class="diff-add">${esc(line)}</span>`;
        if (line.startsWith("-") && !line.startsWith("---")) return `<span class="diff-del">${esc(line)}</span>`;
        if (line.startsWith("@@") || line.startsWith("---") || line.startsWith("+++")) return `<span class="diff-hdr">${esc(line)}</span>`;
        return esc(line);
      })
      .join("\n");
  }

  function renderDepGraph(analysis) {
    const mods = analysis.modules.filter((m) => !m.is_test);
    const critSet = new Set(analysis.critical_modules.slice(0, 3).map((m) => m.name));
    const edges = analysis.import_edges.filter((e) => !e.is_test);

    const isSampleLayout =
      mods.length <= 5 &&
      mods.every((m) =>
        (analysis.language === "javascript"
          ? ["checkout", "auth", "inventory", "pricing"]
          : ["api", "auth", "ledger", "fees", "audit"]
        ).includes(m.name)
      );

    let w = 540, h = 265;
    let nodeW = 112, nodeH = 48;
    const positions = {};

    if (isSampleLayout) {
      const layoutMap = analysis.language === "javascript"
        ? {
            checkout: [108, 132],
            auth: [365, 58],
            inventory: [365, 132],
            pricing: [365, 206],
          }
        : {
            api: [102, 62],
            auth: [102, 198],
            ledger: [276, 130],
            fees: [444, 68],
            audit: [444, 196],
          };
      mods.forEach((m) => { positions[m.name] = layoutMap[m.name]; });
    } else {
      // Clean spacious grid layout for larger multi-module repos (zero overlapping boxes!)
      const critOrder = new Map(analysis.critical_modules.map((c, idx) => [c.name, idx]));
      const sortedMods = [...mods].sort((a, b) => {
        const ai = critOrder.has(a.name) ? critOrder.get(a.name) : 999;
        const bi = critOrder.has(b.name) ? critOrder.get(b.name) : 999;
        if (ai !== bi) return ai - bi;
        return (b.fan_in + b.fan_out) - (a.fan_in + a.fan_out);
      });
      const cols = sortedMods.length <= 8 ? 3 : 4;
      nodeW = 122;
      nodeH = 44;
      const gapX = 18;
      const gapY = 26;
      const padX = 14;
      const padY = 18;
      const rows = Math.ceil(sortedMods.length / cols);
      w = padX * 2 + cols * nodeW + (cols - 1) * gapX;
      h = padY * 2 + rows * nodeH + (rows - 1) * gapY;

      sortedMods.forEach((m, idx) => {
        const col = idx % cols;
        const row = Math.floor(idx / cols);
        // Subtle horizontal stagger on alternate rows so cross-column arrows remain legible
        positions[m.name] = [
          padX + col * (nodeW + gapX) + nodeW / 2,
          padY + row * (nodeH + gapY) + nodeH / 2,
        ];
      });
    }

    const roleColor = {
      "auth-boundary": "#6E63FF",
      "state-flow": "#003335",
      "api-route": "#005E61",
      "policy-logic": "#4C7A00",
      "integrity-log": "#3F3A9E",
    };

    const edgeSvg = edges
      .filter((e) => positions[e.source] && positions[e.target])
      .map((e) => {
        const [x1, y1] = positions[e.source];
        const [x2, y2] = positions[e.target];
        const dx = x2 - x1, dy = y2 - y1;
        const dist = Math.hypot(dx, dy) || 1;
        const ux = dx / dist, uy = dy / dist;
        const ox = nodeW * 0.44;
        const oy = nodeH * 0.48;
        const sx = x1 + ux * ox, sy = y1 + uy * oy;
        const ex = x2 - ux * (ox + 4), ey = y2 - uy * (oy + 3);
        return `<line x1="${sx.toFixed(1)}" y1="${sy.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${ey.toFixed(1)}" stroke="${isSampleLayout ? "#7A9496" : "rgba(110,99,255,0.45)"}" stroke-width="${isSampleLayout ? 2 : 1.4}" marker-end="url(#arrowHead)" />`;
      })
      .join("");

    const shortLabel = (filePath) => {
      const base = filePath.split("/").pop();
      return base.length > 16 ? base.slice(0, 15) + "…" : base;
    };

    const nodeSvg = mods
      .map((m) => {
        const [x, y] = positions[m.name];
        const fill = roleColor[m.role_tag] || "#003335";
        const isTop = critSet.has(m.name);
        const label = isSampleLayout ? m.file : shortLabel(m.file);
        return `
          <g>
            <title>${esc(m.file)} (${esc(m.role_tag)}) · IN:${m.fan_in} OUT:${m.fan_out}</title>
            <rect x="${(x - nodeW / 2).toFixed(1)}" y="${(y - nodeH / 2).toFixed(1)}" width="${nodeW}" height="${nodeH}" rx="10" fill="${fill}" stroke="${isTop ? "#8CD600" : "#ffffff"}" stroke-width="${isTop ? 2.6 : 1.2}" />
            <text x="${x.toFixed(1)}" y="${(y - 2).toFixed(1)}" text-anchor="middle" fill="#FFFFFF" font-family="Consolas,monospace" font-size="${isSampleLayout ? 11.2 : 10.6}" font-weight="700">${esc(label)}</text>
            <text x="${x.toFixed(1)}" y="${(y + 12).toFixed(1)}" text-anchor="middle" fill="#CBE1DF" font-family="Segoe UI,sans-serif" font-size="8.6">${esc(m.role_tag)}</text>
          </g>`;
      })
      .join("");

    const svgH = isSampleLayout ? 255 : Math.min(340, Math.max(255, h));
    $("depGraphBox").innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="${svgH}">
        <defs>
          <marker id="arrowHead" markerWidth="7" markerHeight="7" refX="6" refY="3.5" orient="auto">
            <polygon points="0 0, 7 3.5, 0 7" fill="#6E63FF"/>
          </marker>
        </defs>
        ${edgeSvg}
        ${nodeSvg}
      </svg>`;

    const paths = analysis.execution_paths || [];
    $("execPathsBox").innerHTML = paths.length
      ? `<div class="k" style="margin-top:6px;">Traced Execution Paths (from entry points)</div>` +
        paths.map((p) => `<div class="path-pill">${p.map(esc).join(" &rarr; ")}</div>`).join("")
      : "";
  }

  function renderFaultCards() {
    $("faultPicker").innerHTML = state.faults
      .map(
        (f) => `
      <button class="fault-card ${state.selectedFaultId === f.fault_id ? "selected" : ""}" data-fid="${esc(f.fault_id)}">
        <div class="fid">${esc(f.fault_id)} &middot; ${esc(f.category)}</div>
        <h3>${esc(f.title)}</h3>
        <p>Target: <code>${esc(f.file)}</code> &rarr; <code>${esc(f.function)}()</code> (line ${f.line_hint})</p>
      </button>`
      )
      .join("");
    document.querySelectorAll(".fault-card").forEach((card) => {
      card.addEventListener("click", () => injectFault(card.dataset.fid));
    });
  }

  function updateQProgress() {
    $("qProgressChip").textContent = `${countAnswered()} / ${state.questions.length} answered`;
    updateTimeline();
  }

  function renderQuestions() {
    $("questionsContainer").innerHTML = state.questions
      .map((q) => {
        const cls = q.type === "adaptive-followup" ? "followup" : q.type === "patch-consequence" ? "consequence" : "";
        return `
      <div class="q-item ${cls}">
        <div class="q-meta">
          <span>${esc(q.id)} &middot; ${esc(q.target)}</span>
          <span class="q-type ${esc(q.type || "")}">${esc(q.type || "trace")}</span>
        </div>
        <div class="q-prompt">${esc(q.prompt)}</div>
        ${q.options
          .map(
            (opt) => `
          <label class="q-opt">
            <input type="radio" name="q_${esc(q.id)}" value="${esc(opt.key)}" />
            <span><strong>${esc(opt.key)}.</strong> ${esc(opt.text)}</span>
          </label>`
          )
          .join("")}
        <div class="q-path">Call path: ${esc(q.call_path)}</div>
      </div>`;
      })
      .join("");
    document.querySelectorAll('#questionsContainer input[type="radio"]').forEach((r) => {
      r.addEventListener("change", updateQProgress);
    });
    updateQProgress();
  }

  function startTimer() {
    clearInterval(state.timerHandle);
    state.secondsLeft = 300;
    const draw = () => {
      const m = String(Math.floor(state.secondsLeft / 60)).padStart(2, "0");
      const s = String(state.secondsLeft % 60).padStart(2, "0");
      $("timerBox").textContent = `⏱ ${m}:${s}`;
    };
    draw();
    state.timerHandle = setInterval(() => {
      if (state.secondsLeft > 0) state.secondsLeft--;
      draw();
    }, 1000);
  }

  async function analyzeRepo() {
    const repoUrl = $("repoInput").value.trim() || "paypulse_ledger";
    $("analyzeStatus").textContent = "Parsing AST, tracing entry-point execution paths, and ranking business-logic modules...";
    const res = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ repo_url: repoUrl }),
    });
    const data = await res.json();
    if (!res.ok) {
      $("analyzeStatus").textContent = `Error: ${data.error}`;
      return;
    }

    state.sessionId = data.session_id;
    state.analysis = data.analysis;
    state.faults = data.faults;
    state.questions = data.questions;
    state.selectedFaultId = data.faults[0]?.fault_id || null;
    state.lastInject = null;
    state.lastReceipt = null;
    state.patchTestedPassed = null;

    ["statCardFiles", "statCardLoc", "statCardPaths", "statCardParse"].forEach((id) => $(id).classList.remove("pending"));
    $("kpiFiles").textContent = data.analysis.source_file_count;
    $("kpiLoc").textContent = data.analysis.total_lines;
    $("kpiPaths").textContent = (data.analysis.execution_paths || []).length;
    $("kpiParse").textContent = `${data.parse_ms}ms`;
    $("langChip").textContent = data.analysis.language;
    $("repoLabelChip").textContent = data.analysis.repo_name;
    $("heroMeta").textContent = `Commit: ${data.git_commit_sha} · Mode: ${data.sandbox?.mode || "guarded"} · ${data.questions.length} reasoning questions ready`;
    $("rationaleLabel").textContent = data.rationale_prompt || "Briefly explain why your patch restores the invariant.";
    $("analyzeStatus").innerHTML = `Parsed <strong>${esc(data.analysis.language)}</strong> repo in <strong>${data.parse_ms}ms</strong>. Found <strong>${data.analysis.call_edges.length}</strong> call edges, <strong>${(data.analysis.execution_paths || []).length}</strong> execution paths, and <strong>${data.faults.length}</strong> injectable faults.`;

    const maxScore = Math.max(...data.analysis.critical_modules.map((m) => m.criticality_score), 1);
    $("criticalTableBody").innerHTML = data.analysis.critical_modules
      .map((m) => {
        const pct = Math.round((m.criticality_score / maxScore) * 100);
        const cls = m.role_tag.includes("auth") ? "chip-violet" : m.role_tag.includes("policy") ? "chip-lime" : "chip-teal";
        return `
          <tr>
            <td>
              <div class="mod-name">${esc(m.file)}</div>
              <div class="mod-impact">${esc(m.business_impact || "")}</div>
            </td>
            <td><span class="chip ${cls}">${esc(m.role_tag)}</span></td>
            <td>${m.fan_in} / ${m.fan_out}</td>
            <td>
              <div class="score-bar-wrap">
                <div class="score-bar"><i style="width:${pct}%"></i></div>
                <span>${m.criticality_score}</span>
              </div>
            </td>
          </tr>`;
      })
      .join("");

    renderDepGraph(data.analysis);
    renderFaultCards();
    renderQuestions();
    $("analyzeEmptyState").style.display = "none";
    $("analysisResults").style.display = "grid";
    $("faultEmptyState").style.display = "none";
    $("faultResults").style.display = "none";
    $("traceEmptyState").style.display = "flex";
    $("traceWorkspace").style.display = "none";
    $("receiptEmptyState").style.display = "flex";
    $("receiptShell").style.display = "none";
    $("receiptActions").style.display = "none";
    markDone("analyze");
    updateTimeline();
  }

  async function injectFault(faultId) {
    if (!state.sessionId) await analyzeRepo();
    state.selectedFaultId = faultId;
    renderFaultCards();

    $("faultResults").style.display = "grid";
    $("faultTitle").textContent = "Injecting bug and running baseline + mutated tests...";
    const res = await fetch("/api/inject", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: state.sessionId, fault_id: faultId }),
    });
    const data = await res.json();
    if (!res.ok) {
      $("faultTitle").textContent = `Error: ${data.error}`;
      return;
    }

    state.lastInject = data;
    state.patchTestedPassed = null;
    $("faultTitle").textContent = data.fault.title;
    $("faultDesc").textContent = data.fault.description;
    renderDiff(data.diff);

    $("baseStatus").textContent = data.baseline.passed ? "PASS" : "FAIL";
    $("baseMeta").textContent = `${data.baseline.tests_run} tests · ${data.baseline.duration_ms}ms`;
    $("badStatus").textContent = data.faulty_run.passed ? "PASS" : "FAIL";
    $("badMeta").textContent = `${data.faulty_run.failed_count} failed · ${data.faulty_run.duration_ms}ms`;
    $("isolationNote").textContent = `Sandbox: ${data.faulty_run.isolation}`;
    $("faultTerminalBox").textContent = data.faulty_run.output;

    $("editorFileTitle").textContent = `${data.fault.file} (disposable sandbox copy)`;
    $("hintBar").textContent = `Hint: ${data.fault.hint}`;
    $("hintBar").style.display = "none";
    $("patchEditor").value = data.editor_source;
    updateEditorLineCount();

    $("lfStatus").textContent = "Awaiting patch run";
    $("lfStatus").className = "lf-status pending";
    $("lfOutput").textContent = `Ready. Edit ${data.fault.file} above and click "Quick Test Patch" to run real tests.`;

    $("traceEmptyState").style.display = "none";
    $("traceWorkspace").style.display = "grid";
    markDone("fault");
    startTimer();
    updateTimeline();
  }

  async function quickTestPatch() {
    if (!state.sessionId || !state.lastInject) return;
    $("lfStatus").textContent = "Running tests...";
    $("lfStatus").className = "lf-status pending";
    const res = await fetch("/api/test-patch", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        patched_source: $("patchEditor").value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      $("lfStatus").textContent = "Error";
      $("lfStatus").className = "lf-status fail";
      $("lfOutput").textContent = data.error;
      return;
    }
    const pr = data.patch_run;
    state.patchTestedPassed = pr.passed;
    $("lfStatus").textContent = pr.passed
      ? `PASS (${pr.tests_run}/${pr.tests_run}) · ${pr.duration_ms}ms`
      : `FAIL (${pr.failed_count} failed) · ${pr.duration_ms}ms`;
    $("lfStatus").className = "lf-status " + (pr.passed ? "pass" : "fail");
    $("lfOutput").textContent = pr.output;
    updateTimeline();
  }

  async function evaluateDefense() {
    if (!state.sessionId || !state.lastInject) return;
    const answers = {};
    state.questions.forEach((q) => {
      const checked = document.querySelector(`input[name="q_${q.id}"]:checked`);
      if (checked) answers[q.id] = checked.value;
    });

    $("evalStatus").textContent = "Executing patch in disposable sandbox and signing Ed25519 receipt...";
    const res = await fetch("/api/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        candidate_name: $("candidateInput").value.trim() || "Builder",
        patched_source: $("patchEditor").value,
        answers,
        rationale_text: $("rationaleInput").value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      $("evalStatus").textContent = `Error: ${data.error}`;
      return;
    }

    clearInterval(state.timerHandle);
    state.patchTestedPassed = data.patch_run.passed;
    state.lastReceipt = data.receipt;
    renderReceipt(data);
    $("verifyInput").value = JSON.stringify(data.receipt, null, 2);
    $("evalStatus").textContent = "";
    markDone("trace");
    markDone("receipt");
    updateTimeline();
    switchView("receipt");
  }

  function renderReceipt(data) {
    const r = data.receipt;
    const p = r.payload;
    $("receiptEmptyState").style.display = "none";
    $("receiptShell").style.display = "grid";
    $("receiptActions").style.display = "flex";

    $("rId").textContent = p.receipt_id;
    $("rVerdict").textContent = p.verdict;
    $("rVerdict").className = "verdict-pill " + (p.verdict === "VERIFIED" ? "" : p.verdict === "PARTIAL" ? "partial" : "fail");
    $("rScoreNum").textContent = p.comprehension_score;
    const deg = Math.round((p.comprehension_score / 100) * 360);
    $("rScoreRing").style.background = `conic-gradient(#8CD600 0deg ${deg}deg, #E3ECEB ${deg}deg 360deg)`;

    const conf = p.evidence_confidence || { level: "HIGH", signals_met: "3/4", reasons: [] };
    $("rConfidence").textContent = `${conf.level} CONFIDENCE (${conf.signals_met})`;
    $("rConfidence").className = "conf-pill " + (conf.level === "HIGH" ? "" : "medium");

    $("rCandidate").textContent = p.candidate;
    $("rRepo").textContent = `${p.repository} (${p.language})`;
    $("rCommit").textContent = p.git_commit_sha;
    $("rSandbox").textContent = p.assessment_config.sandbox_mode;
    $("rTrace").textContent = `${p.counterfactual_trace.correct} / ${p.counterfactual_trace.total}`;
    $("rPatch").textContent = p.test_summary.student_patch_passed_tests
      ? `PASS (${p.test_summary.sandbox_tests_executed}/${p.test_summary.sandbox_tests_executed})`
      : "FAIL";
    $("rIssued").textContent = p.issued_at_utc;
    $("rMatrix").innerHTML = r.fingerprint_svg;
    $("rSha").textContent = r.payload_sha256;
    $("rEdSig").textContent = r.signature_ed25519;
    $("rKeyId").textContent = r.public_key_id;
    $("rDisclaimer").textContent = `Scope: ${p.scope_disclaimer}`;

    $("rRubricList").innerHTML = (p.rubric_breakdown || [])
      .map((item) => {
        const pct = Math.round((item.earned / Math.max(1, item.weight)) * 100);
        return `
        <div class="rubric-row">
          <div class="rubric-hdr"><span>${esc(item.criterion)}</span><span>${item.earned} / ${item.weight}</span></div>
          <div class="rubric-track"><div class="rubric-fill" style="width:${pct}%"></div></div>
          <div class="rubric-det">${esc(item.detail)}</div>
        </div>`;
      })
      .join("");

    $("rConfReasons").innerHTML = `<strong>Evidence Confidence Factors:</strong> ${conf.reasons.map(esc).join(" · ")}`;
    $("rModules").innerHTML = p.critical_modules_tested.map((m) => `<span class="chip chip-teal">${esc(m)}</span>`).join("");

    $("traceResultsList").innerHTML = data.trace_grade.results
      .map(
        (tr) => `
      <div class="tr-row ${tr.passed ? "ok" : "bad"}">
        <strong>${esc(tr.id)} · ${tr.passed ? "PASS" : "MISS"}</strong> <span class="q-type ${esc(tr.type)}">${esc(tr.type)}</span><br/>
        <span>Chosen: <code>${esc(tr.chosen || "none")}</code> · Expected: <code>${esc(tr.correct)}</code></span><br/>
        <span class="muted small">${esc(tr.explanation)}</span>
      </div>`
      )
      .join("");
    $("rationaleGradeBox").innerHTML = `<strong>Explanation check:</strong> ${esc(data.trace_grade.rationale_note)}`;
    $("patchTerminalBox").textContent = data.patch_run.output;
  }

  async function verifyCurrentInput() {
    let parsed;
    try {
      parsed = JSON.parse($("verifyInput").value);
    } catch {
      const box = $("verifyResult");
      box.style.display = "block";
      box.className = "verify-banner bad";
      box.textContent = "Invalid JSON syntax — cannot verify receipt.";
      return;
    }
    const res = await fetch("/api/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ receipt: parsed }),
    });
    const out = await res.json();
    const box = $("verifyResult");
    box.style.display = "block";
    box.className = "verify-banner " + (out.valid ? "ok" : "bad");
    box.innerHTML = `${out.valid ? "✅ VALID (" + esc(out.algorithm) + ") — " : "🚨 "}${esc(out.reason)}<br/><code style="font-size:10.5px;">Computed SHA-256: ${esc(out.expected_sha256 || "—")}</code>`;
  }

  async function lookupReceipt(rid) {
    const id = (rid || $("lookupReceiptId").value).trim();
    if (!id) return;
    const res = await fetch(`/api/receipts/${encodeURIComponent(id)}`);
    const data = await res.json();
    if (!res.ok) {
      const box = $("verifyResult");
      box.style.display = "block";
      box.className = "verify-banner bad";
      box.textContent = data.error;
      return;
    }
    state.lastReceipt = data.receipt;
    $("verifyInput").value = JSON.stringify(data.receipt, null, 2);
    verifyCurrentInput();
  }

  $("btnRunSecurity").addEventListener("click", runSecurityTest);
  $("btnCloseSecurity").addEventListener("click", () => { $("securityDrawer").style.display = "none"; });
  $("btnAnalyze").addEventListener("click", analyzeRepo);
  $("btnGotoFault").addEventListener("click", async () => {
    switchView("fault");
    if (state.selectedFaultId && !state.lastInject) await injectFault(state.selectedFaultId);
  });
  $("btnGotoTrace").addEventListener("click", () => switchView("trace"));
  $("btnHintToggle").addEventListener("click", () => {
    const el = $("hintBar");
    el.style.display = el.style.display === "none" ? "block" : "none";
  });
  $("btnTestPatch").addEventListener("click", quickTestPatch);
  $("btnEvaluate").addEventListener("click", evaluateDefense);
  $("btnCopyVerifyLink").addEventListener("click", async () => {
    if (!state.lastReceipt) return;
    const url = `${window.location.origin}/?verify=${encodeURIComponent(state.lastReceipt.payload.receipt_id)}#verify`;
    try { await navigator.clipboard.writeText(url); } catch {}
    $("btnCopyVerifyLink").textContent = "Copied Link ✓";
    setTimeout(() => { $("btnCopyVerifyLink").textContent = "Copy Verify Link"; }, 1800);
  });
  $("btnDownloadJson").addEventListener("click", () => {
    if (!state.lastReceipt) return;
    const blob = new Blob([JSON.stringify(state.lastReceipt, null, 2)], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${state.lastReceipt.payload.receipt_id}.json`;
    a.click();
  });
  $("btnTestTamper").addEventListener("click", () => {
    if (!state.lastReceipt) return;
    const tampered = structuredClone(state.lastReceipt);
    tampered.payload.comprehension_score = Math.max(0, tampered.payload.comprehension_score - 1);
    $("verifyInput").value = JSON.stringify(tampered, null, 2);
    switchView("verify");
    verifyCurrentInput();
  });
  $("btnVerifyNow").addEventListener("click", verifyCurrentInput);
  $("btnLookupReceipt").addEventListener("click", () => lookupReceipt());
  $("btnLoadValid").addEventListener("click", () => {
    if (!state.lastReceipt) return;
    $("verifyInput").value = JSON.stringify(state.lastReceipt, null, 2);
    verifyCurrentInput();
  });
  $("btnMutateOneByte").addEventListener("click", () => {
    try {
      const obj = JSON.parse($("verifyInput").value);
      obj.payload.comprehension_score = obj.payload.comprehension_score === 100 ? 99 : 100;
      $("verifyInput").value = JSON.stringify(obj, null, 2);
      verifyCurrentInput();
    } catch {}
  });

  initHealth();
})();
