import html

from autodev.graph import route_after_runner, route_after_security

STEPS = [
    ("architect", "Architect", "📐"),
    ("tester", "Tester", "🧪"),
    ("coder", "Coder", "💻"),
    ("runner", "Runner", "▶️"),
    ("revise_tests", "Revise tests", "🔧"),
    ("security", "Security", "🛡️"),
    ("reviewer", "Reviewer", "🔍"),
    ("devops", "DevOps", "🚀"),
]

CSS = """
.hero{padding:1.4rem 0 .4rem}
.hero h1{font-size:2.9rem;font-weight:800;margin:0;background:linear-gradient(90deg,#7C5CFF,#22D3EE);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.hero p{color:#9AA4C0;font-size:1.05rem;margin:.3rem 0 .8rem}
.pill{display:inline-block;padding:.18rem .7rem;margin:0 .4rem .4rem 0;border-radius:999px;background:#1B2440;border:1px solid #2B3760;color:#C9D2EE;font-size:.8rem}
.pipe{display:flex;align-items:center;flex-wrap:wrap;gap:.35rem;margin:.6rem 0 1rem}
.step{display:flex;flex-direction:column;align-items:center;min-width:92px;padding:.55rem .6rem;border-radius:12px;background:#131A2B;border:1px solid #232D4D;transition:all .3s}
.step .ico{font-size:1.35rem}
.step .lbl{font-size:.74rem;color:#9AA4C0;margin-top:.15rem;white-space:nowrap}
.step.done{border-color:#22C55E;background:#10261C}
.step.done .lbl{color:#86EFAC}
.step.active{border-color:#7C5CFF;background:#1C1840;animation:pulse 1.2s infinite}
.step.active .lbl{color:#C4B5FD}
.step.pending{opacity:.55}
.step.skipped{opacity:.3;border-style:dashed}
.link{width:14px;height:2px;background:#2B3760}
.tag{font-size:.65rem;margin-top:.25rem;padding:0 .4rem;border-radius:6px;background:#2B3760;color:#C9D2EE}
.tag.ok{background:#14532D;color:#86EFAC}
.tag.bad{background:#5B1A1A;color:#FCA5A5}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(124,92,255,.55)}70%{box-shadow:0 0 0 10px rgba(124,92,255,0)}100%{box-shadow:0 0 0 0 rgba(124,92,255,0)}}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:.7rem;margin-bottom:1rem}
.stat{background:#131A2B;border:1px solid #232D4D;border-radius:12px;padding:.7rem .9rem}
.stat .k{color:#9AA4C0;font-size:.72rem;text-transform:uppercase;letter-spacing:.06em}
.stat .v{font-size:1.5rem;font-weight:700;color:#E6EAF2}
.banner{padding:.8rem 1rem;border-radius:12px;font-weight:600;margin-bottom:.8rem}
.banner.ok{background:#10261C;border:1px solid #22C55E;color:#86EFAC}
.banner.bad{background:#2A1515;border:1px solid #EF4444;color:#FCA5A5}
.log{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.78rem;background:#0A0E1A;border:1px solid #232D4D;border-radius:10px;padding:.7rem .9rem;color:#9AA4C0;max-height:220px;overflow-y:auto;white-space:pre-wrap}
.card{background:#131A2B;border:1px solid #232D4D;border-radius:14px;padding:1rem 1.1rem;margin-bottom:.8rem}
.card h4{margin:.1rem 0 .4rem}
.card p{color:#9AA4C0;margin:0;font-size:.9rem}
@media (max-width:700px){.stats{grid-template-columns:repeat(2,1fr)}}
"""


def next_node(node, state):
    if node == "architect":
        return "tester"
    if node == "tester":
        return "coder"
    if node == "coder":
        return "runner"
    if node == "runner":
        return route_after_runner(state)
    if node == "revise_tests":
        return "runner"
    if node == "security":
        return route_after_security(state)
    if node == "reviewer":
        return "devops"
    return None


def stepper(counts, active, runner_ok):
    parts = []
    for key, label, icon in STEPS:
        n = counts.get(key, 0)
        if key == active:
            cls = "active"
        elif n:
            cls = "done"
        elif key == "revise_tests":
            cls = "skipped"
        else:
            cls = "pending"
        tags = ""
        if n > 1:
            tags += f'<span class="tag">×{n}</span>'
        if key == "runner" and n:
            tags += '<span class="tag ok">PASS</span>' if runner_ok else '<span class="tag bad">FAIL</span>'
        parts.append(
            f'<div class="step {cls}"><div class="ico">{icon}</div><div class="lbl">{label}</div>{tags}</div>'
        )
    return '<div class="pipe">' + '<div class="link"></div>'.join(parts) + "</div>"


def stat(key, value):
    return f'<div class="stat"><div class="k">{key}</div><div class="v">{value}</div></div>'


def stats_html(elapsed, tokens, attempts, status):
    return (
        '<div class="stats">'
        + stat("Elapsed", f"{elapsed:.0f}s")
        + stat("Tokens", f"{tokens:,}")
        + stat("Attempts", attempts)
        + stat("Status", status)
        + "</div>"
    )


def log_html(lines):
    return '<div class="log">' + html.escape("\n".join(lines[-14:])) + "</div>"


def verification(rows):
    both = sum(1 for r in rows if r["self_passed"] and r["hidden_passed"])
    self_only = sum(1 for r in rows if r["self_passed"] and not r["hidden_passed"])
    hidden_only = sum(1 for r in rows if r["hidden_passed"] and not r["self_passed"])
    neither = len(rows) - both - self_only - hidden_only
    return both, self_only, hidden_only, neither