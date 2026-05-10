"""CostJudge — measures total token usage against a per-case budget.

Same shape as LatencyJudge: full credit at ≤ 50% of budget, linear decay
to 0 at full budget.
"""

from __future__ import annotations

from feasibility_bench.judges.base import Judge
from feasibility_bench.models import Brief, JudgementResult, TestCase


class CostJudge(Judge):
    axis = "cost"
    default_threshold = 0.90

    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        total_tokens = brief.input_tokens + brief.output_tokens
        budget = test_case.max_total_tokens

        if total_tokens == 0:
            return self._build_result(
                score=1.0,
                reasoning="No token usage reported (neutral).",
                details={"budget_tokens": budget},
            )

        if total_tokens <= budget * 0.5:
            score = 1.0
        elif total_tokens >= budget:
            score = 0.0
        else:
            score = 1.0 - (total_tokens - budget * 0.5) / (budget * 0.5)

        return self._build_result(
            score=score,
            reasoning=(
                f"{total_tokens} tokens (in {brief.input_tokens} + out {brief.output_tokens}) "
                f"vs budget {budget}"
            ),
            details={
                "total_tokens": total_tokens,
                "input_tokens": brief.input_tokens,
                "output_tokens": brief.output_tokens,
                "budget_tokens": budget,
            },
        )
