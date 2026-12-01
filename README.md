# AutoDev

Multi-agent software engineering pipeline: Architect → Tester (tests first) → Coder → sandboxed pytest → repair loop → Security (Bandit + LLM triage) → Reviewer → DevOps.

```mermaid
flowchart LR
  A[Architect] --> T[Tester] --> C[Coder] --> R[Runner]
  R -- fail, iterations left --> C
  R -- pass or cap --> S[Security]
  S -- high finding, once --> C
  S --> V[Reviewer] --> D[DevOps]
```

## Quickstart

```
pip install -r requirements.txt && pip install -e .
cp .env.example .env
pytest -q
autodev "Implement slugify(text) ... Module: solution.py"
streamlit run ui/app.py
```

## Evaluation

Hidden tests are never shown to the agents. Modes: `single` (one LLM call), `norepair` (full pipeline, one attempt), `full`.

```
python -m eval.run_eval --mode single
python -m eval.run_eval --mode full --seeds 3
python -m eval.report
```

Results: docs/benchmark.md

## Limitations

- Single-module output
- Subprocess sandbox by default; Docker sandbox with SANDBOX=docker
- Tester agent can write a wrong test; hidden tests expose this
- Optional tracing: pip install langfuse and set LANGFUSE\_\* keys
