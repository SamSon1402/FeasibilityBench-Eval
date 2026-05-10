"""ProvenanceJudge — measures citation coverage.

Score = (claims with ≥1 valid supporting fact) / (total claims)

Identical conceptually to project #2's ProvenanceAuditor, distilled into a
single 0-1 score for the eval harness.
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


class ProvenanceJudge(Judge):
    axis = "provenance"
    default_threshold = 0.95

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        if not brief.claims:
            return self._build_result(
                score=0.0,
                reasoning="No claims emitted — nothing to ground.",
                details={"total_claims": 0},
            )

        valid_fact_ids = {f.fact_id for f in brief.supporting_facts}
        grounded = 0
        orphans: list[str] = []

        for claim in brief.claims:
            valid_cited = [fid for fid in claim.supporting_fact_ids if fid in valid_fact_ids]
            if valid_cited:
                grounded += 1
            else:
                orphans.append(claim.claim_id)

        score = grounded / len(brief.claims)
        return self._build_result(
            score=score,
            reasoning=f"{grounded}/{len(brief.claims)} claims grounded ({score*100:.1f}% coverage)",
            details={
                "total_claims": len(brief.claims),
                "grounded_claims": grounded,
                "orphan_claim_ids": orphans,
                "coverage_pct": round(score * 100, 1),
            },
        )
