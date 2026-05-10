"""A/B comparison between two BenchmarkReports.

Computes per-axis deltas, identifies the winner per axis, and an overall
winner based on weighted_overall_score.
"""

from __future__ import annotations

import uuid

from feasibility_bench.models import (
    ABComparison,
    ABDelta,
    BenchmarkReport,
)


# Axes where lower variance / smaller drift is rewarded — both judges already
# normalise to 0-1 with higher = better, so the universal rule is "higher wins".
SIGNIFICANCE_DELTA = 0.02  # below this absolute delta, declare a tie


def compare_models(
    report_a: BenchmarkReport, report_b: BenchmarkReport
) -> ABComparison:
    """Compare two benchmark reports run on the same set of test cases."""
    if report_a.n_cases != report_b.n_cases:
        raise ValueError(
            f"A/B reports must cover the same cases "
            f"(got {report_a.n_cases} vs {report_b.n_cases})"
        )

    a_by_axis = {a.axis: a.mean_score for a in report_a.by_axis}
    b_by_axis = {a.axis: a.mean_score for a in report_b.by_axis}
    all_axes = sorted(set(a_by_axis.keys()) | set(b_by_axis.keys()))

    deltas: list[ABDelta] = []
    for axis in all_axes:
        a_score = a_by_axis.get(axis, 0.0)
        b_score = b_by_axis.get(axis, 0.0)
        delta = b_score - a_score
        delta_pct = (delta / a_score * 100.0) if a_score > 0 else None

        if abs(delta) < SIGNIFICANCE_DELTA:
            winner = "tie"
        elif delta > 0:
            winner = report_b.model_label
        else:
            winner = report_a.model_label

        deltas.append(
            ABDelta(
                axis=axis,
                model_a_score=round(a_score, 4),
                model_b_score=round(b_score, 4),
                delta=round(delta, 4),
                delta_pct=round(delta_pct, 2) if delta_pct is not None else None,
                winner=winner,
            )
        )

    a_overall = report_a.weighted_overall_score
    b_overall = report_b.weighted_overall_score
    if abs(b_overall - a_overall) < SIGNIFICANCE_DELTA:
        overall_winner = "tie"
    elif b_overall > a_overall:
        overall_winner = report_b.model_label
    else:
        overall_winner = report_a.model_label

    return ABComparison(
        comparison_id=str(uuid.uuid4()),
        model_a_label=report_a.model_label,
        model_b_label=report_b.model_label,
        a_overall_score=round(a_overall, 4),
        b_overall_score=round(b_overall, 4),
        overall_winner=overall_winner,
        deltas=deltas,
        n_cases=report_a.n_cases,
    )
