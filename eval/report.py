import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    files = sorted((ROOT / "eval" / "results").glob("*.json"))
    lines = [
        "# Benchmark",
        "",
        "| Mode | Model | Tasks | Seeds | pass@1 (hidden) | Avg iterations | Avg tokens | Avg cost USD | Avg seconds |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for p in files:
        d = json.loads(p.read_text(encoding="utf-8"))
        lines.append(
            f"| {d['mode']} | {d['model']} | {d['tasks']} | {d['seeds']} | {d['pass_at_1']:.0%} | "
            f"{d['avg_iterations']:.2f} | {d['avg_tokens']:.0f} | {d['avg_cost']:.5f} | {d['avg_seconds']:.1f} |"
        )
    out = ROOT / "docs" / "benchmark.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()