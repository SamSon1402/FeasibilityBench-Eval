"""Judge abstract base class.

Every axis-specific judge implements `evaluate(brief, test_case) -> JudgementResult`.
Judges are stateless — same inputs always produce the same scores.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from feasibility_bench.models import Brief, JudgementResult, TestCase


class Judge(ABC):
    """Abstract base class for axis judges."""

    axis: str = "abstract"
    default_threshold: float = 0.8

    def __init__(self, threshold: float | None = None):
        self.threshold = threshold if threshold is not None else self.default_threshold

    @abstractmethod
    async def evaluate(self, brief: Brief, test_case: TestCase) -> JudgementResult:
        """Score the brief on this axis. Pure async function."""
        ...

    def _build_result(
        self,
        score: float,
        reasoning: str,
        details: dict | None = None,
    ) -> JudgementResult:
        """Helper for subclasses to build a JudgementResult consistently."""
        bounded = max(0.0, min(1.0, score))
        return JudgementResult(
            axis=self.axis,
            score=round(bounded, 4),
            passed=bounded >= self.threshold,
            threshold=self.threshold,
            reasoning=reasoning,
            details=details or {},
        )
