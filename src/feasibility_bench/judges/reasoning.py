"""ReasoningJudge — rule-based coherence checks.

Default backend is rule-based for reproducibility:
  - Each section ('site', 'market', 'investment') has at least one claim
  - Each summary paragraph mentions a recognisable entity (parcel ref, address, INSEE, etc.)
  - Headline numeric values appear in the narrative (IRR pct, SDP)

Plug an LLM-as-judge backend in by subclassing and overriding `evaluate`.
"""

from __future__ import annotations

import re

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


_REQUIRED_SECTIONS = ("site", "market", "investment")


class ReasoningJudge(Judge):
    axis = "reasoning"
    default_threshold = 0.80

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        checks: dict[str, bool] = {}

        # 1. Each required section has at least one claim
        sections_present = {c.section for c in brief.claims}
        for section in _REQUIRED_SECTIONS:
            checks[f"section_{section}_present"] = section in sections_present

        # 2. At least one summary paragraph references the parcel or address
        paragraphs = " ".join(brief.summary_paragraphs).lower()
        parcel_ref_short = brief.parcel.parcel_ref.lower()
        address_keyword = test_case.address.split(",")[0].lower().strip()
        checks["narrative_mentions_parcel_or_address"] = (
            parcel_ref_short in paragraphs
            or address_keyword in paragraphs
            or brief.parcel.insee_code in paragraphs
        )

        # 3. IRR appears as a number in narrative
        checks["narrative_mentions_irr"] = bool(
            re.search(r"\d+(?:[.,]\d+)?\s*%", paragraphs)
        )

        # 4. Buildable SDP appears in narrative (within ±5% of stated)
        checks["narrative_mentions_sdp"] = self._narrative_mentions_sdp(
            paragraphs, brief.buildable_sdp_m2
        )

        # 5. At least 2 paragraphs (depth)
        checks["has_multiple_paragraphs"] = len(brief.summary_paragraphs) >= 2

        # 6. At least one flag
        checks["has_at_least_one_flag"] = len(brief.flags) > 0

        # 7. Claims cite at least 2 distinct sources (cross-source reasoning)
        cited_sources: set[str] = set()
        facts_by_id = {f.fact_id: f for f in brief.supporting_facts}
        for claim in brief.claims:
            for fid in claim.supporting_fact_ids:
                if fid in facts_by_id:
                    cited_sources.add(facts_by_id[fid].source.value)
        checks["multi_source_reasoning"] = len(cited_sources) >= 2

        passed_count = sum(1 for v in checks.values() if v)
        score = passed_count / len(checks)

        failed_keys = [k for k, v in checks.items() if not v]
        reasoning = (
            f"{passed_count}/{len(checks)} coherence checks passed"
            + (f" (failed: {', '.join(failed_keys[:3])})" if failed_keys else "")
        )

        return self._build_result(
            score=score,
            reasoning=reasoning,
            details={"checks": checks, "cited_sources": sorted(cited_sources)},
        )

    @staticmethod
    def _narrative_mentions_sdp(text: str, sdp_m2: float) -> bool:
        """Look for any number in the text within ±5% of the SDP value."""
        for match in re.finditer(r"(\d{2,5})\s*m²", text):
            try:
                n = float(match.group(1))
                if abs(n - sdp_m2) / max(sdp_m2, 1) < 0.05:
                    return True
            except ValueError:
                continue
        return False
