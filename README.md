# AutoDev

**A multi-agent software engineering pipeline that writes tests first, generates code, runs it in a sandbox, and repairs its own failures. It runs fully local on a 3B-parameter model and is evaluated against hidden tests.**

![python](https://img.shields.io/badge/python-3.10%2B-blue) ![langgraph](https://img.shields.io/badge/orchestration-LangGraph-green) ![model](https://img.shields.io/badge/model-qwen2.5--coder%3A3b-orange)

<!-- ![demo](docs/demo.gif) -->

## Why this project

Most LLM coding demos are single-shot generation judged by eye. AutoDev treats code generation as an engineering loop with objective feedback: tests either pass or fail. Every design choice below exists to make that loop measurable and trustworthy, including on a small, unreliable model.

## How it works

```mermaid flowchart LR A[Architect] --> T[Tester] --> C[Coder] --> R[Runner] R -- fail, iterations left --> C R -- pass or cap --> S[Security] S -- high finding, once --> C S --> V[Reviewer] --> D[DevOps] ```

| Agent | Responsibility |
|---|---|
| Architect | Writes a spec: signatures, rules, edge cases, hand-verifiable examples (no implementation) |
| Tester | Writes pytest tests from the spec **before** any code exists |
| Coder | Implements `solution.py`; on failure receives the failing assertion and full output |
| Runner | Executes tests in a sandbox (subprocess or Docker) |
| Revise tests | After 2 failures, judges per assertion whether the test or the code is wrong (once per run) |
| Security | Bandit scan plus LLM triage; high-severity findings loop back to the Coder once |
| Reviewer | Code review of `solution.py` |
| DevOps | Generates a Dockerfile and GitHub Actions workflow (template fallback if output is malformed) |

Each run saves `solution.py`, `test_solution.py`, `Dockerfile`, `.github/workflows/ci.yml`, `SECURITY.md` and `REPORT.md` (with per-agent latency and token metrics), and is recorded in SQLite.

## Key engineering decisions

- **Tests first.** The Tester sees only the spec, never the implementation, so tests are not fitted to the code.
- **Hidden-test evaluation.** Benchmark tests are never shown to any agent. This separates "passed its own tests" from "actually correct" and exposes cases where the pipeline's tests were wrong.
- **Ablation modes.** `single` (one LLM call), `norepair` (full pipeline, one attempt) and `full` isolate what the repair loop contributes.
- **Bounded loops.** Repair attempts, test revisions and security loops are all capped, so every run terminates.
- **Deterministic guardrails around a small model.** AST-based sanitizers enforce structure a 3B model cannot be trusted with (see below).
- **Observability.** Per-agent latency and tokens for every run; optional Langfuse tracing.
- **Local by design.** No API key or quota; the whole system runs on a laptop.

## Failure modes found and fixed

These came from running the system, not from planning:

| Observed failure | Root cause | Fix |
|---|---|---|
| Five identical failures regardless of repair attempts | The test file defined its own copy of the function and tested that copy | AST sanitizer rewrites tests to import from `solution` |
| Seven Bandit findings on a trivial function | The Coder mixed `assert` tests and a `__main__` block into the module | Sanitizer strips test code from `solution.py`; B101 excluded from the scan |
| Tests that could never pass | The spec contradicted itself (rule said strip hyphens, example expected one) | Architect must self-check examples; reviser decides test-vs-code per assertion |
| Coder reproduced a bug copied from the spec | The Architect ignored "no implementation" and embedded a flawed snippet | `strip_implementation` removes function bodies from specs |
| `NameError` hidden by fail-fast | Generated tests used `pytest.raises` without `import pytest` | Sanitizer adds the missing import |
| Hosted-model free-tier quota exhausted mid-development | 20 requests/day limit | Moved to a local Ollama model; permanent errors are no longer retried |

## Results

Benchmark: 13 hand-written tasks (data structures, parsing, validation), each with a hidden pytest suite. Model: `qwen2.5-coder:3b`. Seeds per task: TBD.

| Mode | Hidden pass@1 | Avg attempts | Avg tokens | Avg seconds |
|---|---|---|---|---|
| single (one LLM call) | TBD | TBD | TBD | TBD |
| norepair (pipeline, one attempt) | TBD | TBD | TBD | TBD |
| full (pipeline + repair) | TBD | TBD | TBD | TBD |

Analysis: TBD (one or two sentences: where the pipeline helped, where it did not, and the dominant failure type).

Per-run results are in `docs/benchmark.md` and `eval/results/`.

## Quickstart

Prerequisites: Python 3.10+, [Ollama](https://ollama.com).

```
ollama pull qwen2.5-coder:3b
python -m venv .venv
.venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
copy .env.example .env          # Mac/Linux: cp .env.example .env
pytest
```

## Usage

**Web UI** (live agent timeline, per-agent metrics, zip download)
```
streamlit run ui/app.py
```

**CLI**
```
python -m autodev.cli "Implement slugify(text) that lowercases and joins words with hyphens. Module: solution.py"
```

**REST API** (docs at `http://localhost:8000/docs`)
```
uvicorn api.main:app --reload
```
- `POST /runs` starts a run and returns an id
- `GET /runs/{id}/stream` streams agent events (Server-Sent Events)
- `GET /runs/{id}` returns the stored result
- `GET /runs/{id}/zip` downloads the generated project

**Docker Compose** (API and UI; Ollama runs on the host)
```
docker compose up --build
```

## Evaluation

```
python -m eval.run_eval --mode single --seeds 3
python -m eval.run_eval --mode norepair --seeds 3
python -m eval.run_eval --mode full --seeds 3
python -m eval.report
```

Add tasks in `eval/tasks.py`: each has a prompt and a hidden pytest suite that imports from `solution`.

## Sandboxing and security

- **Default (`SANDBOX=subprocess`)**: tests run in a separate process with a timeout and a scrubbed environment (variables containing KEY, TOKEN, SECRET or PASSWORD are removed). This is not a security boundary.
- **Hardened (`SANDBOX=docker`)**: tests run in a throwaway container with no network, read-only filesystem, 256 MB memory, 0.5 CPU, 64-process limit, all capabilities dropped and `no-new-privileges`. Covered by tests that run hostile code (network call, filesystem write, infinite loop).
- Generated code is scanned with Bandit before review.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `MODEL` | `qwen2.5-coder:3b` | Ollama model name |
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `NUM_CTX` | `8192` | Context window |
| `MAX_ITERS` | `5` | Maximum coder attempts |
| `SANDBOX` | `subprocess` | `subprocess` or `docker` |
| `TEST_TIMEOUT` | `60` | Seconds per test run |
| `TEMPERATURE` | `0.2` | Sampling temperature |
| `LLM_TIMEOUT` | `600` | Seconds per model call |

## Project structure

```
src/autodev/     agents, graph, sandbox runners, storage, sanitizers, service layer, CLI
api/             FastAPI service with SSE streaming
ui/              Streamlit app
eval/            benchmark tasks with hidden tests, runner, report generator
tests/           39 tests (LLM mocked): routing, sanitizers, storage, sandbox incl. hostile code
```

35 tests run by default; 4 Docker sandbox tests run when Docker is available. CI runs `ruff` and `pytest`.

## Limitations

- A 3B model is unreliable: expect failed runs, wrong tests and weak reviews. The pipeline measures this instead of hiding it.
- Output is a single Python module; no multi-file projects yet.
- The Reviewer is advisory and sometimes wrong on small models.
- The benchmark has 13 tasks; treat pass rates as indicative, not definitive.
- The test-revision step can in principle weaken tests; the hidden tests are the check against that.

## Roadmap

- Multi-file project generation
- Larger benchmark (HumanEval-style, 50+ tasks) and a model comparison table (3B vs 7B vs hosted)
- Tracing dashboard (Langfuse) and a cost model for hosted APIs
- Stronger sandbox profile (gVisor or rootless containers)

## Author

Abhijai Rajawat · [LinkedIn](https://linkedin.com/in/abhijai-rajawat) · [GitHub](https://github.com/Severus25)
