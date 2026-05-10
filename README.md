# FeasibilityBench-Eval

> Multi-axis eval harness for LLM-generated feasibility briefs.

A standalone Python eval framework that scores briefs produced by an upstream
multi-agent pipeline (see [PLU-FeasibilityAgent](../plu_feasibility_agent))
across **7 independent axes**, supports A/B model comparison, and persists every
run for trend analysis.

Designed as the third of three reference systems for [Davis](https://www.eu-startups.com/2026/05/french-ai-real-estate-startup-davis-raises-e4-6-million-and-unveils-gaudi-1-for-automated-architectural-generation/).

---

## What it does

```
TestCase + Brief
       ↓
  ┌─────────────────────────────────────────┐
  │  7 judges run in parallel (asyncio)     │
  │  ─────────────────────────────────────  │
  │  · provenance      coverage of claims   │
  │  · numeric         metric distance      │
  │  · reasoning       coherence checks     │
  │  · format          schema conformance   │
  │  · hallucination   citation validity    │
  │  · latency         runtime budget       │
  │  · cost            token budget         │
  └─────────────────────────────────────────┘
       ↓
  EvalRun: per-axis scores + weighted overall + verdict
       ↓
  Aggregated benchmark report + A/B comparison
```

For every (test_case, brief) pair, all judges run concurrently and emit a
0-1 score plus reasoning. The reporter aggregates these into a benchmark
matrix you can render as a heatmap, export as CSV, or POST to the API.

---

## The 7 axes

| Axis | What it measures | Default weight | Default threshold |
|---|---|---|---|
| **provenance** | fraction of claims grounded in ≥1 valid fact | 0.20 | 0.95 |
| **numeric** | mean relative error of headline metrics vs ground truth | 0.20 | 0.85 |
| **reasoning** | rule-based coherence checks (paragraphs, entities, structure) | 0.15 | 0.80 |
| **format** | schema conformance, plausible value ranges | 0.10 | 1.00 |
| **hallucination** | every cited fact_id exists in supporting_facts | 0.20 | 1.00 |
| **latency** | runtime under per-case budget | 0.075 | 0.90 |
| **cost** | tokens under per-case budget | 0.075 | 0.90 |

Weights, thresholds, and individual judges are all swappable via config.

---

## Project structure

```
feasibility_bench_eval/
├── src/feasibility_bench/
│   ├── models.py            # TestCase, EvalRun, JudgementResult, BenchmarkReport
│   ├── judges/              # 7 axis-specific judges, all Protocol-based
│   ├── runner.py            # EvalRunner — async parallel judge execution
│   ├── reporter.py          # Aggregation + heatmap rendering
│   ├── ab_compare.py        # A/B model comparison with per-axis deltas
│   ├── storage/             # Async SQLAlchemy 2.0 — runs persist for trend analysis
│   ├── api/main.py          # FastAPI: /eval /compare /reports
│   └── cli.py               # Typer CLI
├── tests/                   # 24 tests
├── data/
│   ├── test_cases/          # 4 golden test cases (Paris parcels)
│   └── briefs/              # 8 sample briefs (4 cases × 2 models)
└── examples/
    ├── run_eval.py          # Eval one model across all cases
    ├── compare_models.py    # A/B compare model_A vs model_B
    └── show_heatmap.py      # Render a colored heatmap to terminal
```

---

## Quick start

```bash
pip install -e .

# Run eval for model A across all 4 test cases
python -m feasibility_bench.cli eval data/briefs/model_a/ data/test_cases/

# A/B compare two models
python -m feasibility_bench.cli compare \
    data/briefs/model_a/ data/briefs/model_b/ data/test_cases/

# Pretty heatmap
python examples/show_heatmap.py

# API
uvicorn feasibility_bench.api.main:app
```

---

## Design notes

### No LLM-as-judge dependency by default

The reasoning judge defaults to **rule-based** checks (does each paragraph
mention the parcel? does the IRR appear in a numeric form? do all sections have
content?). This makes the eval reproducible, fast, and free. A real LLM-as-judge
backend can be plugged in via the `Judge` Protocol if you want it.

### Asyncio over judge execution

All 7 judges for a given (test_case, brief) pair run concurrently via
`asyncio.gather`. With even a single core this brings a 4-judge eval below
50ms. With real network-bound judges (e.g. live LLM calls), the speedup is
linear in judge count.

### Stable across runs

The judges are pure functions of (test_case, brief). Same inputs always produce
the same scores. This is essential for A/B compare, regression tracking, and CI.

### Weighted aggregation

Per-axis scores are aggregated into an overall score using config-driven
weights. The default profile is documented above, but you can pass any
`{axis: weight}` map at runtime.

---

## Running tests

```bash
pytest
```

24 tests, ~0.5s. Covers each judge in isolation, runner end-to-end, A/B
comparison, and storage round-trip.

---

## License

MIT
