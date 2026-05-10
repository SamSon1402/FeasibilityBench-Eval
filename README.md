# FeasibilityBench-Eval

**The test bench that catches AI regressions before they reach customers.**

---

## The problem

You upgrade the AI model. Or change a prompt. Or swap an agent.

Did the brief get **better**? Or did it just get **faster** but less accurate?

The honest answer is usually *"we don't know"* — so you ship and hope.

That's fine until a developer relies on a brief, makes a €5M decision, and the IRR was off by 3 points because the new model rounded numbers differently.

**You need a way to measure "did this change break anything?"** before customers find out.

---

## What this does

<img width="1328" height="915" alt="image" src="https://github.com/user-attachments/assets/3e477f1f-bbd7-4e12-91a6-97aa2da62595" />


Takes a set of known parcels with known correct answers. Runs them through whichever AI version you want to test. **Scores each output across 7 dimensions.** Tells you if you got better or worse.

Then runs the same test on a different model and shows you the difference, dimension by dimension.

---

## The 7 dimensions

For every (parcel, AI brief) pair, seven judges run in parallel:

| Judge | What it checks |
|---|---|
| **Provenance** | Are claims actually backed by sources in the brief? |
| **Numeric** | Are SDP, IRR, units, and land cost within tolerance of expected values? |
| **Reasoning** | Does the narrative make sense? Are all sections covered? |
| **Format** | Is the structure correct? Are values in plausible ranges? |
| **Hallucination** | Does the brief cite any documents that don't exist? |
| **Latency** | Did it run within the time budget? |
| **Cost** | Did it stay within the token budget? |

Each judge gives a 0-1 score. The system blends them into an overall score per case, then averages across all cases.

---

## What you get back

A real comparison of two AI models on the same 4 parcels:

```
sonnet (0.988)  vs  haiku (0.720)
overall winner: sonnet · Δ = -0.267

Per-axis deltas:
  numeric        1.000  0.325  -0.675   haiku metric drift outside tolerance
  provenance     1.000  0.667  -0.333   haiku has an orphan claim
  hallucination  1.000  0.805  -0.195   haiku cites a fact that doesn't exist
  cost           0.833  0.600  -0.233
  latency        1.000  0.880  -0.120
  format         1.000  1.000   tie
  reasoning      1.000  1.000   tie
```

You can read this in 30 seconds:

- The cheaper model (Haiku) is faster but **wildly less accurate** on numbers (0.33).
- It also **hallucinates citations** sometimes (0.80 instead of 1.00).
- It still nails format and basic reasoning.

Now you have a defensible answer:

> *"Use Sonnet for live customer parcels. Use Haiku for early triage where we don't need precise numbers yet."*

That's a real product decision, backed by data.

---

## What you actually do with it

You're a Davis engineer. You want to swap the synthesis agent for a cheaper model.

1. **Run the bench against the current production model.** You get a score: 0.988.
2. **Swap to the cheaper model.** Run the bench again. New score: 0.720.
3. **Look at the per-axis deltas.** You see numeric accuracy collapsed.
4. **Decide:** keep the expensive model in production. Maybe use the cheaper one only for the early "is this parcel worth a deeper look" filter.
5. **Six months later, a new model comes out.** You bench it the same way. If it beats the production model on every axis you care about, you ship it. If not, you don't.

This turns "should we upgrade?" from a guess into a measurement.

---

## Why this matters for Davis

Davis ships AI-generated outputs to paying customers. Every model change, every prompt change, every agent change is a risk.

This system makes that risk **measurable**.

- **Every release:** run the bench. See the scores. Compare to last week. Catch regressions before customers do.
- **Cheaper model?** Bench it. See where it falls short. Decide if those tradeoffs are acceptable for your use case.
- **New competitor model claims to be better?** Run it through your bench. See for yourself.

---

## Try it yourself

```bash
unzip feasibility_bench_eval.zip
cd feasibility_bench_eval
pip install -e .

# Score one model across all 4 cases
python examples/run_eval.py

# Compare two models head-to-head
python examples/compare_models.py

# Visual heatmap of both models side-by-side
python examples/show_heatmap.py
```

Or use the CLI:

```bash
feasibility-bench compare data/briefs/model_a data/briefs/model_b data/test_cases
```

Each run takes about a second. The full A/B compare on 8 briefs runs in under 2 seconds.

---

## What's inside

- **7 axis judges** — provenance, numeric, reasoning, format, hallucination, latency, cost
- **Parallel execution** — all 7 judges run at once, not sequentially
- **No LLM dependency by default** — judges are rule-based and reproducible (you can plug in LLM-as-judge if you want)
- **A/B comparison** — head-to-head with per-axis winners
- **Persistent storage** — every run saved, so you can track score trends over time
- **CLI + REST API + colored terminal heatmap**
- **28 automated tests**

Reads briefs produced by **PLU-FeasibilityAgent** directly. Pairs naturally with **ProvenanceTrail-Reviewer** for the full pipeline → review → eval lifecycle.
