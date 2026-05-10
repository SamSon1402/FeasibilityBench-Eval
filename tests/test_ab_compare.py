"""A/B comparison tests."""

from __future__ import annotations

import pytest

from feasibility_bench import EvalRunner, build_report, compare_models


async def test_ab_compare_picks_overall_winner(briefs_a, briefs_b, all_cases):
    runner = EvalRunner()
    pairs_a = list(zip(briefs_a, all_cases))
    pairs_b = list(zip(briefs_b, all_cases))

    runs_a = await runner.run_many(pairs_a, model_label="model_a")
    runs_b = await runner.run_many(pairs_b, model_label="model_b")
    rep_a = build_report(runs_a, model_label="model_a")
    rep_b = build_report(runs_b, model_label="model_b")

    cmp = compare_models(rep_a, rep_b)
    # Model A should win overall
    assert cmp.overall_winner == "model_a"
    assert cmp.a_overall_score > cmp.b_overall_score


async def test_ab_compare_per_axis_deltas(briefs_a, briefs_b, all_cases):
    runner = EvalRunner()
    pairs_a = list(zip(briefs_a, all_cases))
    pairs_b = list(zip(briefs_b, all_cases))

    runs_a = await runner.run_many(pairs_a, model_label="model_a")
    runs_b = await runner.run_many(pairs_b, model_label="model_b")
    cmp = compare_models(
        build_report(runs_a, model_label="model_a"),
        build_report(runs_b, model_label="model_b"),
    )

    # Hallucination axis: model A perfect, model B has dangling cites
    hall = next(d for d in cmp.deltas if d.axis == "hallucination")
    assert hall.winner == "model_a"
    assert hall.delta < 0


async def test_ab_compare_rejects_mismatched_case_counts(briefs_a, briefs_b, all_cases):
    runner = EvalRunner()
    runs_a = await runner.run_many(list(zip(briefs_a, all_cases)), model_label="a")
    runs_b = await runner.run_many(list(zip(briefs_b[:2], all_cases[:2])), model_label="b")
    rep_a = build_report(runs_a, model_label="a")
    rep_b = build_report(runs_b, model_label="b")
    with pytest.raises(ValueError):
        compare_models(rep_a, rep_b)


async def test_ab_compare_returns_tie_for_close_scores(briefs_a, all_cases):
    """Comparing a model to itself should give an overall tie."""
    runner = EvalRunner()
    pairs = list(zip(briefs_a, all_cases))
    runs = await runner.run_many(pairs, model_label="model_a")
    report = build_report(runs, model_label="model_a")
    cmp = compare_models(report, report)
    assert cmp.overall_winner == "tie"
