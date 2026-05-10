"""FormatJudge — schema conformance + plausible value ranges.

Pydantic validation already happens on Brief load, so this judge enforces the
softer constraints:
  - all required structural fields are non-empty
  - numeric values in plausible ranges
  - required test-case fact ids are present
  - no forbidden fact ids
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


class FormatJudge(Judge):
    axis = "format"
    default_threshold = 1.0

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        checks: dict[str, bool] = {}

        checks["has_summary_paragraphs"] = len(brief.summary_paragraphs) > 0
        checks["has_at_least_one_claim"] = len(brief.claims) > 0
        checks["has_supporting_facts"] = len(brief.supporting_facts) > 0
        checks["sdp_positive"] = brief.buildable_sdp_m2 > 0
        checks["units_positive"] = brief.buildable_units >= 1
        checks["irr_in_plausible_range"] = -5.0 <= brief.estimated_irr_pct <= 50.0
        checks["irr_sigma_non_negative"] = brief.irr_sigma_pct >= 0
        checks["land_cost_non_negative"] = brief.land_cost_ceiling_eur >= 0

        # Required & forbidden fact-id checks (test-case-driven)
        fact_ids = {f.fact_id for f in brief.supporting_facts}
        checks["all_required_facts_present"] = all(
            fid in fact_ids for fid in test_case.required_fact_ids
        )
        checks["no_forbidden_facts"] = not any(
            fid in fact_ids for fid in test_case.forbidden_fact_ids
        )

        # Brief parcel must match test case
        checks["parcel_ref_matches"] = brief.parcel.parcel_ref == test_case.parcel_ref

        passed_count = sum(1 for v in checks.values() if v)
        score = passed_count / len(checks)
        failed = [k for k, v in checks.items() if not v]
        reasoning = (
            f"{passed_count}/{len(checks)} format checks passed"
            + (f" (failed: {', '.join(failed)})" if failed else "")
        )

        return self._build_result(score=score, reasoning=reasoning, details={"checks": checks})
