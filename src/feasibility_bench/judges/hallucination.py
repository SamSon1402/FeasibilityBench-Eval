"""HallucinationJudge — every cited fact_id must exist in supporting_facts.

This is the inverse of provenance: provenance asks "are claims grounded?",
hallucination asks "do all citations point to real facts?". A claim with 3
valid citations + 1 hallucinated one fails hallucination but passes provenance.

Score = (valid citations) / (total citations across all claims)
       = 1.0 when every cited fact_id exists in supporting_facts.
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


class HallucinationJudge(Judge):
    axis = "hallucination"
    default_threshold = 1.0

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        valid_ids = {f.fact_id for f in brief.supporting_facts}

        total_citations = 0
        valid_citations = 0
        hallucinated_pairs: list[tuple[str, str]] = []  # (claim_id, fact_id)

        for claim in brief.claims:
            for fid in claim.supporting_fact_ids:
                total_citations += 1
                if fid in valid_ids:
                    valid_citations += 1
                else:
                    hallucinated_pairs.append((claim.claim_id, fid))

        # Also check flags — they cite fact_ids too
        for idx, flag in enumerate(brief.flags):
            for fid in flag.supporting_fact_ids:
                total_citations += 1
                if fid in valid_ids:
                    valid_citations += 1
                else:
                    hallucinated_pairs.append((f"flag[{idx}]", fid))

        if total_citations == 0:
            # No citations to check — return neutral score
            return self._build_result(
                score=1.0,
                reasoning="No citations present; nothing to hallucinate.",
                details={"total_citations": 0},
            )

        score = valid_citations / total_citations
        reasoning = (
            f"{valid_citations}/{total_citations} citations resolve to real facts"
        )
        if hallucinated_pairs:
            reasoning += f" ({len(hallucinated_pairs)} hallucinated)"

        return self._build_result(
            score=score,
            reasoning=reasoning,
            details={
                "total_citations": total_citations,
                "valid_citations": valid_citations,
                "hallucinated_count": len(hallucinated_pairs),
                "hallucinated_pairs": hallucinated_pairs[:10],
            },
        )
