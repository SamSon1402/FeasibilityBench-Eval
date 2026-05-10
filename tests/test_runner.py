"""Runner and reporter tests."""

from __future__ import annotations

import pytest

from feasibility_bench import EvalRunner, build_report
from feasibility_bench.models import DEFAULT_WEIGHTS


async def test_runner_returns_one_run_per_pair(briefs_a, all_cases):
    runner = EvalRunner()
    pairs = list(zip(briefs_a, all_cases))
    runs = await runner.run_many(pairs, model_label="model_a")
    assert len(runs) == 4
    for run in runs:
        assert len(run.judgements) == 7  # 7 axes
        assert 0.0 <= run.weighted_score <= 1.0


async def test_runner_weighted_score_uses_weights(briefs_a, all_cases):
    """Set a weight to 1.0 for one axis only and verify the overall = that axis' score."""
    runner = EvalRunner(weights={"provenance": 1.0, "numeric": 0, "reasoning": 0,
                                  "format": 0, "hallucination": 0, "latency": 0, "cost": 0})
    run = await runner.run(briefs_a[0], all_cases[0], model_label="model_a")
    provenance_score = next(j.score for j in run.judgements if j.axis == "provenance")
    assert run.weighted_score == provenance_score


async def test_runner_validates_weights_cover_all_judges():
    with pytest.raises(ValueError):
        EvalRunner(weights={"provenance": 1.0})  # missing other axes


async def test_runner_runs_judges_concurrently(briefs_a, all_cases):
    """All 7 judges should complete quickly because they run in parallel."""
    runner = EvalRunner()
    run = await runner.run(briefs_a[0], all_cases[0], model_label="model_a")
    # Even with 7 judges, total should be very fast for the rule-based ones
    assert run.duration_ms < 200


async def test_report_aggregates_per_axis(briefs_a, all_cases):
    runner = EvalRunner()
    pairs = list(zip(briefs_a, all_cases))
    runs = await runner.run_many(pairs, model_label="model_a")
    report = build_report(runs, model_label="model_a")
    assert report.n_cases == 4
    axes = {a.axis for a in report.by_axis}
    assert axes == set(DEFAULT_WEIGHTS.keys())


async def test_report_distinguishes_models(briefs_a, briefs_b, all_cases):
    runner = EvalRunner()
    pairs_a = list(zip(briefs_a, all_cases))
    pairs_b = list(zip(briefs_b, all_cases))

    runs_a = await runner.run_many(pairs_a, model_label="model_a")
    runs_b = await runner.run_many(pairs_b, model_label="model_b")
    rep_a = build_report(runs_a, model_label="model_a")
    rep_b = build_report(runs_b, model_label="model_b")

    # Model A should beat Model B overall (better numeric accuracy + no hallucinations)
    assert rep_a.weighted_overall_score > rep_b.weighted_overall_score
