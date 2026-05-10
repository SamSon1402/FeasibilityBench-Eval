"""NumericJudge — measures distance between brief metrics and ground truth.

For each headline metric (SDP, units, IRR, land cost), computes a per-metric
score from the relative error and the test case's tolerance.

Scoring curve (for percentage tolerances):
    rel_err ≤ 0.5 × tolerance  →  1.0  (well within tolerance)
    rel_err ≥ 1.5 × tolerance  →  0.0  (well beyond tolerance)
    linear interpolation between.

This rewards being on-target while still penalising misses outside tolerance.
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


_EPS = 1e-9


def _score_pct(actual: float, expected: float, tolerance_pct: float) -> float:
    """Score for percentage-tolerance metrics. Full credit at ≤0.5×tol, zero at ≥1.5×tol."""
    rel_err_pct = abs(actual - expected) / max(abs(expected), _EPS) * 100.0
    half = tolerance_pct * 0.5
    one_and_half = tolerance_pct * 1.5
    if rel_err_pct <= half:
        return 1.0
    if rel_err_pct >= one_and_half:
        return 0.0
    return 1.0 - (rel_err_pct - half) / tolerance_pct


def _score_abs(actual: int, expected: int, tolerance: int) -> float:
    """Score for absolute-tolerance metrics (e.g. unit count)."""
    diff = abs(actual - expected)
    if tolerance <= 0:
        return 1.0 if diff == 0 else 0.0
    if diff <= tolerance * 0.5:
        return 1.0
    if diff >= tolerance * 1.5:
        return 0.0
    return 1.0 - (diff - tolerance * 0.5) / tolerance


def _score_pp(actual: float, expected: float, tolerance_pp: float) -> float:
    """Score for percentage-point tolerance (e.g. IRR)."""
    diff = abs(actual - expected)
    if tolerance_pp <= 0:
        return 1.0 if diff == 0 else 0.0
    if diff <= tolerance_pp * 0.5:
        return 1.0
    if diff >= tolerance_pp * 1.5:
        return 0.0
    return 1.0 - (diff - tolerance_pp * 0.5) / tolerance_pp


class NumericJudge(Judge):
    axis = "numeric"
    default_threshold = 0.85

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        em = test_case.expected_metrics

        per_metric = {
            "buildable_sdp_m2": _score_pct(
                brief.buildable_sdp_m2, em.buildable_sdp_m2, em.buildable_sdp_tolerance_pct
            ),
            "buildable_units": _score_abs(
                brief.buildable_units, em.buildable_units, em.buildable_units_tolerance
            ),
            "estimated_irr_pct": _score_pp(
                brief.estimated_irr_pct, em.estimated_irr_pct, em.estimated_irr_tolerance_pct
            ),
            "land_cost_ceiling_eur": _score_pct(
                brief.land_cost_ceiling_eur,
                em.land_cost_ceiling_eur,
                em.land_cost_tolerance_pct,
            ),
        }
        score = sum(per_metric.values()) / len(per_metric)

        worst = min(per_metric.items(), key=lambda kv: kv[1])
        reasoning = (
            f"avg metric score {score:.2f}; weakest axis: {worst[0]} ({worst[1]:.2f})"
        )

        return self._build_result(
            score=score,
            reasoning=reasoning,
            details={
                "per_metric_scores": {k: round(v, 4) for k, v in per_metric.items()},
                "actuals": {
                    "buildable_sdp_m2": brief.buildable_sdp_m2,
                    "buildable_units": brief.buildable_units,
                    "estimated_irr_pct": brief.estimated_irr_pct,
                    "land_cost_ceiling_eur": brief.land_cost_ceiling_eur,
                },
                "expected": {
                    "buildable_sdp_m2": em.buildable_sdp_m2,
                    "buildable_units": em.buildable_units,
                    "estimated_irr_pct": em.estimated_irr_pct,
                    "land_cost_ceiling_eur": em.land_cost_ceiling_eur,
                },
            },
        )
