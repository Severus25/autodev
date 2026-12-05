(function () {
  "use strict";

  const AD = window.AD;
  const $ = function (s, r) { return (r || document).querySelector(s); };
  const $$ = function (s, r) { return Array.from((r || document).querySelectorAll(s)); };
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const EXAMPLES = [
    { label: "Slugify", task: "Implement slugify(text) that lowercases and joins words with hyphens. Module: solution.py" },
    { label: "Palindrome", task: "Implement function is_palindrome(s: str) -> bool that considers only alphanumeric characters and ignores case. An empty string is a palindrome. Module: solution.py" },
    { label: "Flatten a list", task: "Implement function flatten(items) that takes an arbitrarily nested list of integers and returns a flat list preserving order. Module: solution.py" },
    { label: "Common prefix", task: "Implement function longest_common_prefix(strs: list[str]) -> str; return an empty string for an empty list. Module: solution.py" },
    { label: "Merge intervals", task: "Implement function merge_intervals(intervals: list[list[int]]) -> list[list[int]] that merges overlapping and touching intervals and returns them sorted by start. Module: solution.py" },
  ];

  const AGENTS = [
    { key: "architect", label: "Architect", blurb: "Writes the spec." },
    { key: "tester", label: "Tester", blurb: "Writes pytest tests from the spec, before any code." },
    { key: "coder", label: "Coder", blurb: "Implements the module." },
    { key: "runner", label: "Runner", blurb: "Runs the tests in an isolated process." },
    { key: "revise_tests", label: "Test review", blurb: "Only if tests keep failing: checks whether the test or the code is wrong." },
    { key: "security", label: "Security", blurb: "Scans the code with Bandit." },
    { key: "reviewer", label: "Reviewer", blurb: "Writes a short code review." },
    { key: "devops", label: "DevOps", blurb: "Generates a Dockerfile and a CI workflow." },
  ];
  const LABEL = {};
  AGENTS.forEach(function (a) { LABEL[a.key] = a.label; });

  const TABS = [
    ["code", "Code"], ["tests", "Tests"], ["output", "Test output"], ["spec", "Spec"],
    ["review", "Review"], ["security", "Security"], ["devops", "DevOps"],
  ];
  const EMPTY = {
    code: "The Coder's solution appears here.",
    tests: "The Tester's pytest file appears here. It is written before any code exists.",
    output: "The output of the latest test run appears here.",
    spec: "The Architect's spec appears here.",
    review: "The Reviewer's notes appear here.",
    security: "The Bandit scan and its triage appear here.",
    devops: "The generated Dockerfile and CI workflow appear here.",
  };
  const FOLLOW = {
    architect: "spec", tester: "tests", revise_tests: "tests", coder: "code",
    runner: "output", security: "security", reviewer: "review", devops: "devops",
  };
  const MODES = [
    ["single", "Single-shot", "One model call. No spec, no tests."],
    ["norepair", "Pipeline, one attempt", "Spec, tests, code and a security scan. No repair."],
    ["full", "Pipeline with repair", "Retries from test output and reviews the tests once."],
  ];

  const S = {
    phase: "idle", running: false, runId: null, es: null, timer: null, start: 0, last: 0,
    items: [], data: {}, next: null, tokens: 0, iteration: 0, task: "", restored: false,
    follow: true, tab: "code", error: "",
  };

  function remember(id) {
    try { localStorage.setItem("autodev.run", id); } catch (e) { /* storage unavailable */ }
  }
  function recall() {
    try { return localStorage.getItem("autodev.run"); } catch (e) { return null; }
  }

  async function getJson(url) {
    const res = await fetch(url);
    if (!res.ok) throw new Error(url + " returned " + res.status);
    return res.json();
  }

  function setRunning(on) {
    S.running = on;
    const btn = $("#run-btn");
    btn.disabled = on;
    btn.textContent = on ? "Running\u2026" : "Run pipeline";
  }

  function rowHtml(it) {
    const isRunner = it.agent === "runner";
    const mark = isRunner
      ? '<span class="py ' + (it.ok ? "ok" : "bad") + '" aria-hidden="true">' + (it.ok ? "." : "F") + "</span>"
      : '<span class="dot" aria-hidden="true"></span>';
    const text = isRunner ? (it.ok ? "Tests passed" : "Tests failed") : it.message;
    return '<li class="row"><span class="mark">' + mark + '</span><span class="who">' +
      AD.esc(LABEL[it.agent] || it.agent) + '</span><span class="when">' + AD.fmtSeconds(it.secs) +
      '</span><span class="what">' + AD.esc(text) + "</span></li>";
  }

  function liveRowHtml(key) {
    return '<li class="row live" aria-current="step"><span class="mark"><span class="dot live" aria-hidden="true"></span></span>' +
      '<span class="who">' + AD.esc(LABEL[key] || key) + '</span><span class="when"></span><span class="what">Working on it</span></li>';
  }

  function waitRowHtml(a) {
    return '<li class="row wait"><span class="mark"><span class="dot" aria-hidden="true"></span></span><span class="who">' +
      AD.esc(a.label) + '</span><span class="when"></span><span class="what">' + AD.esc(a.blurb) + "</span></li>";
  }

  function renderTimeline() {
    const ol = $("#log");
    if (S.phase === "idle") {
      ol.innerHTML = AGENTS.map(waitRowHtml).join("");
      return;
    }
    const rows = S.items.map(rowHtml);
    if (S.running && S.next) rows.push(liveRowHtml(S.next));
    ol.innerHTML = rows.join("");
  }

  function renderStats() {
    const el = $("#stats");
    if (S.phase === "idle" || S.phase === "error") { el.textContent = ""; return; }
    const secs = S.running
      ? (Date.now() - S.start) / 1000
      : S.items.reduce(function (a, i) { return a + (i.secs || 0); }, 0);
    const n = S.iteration;
    el.innerHTML = "<span>" + AD.fmtSeconds(secs) + " elapsed</span><span>" + S.tokens.toLocaleString() +
      " tokens</span><span>" + n + (n === 1 ? " attempt" : " attempts") + "</span>";
  }

  function noteHtml() {
    const zip = S.runId ? '<a href="/runs/' + encodeURIComponent(S.runId) + '/zip">Download the project (zip)</a>' : "";
    if (S.phase === "idle") return "Agents run in order. Code, tests and the review appear on the right as they are written.";
    if (S.phase === "running") return S.items.length ? "" : "The first model call loads the model into memory and can take up to a minute.";
    if (S.phase === "pass") return "The code, tests and review are in the tabs. " + zip;
    if (S.phase === "fail") {
      return "This happens with a 3B model. The Test output tab shows the last failure. " + zip +
        ' <a href="#evidence">See how often runs fail</a>.';
    }
    const raw = AD.esc(S.error);
    const lower = S.error.toLowerCase();
    const fix = /ollama|connection|refused|connect/.test(lower)
      ? "Start the Ollama app, check that <code>ollama list</code> shows the model, then run again."
      : "Check the terminal that runs the server for details, then run again.";
    return raw + " " + fix;
  }

  function renderHead() {
    const tone = { idle: "", running: "live", pass: "pass", fail: "fail", error: "fail" }[S.phase];
    const n = S.iteration;
    const titles = {
      idle: "What happens when you run it",
      running: "Working on it",
      pass: "Passed on attempt " + n,
      fail: "Still failing after " + n + (n === 1 ? " attempt" : " attempts"),
      error: "The run stopped",
    };
    $("#stage-head").dataset.tone = tone;
    $("#stage-title").textContent = titles[S.phase];
    $("#task-line").textContent = S.task ? (S.restored ? "Last run: " : "") + S.task : "";
    const runs = S.items.filter(function (i) { return i.agent === "runner"; });
    $("#attempts").innerHTML = runs.length
      ? "Test runs " + runs.map(function (r) {
          return '<span class="py ' + (r.ok ? "ok" : "bad") + '">' + (r.ok ? "." : "F") + "</span>";
        }).join("")
      : "";
    $("#note").innerHTML = noteHtml();
    renderStats();
  }

  function buildTabs() {
    $("#tabs").innerHTML = TABS.map(function (t) {
      return '<button type="button" role="tab" id="tab-' + t[0] + '" data-tab="' + t[0] + '" aria-controls="pane">' + t[1] + "</button>";
    }).join("");
  }

  function renderTabs() {
    $$("#tabs button").forEach(function (b) {
      b.setAttribute("aria-selected", b.dataset.tab === S.tab ? "true" : "false");
    });
    $("#pane").setAttribute("aria-labelledby", "tab-" + S.tab);
  }

  function renderPane() {
    const d = S.data;
    let html = "";
    if (S.tab === "code" && d.code) html = AD.codeBlock(d.code);
    else if (S.tab === "tests" && d.tests) html = AD.codeBlock(d.tests);
    else if (S.tab === "output" && d.output) html = AD.outputBlock(d.output);
    else if (S.tab === "spec" && d.spec) html = '<div class="prose">' + AD.md(d.spec) + "</div>";
    else if (S.tab === "review" && d.review) html = '<div class="prose">' + AD.md(d.review) + "</div>";
    else if (S.tab === "security" && d.security_report) html = '<div class="prose">' + AD.md(d.security_report) + "</div>";
    else if (S.tab === "devops" && d.dockerfile) {
      html = "<h4>Dockerfile</h4>" + AD.plainBlock(d.dockerfile) + "<h4>CI workflow</h4>" + AD.plainBlock(d.ci || "");
    }
    $("#pane").innerHTML = html || '<p class="empty">' + AD.esc(EMPTY[S.tab]) + "</p>";
  }

  function renderAll() {
    renderHead();
    renderTimeline();
    renderTabs();
    renderPane();
  }

  function closeStream() {
    if (S.es) { S.es.close(); S.es = null; }
  }
  function startTimer() {
    stopTimer();
    S.timer = setInterval(renderStats, 1000);
  }
  function stopTimer() {
    if (S.timer) { clearInterval(S.timer); S.timer = null; }
  }

  function showError(message) {
    closeStream();
    stopTimer();
    setRunning(false);
    S.phase = "error";
    S.error = message || "The run failed.";
    S.next = null;
    renderAll();
  }

  function itemsFromState(st) {
    return (st.metrics || []).map(function (m, i) {
      const line = (st.log || [])[i] || "";
      return {
        agent: m.agent,
        message: AD.cleanMessage(line),
        secs: m.seconds,
        ok: m.agent === "runner" ? /PASS/.test(line) : null,
      };
    });
  }

  function showFinished(run, restored) {
    closeStream();
    stopTimer();
    setRunning(false);
    const st = run.result;
    S.runId = run.id;
    S.task = run.task;
    S.restored = !!restored;
    S.items = itemsFromState(st);
    S.data = {
      spec: st.spec, tests: st.tests, code: st.code, output: st.output, review: st.review,
      security_report: st.security_report, dockerfile: st.dockerfile, ci: st.ci,
    };
    S.tokens = st.tokens || 0;
    S.iteration = st.iteration || 0;
    S.next = null;
    S.phase = st.passed ? "pass" : "fail";
    if (restored) {
      S.follow = false;
      S.tab = st.passed ? "code" : "output";
    } else if (S.follow) {
      S.tab = st.passed ? "code" : "output";
    }
    renderAll();
  }

  async function finish(id) {
    closeStream();
    try {
      const run = await getJson("/runs/" + encodeURIComponent(id));
      if (run.result) showFinished(run, false);
      else showError(run.error || "The run ended without a result.");
    } catch (e) {
      showError("The run finished, but its result could not be loaded.");
    }
  }

  function onNode(ev) {
    const now = Date.now();
    S.items.push({
      agent: ev.node,
      message: AD.cleanMessage(ev.message),
      secs: (now - S.last) / 1000,
      ok: ev.node === "runner" ? !!ev.passed : null,
    });
    S.last = now;
    Object.assign(S.data, ev.data || {});
    S.tokens = ev.tokens || 0;
    S.iteration = ev.iteration || 0;
    S.next = ev.next || null;
    if (S.follow && FOLLOW[ev.node] && !(ev.node === "runner" && ev.passed)) S.tab = FOLLOW[ev.node];
    renderAll();
  }

  function attach(id) {
    closeStream();
    S.runId = id;
    const es = new EventSource("/runs/" + encodeURIComponent(id) + "/stream");
    S.es = es;
    es.onmessage = function (m) {
      let ev;
      try { ev = JSON.parse(m.data); } catch (e) { return; }
      if (ev.type === "node") onNode(ev);
      else if (ev.type === "done") finish(id);
      else if (ev.type === "error") showError(ev.message);
    };
    es.onerror = function () {
      if (S.running) showError("Lost the connection to the run. If the server restarted, start the run again.");
    };
  }

  async function startRun(e) {
    e.preventDefault();
    if (S.running) return;
    const task = $("#task").value.trim();
    const hint = $("#hint");
    if (task.length < 5) {
      hint.textContent = "Describe the function you want, for example: Implement slugify(text) that lowercases and joins words with hyphens.";
      return;
    }
    hint.textContent = "";
    closeStream();
    setRunning(true);
    S.items = []; S.data = {}; S.tokens = 0; S.iteration = 0; S.next = "architect";
    S.task = task; S.restored = false; S.follow = true; S.tab = "spec"; S.phase = "running";
    S.error = ""; S.runId = null; S.start = Date.now(); S.last = S.start;
    startTimer();
    renderAll();
    $("#stage").scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    try {
      const res = await fetch("/runs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ task: task, max_iters: Number($("#iters").value) }),
      });
      if (!res.ok) throw new Error("The server rejected the request (" + res.status + ").");
      const body = await res.json();
      remember(body.id);
      attach(body.id);
    } catch (err) {
      showError(err.message || "Could not reach the server.");
    }
  }

  async function restore() {
    try {
      const id = recall();
      if (id) {
        const run = await getJson("/runs/" + encodeURIComponent(id));
        if (run.status === "done" && run.result) { showFinished(run, true); return; }
        if (run.status === "running" || run.status === "queued") {
          S.task = run.task; S.restored = false; S.phase = "running"; S.items = []; S.data = {};
          S.next = "architect"; S.follow = true; S.tab = "spec";
          S.start = (run.created || Date.now() / 1000) * 1000; S.last = Date.now();
          setRunning(true);
          startTimer();
          renderAll();
          attach(id);
          return;
        }
      }
      const list = await getJson("/runs");
      const last = list.find(function (r) { return r.status === "done"; });
      if (last) {
        const run = await getJson("/runs/" + encodeURIComponent(last.id));
        if (run.result) showFinished(run, true);
      }
    } catch (e) {
      renderAll();
    }
  }

  async function loadStatus() {
    const el = $("#status");
    try {
      const s = await getJson("/api/status");
      const map = {
        ok: ["ok", s.model + " is ready"],
        missing: ["warn", "Run: ollama pull " + s.model],
        offline: ["bad", "Ollama is offline"],
      };
      const pair = map[s.ollama] || ["bad", "Status unknown"];
      el.dataset.tone = pair[0];
      $(".t", el).textContent = pair[1];
      if (s.max_iters && !S.itersSet) {
        $("#iters").value = String(Math.min(Math.max(s.max_iters, 1), 8));
        S.itersSet = true;
      }
    } catch (e) {
      el.dataset.tone = "bad";
      $(".t", el).textContent = "Server unreachable";
    }
  }

  function reveal(root) {
    const rows = $$(".py-line", root).map(function (line) { return $$(".m", line); });
    const all = rows.reduce(function (a, r) { return a.concat(r); }, []);
    if (reduce || !("IntersectionObserver" in window)) {
      all.forEach(function (m) { m.classList.add("on"); });
      return;
    }
    const play = function () {
      let offset = 0;
      rows.forEach(function (row) {
        row.forEach(function (m, i) { setTimeout(function () { m.classList.add("on"); }, offset + i * 24); });
        offset += row.length * 24 + 150;
      });
    };
    const io = new IntersectionObserver(function (entries) {
      if (entries.some(function (e) { return e.isIntersecting; })) { io.disconnect(); play(); }
    }, { threshold: 0.35 });
    io.observe(root);
  }

  async function loadEvidence() {
    let data = {};
    try { data = await getJson("/api/benchmark"); } catch (e) { data = {}; }
    const modes = MODES.filter(function (m) { return data[m[0]]; });
    const body = $("#evidence-body");
    if (!modes.length) {
      $("#ev-lede").textContent = "";
      body.innerHTML = '<p class="lede">No benchmark results yet. Run <code>python -m eval.run_eval --mode full --seeds 3</code> in the project folder, then reload this page.</p>';
      return;
    }
    const first = data[modes[0][0]];
    $("#ev-lede").textContent = first.tasks + " tasks, " + first.seeds + " seeds each, on " + first.model +
      ". No agent sees the hidden tests. Each mark below is one run.";
    $("#py-rows").innerHTML = modes.map(function (m) {
      const d = data[m[0]];
      const runs = d.rows;
      const passed = runs.filter(function (r) { return r.hidden_passed; }).length;
      const marks = runs.map(function (r) {
        return '<span class="m ' + (r.hidden_passed ? "ok" : "bad") + '">' + (r.hidden_passed ? "." : "F") + "</span>";
      }).join("");
      return '<div class="py-row"><div class="py-meta"><strong>' + m[1] + "</strong><span>" + m[2] + "</span></div>" +
        '<div class="py-line" role="img" aria-label="' + passed + " of " + runs.length + ' runs passed the hidden tests">' + marks + "</div>" +
        '<div class="py-rate"><strong>' + Math.round(d.pass_at_1 * 100) + "%</strong><span>" + passed + " of " + runs.length + "</span></div></div>";
    }).join("");
    $("#legend").innerHTML = '<span class="m ok on">.</span> passed the hidden tests, <span class="m bad on">F</span> failed them.';
    $("#ev-findings").innerHTML = AD.findings(data).map(function (t) { return "<p>" + AD.esc(t) + "</p>"; }).join("");
    const ids = [];
    modes.forEach(function (m) {
      data[m[0]].rows.forEach(function (r) { if (ids.indexOf(r.id) < 0) ids.push(r.id); });
    });
    const cell = function (k, id) {
      return data[k].rows.filter(function (r) { return r.id === id; }).map(function (r) {
        return '<span class="m ' + (r.hidden_passed ? "ok" : "bad") + ' on">' + (r.hidden_passed ? "." : "F") + "</span>";
      }).join("");
    };
    $("#ev-tasks").innerHTML = '<table class="tasks"><thead><tr><th scope="col">Task</th>' +
      modes.map(function (m) { return '<th scope="col">' + m[1] + "</th>"; }).join("") + "</tr></thead><tbody>" +
      ids.map(function (id) {
        return '<tr><th scope="row">' + AD.esc(AD.taskName(id)) + "</th>" +
          modes.map(function (m) { return "<td>" + cell(m[0], id) + "</td>"; }).join("") + "</tr>";
      }).join("") + "</tbody></table>";
    reveal($("#py-rows"));
  }

  function init() {
    $("#examples").innerHTML = "<span>Examples</span>" + EXAMPLES.map(function (e, i) {
      return '<button type="button" class="chip" data-i="' + i + '">' + AD.esc(e.label) + "</button>";
    }).join("");
    $("#iters").innerHTML = [1, 2, 3, 4, 5, 6, 7, 8].map(function (n) {
      return '<option value="' + n + '">' + n + "</option>";
    }).join("");
    $("#iters").value = "5";
    $("#task").value = EXAMPLES[0].task;
    buildTabs();

    $("#examples").addEventListener("click", function (e) {
      const b = e.target.closest(".chip");
      if (!b) return;
      $("#task").value = EXAMPLES[Number(b.dataset.i)].task;
      $("#task").focus();
    });
    $("#tabs").addEventListener("click", function (e) {
      const b = e.target.closest("button[data-tab]");
      if (!b) return;
      S.tab = b.dataset.tab;
      S.follow = false;
      renderTabs();
      renderPane();
    });
    $("#composer").addEventListener("submit", startRun);
    $("#task").addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter") $("#composer").requestSubmit();
    });

    renderAll();
    loadStatus();
    loadEvidence();
    restore();
    setInterval(loadStatus, 20000);
  }

  init();
})();
