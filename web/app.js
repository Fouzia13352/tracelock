(() => {
  const state = {
    sessionId: null,
    analysis: null,
    faults: [],
    questions: [],
    selectedFaultId: null,
    lastInject: null,
    lastReceipt: null,
    timerHandle: null,
    secondsLeft: 300,
  };

  const $ = (id) => document.getElementById(id);

  function switchView(name) {
    document.querySelectorAll(".view").forEach((v) => v.classList.remove("active"));
    document.querySelectorAll(".step-pill").forEach((b) => b.classList.remove("active"));
    $(`view-${name}`)?.classList.add("active");
    document.querySelector(`.step-pill[data-view="${name}"]`)?.classList.add("active");
  }

  document.querySelectorAll(".step-pill").forEach((btn) => {
    btn.addEventListener("click", () => switchView(btn.dataset.view));
  });

  function esc(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;");
  }

  function renderDiff(diffText) {
    const html = diffText
      .split("\n")
      .map((line) => {
        if (line.startsWith("+") && !line.startsWith("+++")) return `<span class="diff-add">${esc(line)}</span>`;
        if (line.startsWith("-") && !line.startsWith("---")) return `<span class="diff-del">${esc(line)}</span>`;
        if (line.startsWith("@@") || line.startsWith("---") || line.startsWith("+++")) return `<span class="diff-hdr">${esc(line)}</span>`;
        return esc(line);
      })
      .join("\n");
    $("faultDiffBox").innerHTML = html;
  }

  function renderDepGraph(analysis) {
    const mods = analysis.modules.filter((m) => !m.is_test);
    const critSet = new Set(analysis.critical_modules.slice(0, 3).map((m) => m.name));
    const edges = analysis.import_edges.filter((e) => !e.is_test);

    const w = 520, h = 290;
    // Place in clean layered circle / semantic layout
    const positions = {};
    const layoutMap = {
      api: [100, 62],
      auth: [100, 212],
      ledger: [275, 136],
      fees: [432, 74],
      audit: [432, 206],
    };
    mods.forEach((m, i) => {
      if (layoutMap[m.name]) {
        positions[m.name] = layoutMap[m.name];
      } else {
        const angle = (i / Math.max(1, mods.length)) * Math.PI * 2 - Math.PI / 2;
        positions[m.name] = [w / 2 + Math.cos(angle) * 165, h / 2 + Math.sin(angle) * 95];
      }
    });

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
        const sx = x1 + ux * 46, sy = y1 + uy * 24;
        const ex = x2 - ux * 50, ey = y2 - uy * 26;
        return `<line x1="${sx.toFixed(1)}" y1="${sy.toFixed(1)}" x2="${ex.toFixed(1)}" y2="${ey.toFixed(1)}" stroke="#7A9496" stroke-width="2" marker-end="url(#arrowHead)" />`;
      })
      .join("");

    const nodeSvg = mods
      .map((m) => {
        const [x, y] = positions[m.name];
        const fill = roleColor[m.role_tag] || "#003335";
        const isTop = critSet.has(m.name);
        return `
          <g>
            <rect x="${x - 54}" y="${y - 26}" width="108" height="52" rx="11" fill="${fill}" stroke="${isTop ? "#8CD600" : "#ffffff"}" stroke-width="${isTop ? 3 : 1.5}" />
            <text x="${x}" y="${y - 4}" text-anchor="middle" fill="#FFFFFF" font-family="Consolas,monospace" font-size="12.5" font-weight="700">${esc(m.file)}</text>
            <text x="${x}" y="${y + 13}" text-anchor="middle" fill="#CBE1DF" font-family="Segoe UI,sans-serif" font-size="9.5">${esc(m.role_tag)}</text>
          </g>`;
      })
      .join("");

    $("depGraphBox").innerHTML = `
      <svg viewBox="0 0 ${w} ${h}" width="100%" height="280">
        <defs>
          <marker id="arrowHead" markerWidth="8" markerHeight="8" refX="7" refY="3.5" orient="auto">
            <polygon points="0 0, 8 3.5, 0 7" fill="#6E63FF"/>
          </marker>
        </defs>
        ${edgeSvg}
        ${nodeSvg}
      </svg>`;
  }

  function renderFaultCards() {
    const html = state.faults
      .map(
        (f) => `
      <button class="fault-card ${state.selectedFaultId === f.fault_id ? "selected" : ""}" data-fid="${esc(f.fault_id)}">
        <div class="fid">${esc(f.fault_id)} · ${esc(f.category)}</div>
        <h3>${esc(f.title)}</h3>
        <p>Target: <code>${esc(f.file)}</code> → <code>${esc(f.function)}()</code> (line ${f.line_hint})</p>
      </button>`
      )
      .join("");
    $("faultPicker").innerHTML = html;
    document.querySelectorAll(".fault-card").forEach((card) => {
      card.addEventListener("click", () => injectFault(card.dataset.fid));
    });
  }

  function renderQuestions() {
    $("questionsContainer").innerHTML = state.questions
      .map(
        (q) => `
      <div class="q-item">
        <div class="q-meta"><span>${esc(q.id)} · ${esc(q.target)}</span></div>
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
      </div>`
      )
      .join("");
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
    $("analyzeStatus").textContent = "Parsing AST, building import/call graph, and ranking critical modules...";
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

    $("kpiFiles").textContent = data.analysis.source_file_count;
    $("kpiLoc").textContent = data.analysis.total_lines;
    $("kpiFuncs").textContent = data.analysis.total_functions;
    $("kpiParse").textContent = `${data.parse_ms}ms`;
    $("repoLabelChip").textContent = data.analysis.repo_name;
    $("analyzeStatus").innerHTML = `AST analysis complete in <strong>${data.parse_ms}ms</strong>. Found <strong>${data.analysis.call_edges.length}</strong> internal call edges and <strong>${data.faults.length}</strong> injectable logic faults.`;

    const maxScore = Math.max(...data.analysis.critical_modules.map((m) => m.criticality_score), 1);
    $("criticalTableBody").innerHTML = data.analysis.critical_modules
      .map((m) => {
        const pct = Math.round((m.criticality_score / maxScore) * 100);
        const cls = m.role_tag.includes("auth") ? "chip-violet" : m.role_tag.includes("policy") ? "chip-lime" : "chip-teal";
        return `
          <tr>
            <td class="mod-name">${esc(m.file)}</td>
            <td><span class="chip ${cls}">${esc(m.role_tag)}</span></td>
            <td>${m.fan_in} in / ${m.fan_out} out</td>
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
    $("analysisResults").style.display = "grid";
  }

  async function injectFault(faultId) {
    if (!state.sessionId) await analyzeRepo();
    state.selectedFaultId = faultId;
    renderFaultCards();

    const res = await fetch("/api/inject", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session_id: state.sessionId, fault_id: faultId }),
    });
    const data = await res.json();
    if (!res.ok) return;

    state.lastInject = data;
    $("faultTitle").textContent = data.fault.title;
    $("faultDesc").textContent = data.fault.description;
    renderDiff(data.diff);

    $("baseStatus").textContent = data.baseline.passed ? "PASS" : "FAIL";
    $("baseMeta").textContent = `${data.baseline.tests_run} tests · ${data.baseline.duration_ms}ms`;
    $("badStatus").textContent = data.faulty_run.passed ? "PASS" : "FAIL";
    $("badMeta").textContent = `${data.faulty_run.failed_count} failed · ${data.faulty_run.duration_ms}ms`;
    $("faultTerminalBox").textContent = data.faulty_run.output;

    $("editorFileTitle").textContent = `${data.fault.file} (mutated sandbox copy)`;
    $("hintBar").textContent = `Hint: ${data.fault.hint}`;
    $("hintBar").style.display = "none";
    $("patchEditor").value = data.editor_source;

    $("faultResults").style.display = "grid";
    startTimer();
  }

  async function evaluateDefense() {
    if (!state.sessionId || !state.lastInject) return;
    const answers = {};
    state.questions.forEach((q) => {
      const checked = document.querySelector(`input[name="q_${q.id}"]:checked`);
      if (checked) answers[q.id] = checked.value;
    });

    $("evalStatus").textContent = "Executing your live patch inside an isolated sandbox and signing receipt...";
    const res = await fetch("/api/evaluate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        session_id: state.sessionId,
        candidate_name: $("candidateInput").value.trim() || "Builder",
        patched_source: $("patchEditor").value,
        answers,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      $("evalStatus").textContent = `Error: ${data.error}`;
      return;
    }

    clearInterval(state.timerHandle);
    state.lastReceipt = data.receipt;
    renderReceipt(data);
    $("verifyInput").value = JSON.stringify(data.receipt, null, 2);
    switchView("receipt");
  }

  function renderReceipt(data) {
    const r = data.receipt;
    const p = r.payload;
    $("rId").textContent = p.receipt_id;
    $("rVerdict").textContent = p.verdict;
    $("rVerdict").className = "verdict-pill " + (p.verdict === "VERIFIED" ? "" : p.verdict === "PARTIAL" ? "partial" : "fail");
    $("rScoreNum").textContent = p.comprehension_score;
    const deg = Math.round((p.comprehension_score / 100) * 360);
    $("rScoreRing").style.background = `conic-gradient(#8CD600 0deg ${deg}deg, #E3ECEB ${deg}deg 360deg)`;

    $("rCandidate").textContent = p.candidate;
    $("rRepo").textContent = p.repository;
    $("rTrace").textContent = `${p.counterfactual_trace.correct} / ${p.counterfactual_trace.total} correct`;
    $("rPatch").textContent = p.fault_injection.student_patch_passed_tests
      ? `PASS (${p.fault_injection.sandbox_tests_executed}/${p.fault_injection.sandbox_tests_executed})`
      : "FAIL";
    $("rDuration").textContent = `${p.defense_duration_s}s`;
    $("rIssued").textContent = p.issued_at_utc;
    $("rMatrix").innerHTML = r.fingerprint_svg;
    $("rSha").textContent = r.payload_sha256;
    $("rSig").textContent = r.signature_hmac_sha256;

    $("rModules").innerHTML = p.critical_modules_tested
      .map((m) => `<span class="chip chip-teal">${esc(m)}</span>`)
      .join("");

    $("traceResultsList").innerHTML = data.trace_grade.results
      .map(
        (tr) => `
      <div class="tr-row ${tr.passed ? "ok" : "bad"}">
        <strong>${esc(tr.id)} · ${tr.passed ? "PASS" : "MISS"}</strong> — ${esc(tr.target)}<br/>
        <span>Chosen: <code>${esc(tr.chosen || "none")}</code> · Expected: <code>${esc(tr.correct)}</code></span><br/>
        <span class="muted small">${esc(tr.explanation)}</span>
      </div>`
      )
      .join("");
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
    box.innerHTML = `${out.valid ? "✅ VALID RECEIPT — " : "🚨 "}${esc(out.reason)}<br/><code style="font-size:11px;">Computed SHA-256: ${esc(out.expected_sha256 || "—")}</code>`;
  }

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
  $("btnEvaluate").addEventListener("click", evaluateDefense);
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
  $("btnLoadValid").addEventListener("click", () => {
    if (!state.lastReceipt) return;
    $("verifyInput").value = JSON.stringify(state.lastReceipt, null, 2);
    verifyCurrentInput();
  });
  $("btnMutateOneByte").addEventListener("click", () => {
    try {
      const obj = JSON.parse($("verifyInput").value);
      obj.payload.comprehension_score = (obj.payload.comprehension_score === 100 ? 99 : 100);
      $("verifyInput").value = JSON.stringify(obj, null, 2);
      verifyCurrentInput();
    } catch {}
  });
})();
