"""FeasibilityBench-Eval — multi-axis eval harness for AI-generated briefs."""

from feasibility_bench.ab_compare import compare_models
from feasibility_bench.models import (
    ABComparison,
    AxisAggregate,
    BenchmarkReport,
    Brief,
    EvalRun,
    JudgementResult,
    TestCase,
)
from feasibility_bench.reporter import build_report
from feasibility_bench.runner import EvalRunner

__version__ = "0.1.0"
__all__ = [
    "ABComparison",
    "AxisAggregate",
    "BenchmarkReport",
    "Brief",
    "EvalRun",
    "EvalRunner",
    "JudgementResult",
    "TestCase",
    "build_report",
    "compare_models",
]
