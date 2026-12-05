(function (root) {
  "use strict";

  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function cleanMessage(msg) {
    const text = String(msg || "").replace(/^[a-z_]+:\s*/i, "");
    return text.charAt(0).toUpperCase() + text.slice(1);
  }

  function fmtSeconds(s) {
    if (s == null || isNaN(s)) return "";
    const n = Math.round(s);
    if (n < 60) return n + "s";
    return Math.floor(n / 60) + "m " + (n % 60) + "s";
  }

  const PY = /(#[^\n]*)|("""[\s\S]*?"""|'''[\s\S]*?'''|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*')|\b(def|class|return|if|elif|else|for|while|in|not|and|or|is|import|from|as|try|except|finally|raise|with|lambda|pass|break|continue|None|True|False|yield|assert|global|nonlocal|del)\b|\b(\d+(?:\.\d+)?)\b/g;

  function highlight(src) {
    const text = String(src == null ? "" : src);
    let out = "";
    let last = 0;
    text.replace(PY, function (m, c, s, k, n, off) {
      out += esc(text.slice(last, off));
      const cls = c ? "tk-c" : s ? "tk-s" : k ? "tk-k" : "tk-n";
      out += '<span class="' + cls + '">' + esc(m) + "</span>";
      last = off + m.length;
      return m;
    });
    return out + esc(text.slice(last));
  }

  function codeBlock(src) {
    return '<pre class="code">' + highlight(src) + "</pre>";
  }

  function plainBlock(src) {
    return '<pre class="code">' + esc(src) + "</pre>";
  }

  function outputBlock(src) {
    const lines = String(src == null ? "" : src).split("\n").map(function (line) {
      let cls = "";
      if (/^E\s/.test(line) || /^FAILED/.test(line) || /\bfailed\b/.test(line)) cls = "bad";
      else if (/\bpassed\b/.test(line)) cls = "ok";
      return '<span class="' + cls + '">' + esc(line) + "</span>";
    });
    return '<pre class="code">' + lines.join("\n") + "</pre>";
  }

  function inline(t) {
    return esc(t)
      .replace(/`([^`]+)`/g, "<code>$1</code>")
      .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
  }

  function md(src) {
    const lines = String(src == null ? "" : src).replace(/\r/g, "").split("\n");
    let html = "";
    let list = null;
    let para = [];
    let code = null;
    function flushPara() {
      if (para.length) {
        html += "<p>" + inline(para.join(" ")) + "</p>";
        para = [];
      }
    }
    function flushList() {
      if (list) {
        html += "</" + list + ">";
        list = null;
      }
    }
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];
      if (code !== null) {
        if (/^\s*```/.test(line)) {
          html += codeBlock(code.join("\n"));
          code = null;
        } else {
          code.push(line);
        }
        continue;
      }
      if (/^\s*```/.test(line)) {
        flushPara();
        flushList();
        code = [];
        continue;
      }
      let m = line.match(/^(#{1,6})\s+(.*)$/);
      if (m) {
        flushPara();
        flushList();
        html += "<h4>" + inline(m[2]) + "</h4>";
        continue;
      }
      m = line.match(/^\s*([-*]|\d+\.)\s+(.*)$/);
      if (m) {
        flushPara();
        const kind = /\d/.test(m[1]) ? "ol" : "ul";
        if (list !== kind) {
          flushList();
          html += "<" + kind + ">";
          list = kind;
        }
        html += "<li>" + inline(m[2]) + "</li>";
        continue;
      }
      if (!line.trim()) {
        flushPara();
        flushList();
        continue;
      }
      flushList();
      para.push(line.trim());
    }
    if (code !== null) html += codeBlock(code.join("\n"));
    flushPara();
    flushList();
    return html;
  }

  function verification(rows) {
    const t = { both: 0, selfOnly: 0, hiddenOnly: 0, neither: 0 };
    (rows || []).forEach(function (r) {
      if (r.self_passed && r.hidden_passed) t.both++;
      else if (r.self_passed) t.selfOnly++;
      else if (r.hidden_passed) t.hiddenOnly++;
      else t.neither++;
    });
    return t;
  }

  function pct(d) {
    return Math.round(d.pass_at_1 * 100);
  }

  function movement(a, b, subject) {
    if (a === b) return subject + " left the hidden pass rate at " + a + "%";
    return subject + (b > a ? " raised" : " lowered") + " the hidden pass rate from " + a + "% to " + b + "%";
  }

  function findings(data) {
    const out = [];
    if (data.single && data.norepair) {
      out.push(movement(pct(data.single), pct(data.norepair), "Writing a spec and tests before the code") + ".");
    }
    if (data.norepair && data.full) {
      const ratio = data.full.avg_tokens / Math.max(data.norepair.avg_tokens, 1);
      out.push(
        movement(pct(data.norepair), pct(data.full), "Adding the repair loop") +
          ", at " + ratio.toFixed(1) + " times the tokens per task."
      );
    }
    const total = { both: 0, selfOnly: 0, hiddenOnly: 0, neither: 0 };
    ["norepair", "full"].forEach(function (k) {
      if (!data[k]) return;
      const v = verification(data[k].rows);
      Object.keys(total).forEach(function (key) { total[key] += v[key]; });
    });
    const passedOwn = total.both + total.selfOnly;
    const failedOwn = total.hiddenOnly + total.neither;
    if (passedOwn && failedOwn) {
      let s =
        "When the pipeline's own tests passed, the hidden tests passed in " + total.both + " of " + passedOwn +
        " runs. When its own tests failed, the code still passed the hidden tests in " + total.hiddenOnly +
        " of " + failedOwn + " runs.";
      if (total.hiddenOnly / failedOwn >= 0.25) {
        s += " A failing self-test is a weak signal, which limits what a repair loop can fix.";
      }
      out.push(s);
    }
    return out;
  }

  const TASK_NAMES = {
    lru_cache: "LRU cache",
    parentheses: "Valid parentheses",
    merge_intervals: "Merge intervals",
    roman: "Roman numerals",
    rate_limiter: "Rate limiter",
    flatten: "Flatten nested list",
    lcp: "Longest common prefix",
    fizzbuzz: "FizzBuzz",
    parse_duration: "Parse duration",
    min_stack: "Min stack",
    word_frequency: "Word frequency",
    rpn: "Reverse Polish notation",
    palindrome: "Palindrome",
  };

  function taskName(id) {
    if (TASK_NAMES[id]) return TASK_NAMES[id];
    const t = String(id).replace(/_/g, " ");
    return t.charAt(0).toUpperCase() + t.slice(1);
  }

  const api = {
    esc: esc,
    cleanMessage: cleanMessage,
    fmtSeconds: fmtSeconds,
    highlight: highlight,
    codeBlock: codeBlock,
    plainBlock: plainBlock,
    outputBlock: outputBlock,
    md: md,
    verification: verification,
    findings: findings,
    taskName: taskName,
  };

  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.AD = api;
})(typeof window !== "undefined" ? window : this);
