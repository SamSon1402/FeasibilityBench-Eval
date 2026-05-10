"""FastAPI server for FeasibilityBench-Eval.

Endpoints:
    POST /eval       — evaluate one (Brief, TestCase) pair → EvalRun
    POST /report     — build a BenchmarkReport from a list of EvalRuns
    POST /compare    — A/B compare two BenchmarkReports
    GET  /runs/{id}  — fetch a persisted run
    GET  /healthz
"""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from feasibility_bench import EvalRunner, build_report, compare_models
from feasibility_bench.models import (
    ABComparison,
    BenchmarkReport,
    Brief,
    EvalRun,
    TestCase,
)
from feasibility_bench.storage import EvalRepository, init_db

_state: dict = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_path = os.environ.get("DB_PATH", "feasibility_bench.db")
    _state["db"] = await init_db(db_path)
    _state["repo"] = EvalRepository(_state["db"])
    _state["runner"] = EvalRunner()
    yield
    await _state["db"].close()


app = FastAPI(title="FeasibilityBench-Eval", lifespan=lifespan)


class EvalRequest(BaseModel):
    brief: Brief
    test_case: TestCase
    model_label: str = "model_under_test"


class ReportRequest(BaseModel):
    model_label: str
    runs: list[EvalRun]


class CompareRequest(BaseModel):
    report_a: BenchmarkReport
    report_b: BenchmarkReport


@app.post("/eval", response_model=EvalRun)
async def eval_pair(payload: EvalRequest) -> EvalRun:
    runner: EvalRunner = _state["runner"]
    repo: EvalRepository = _state["repo"]
    run = await runner.run(payload.brief, payload.test_case, payload.model_label)
    await repo.save_run(run)
    return run


@app.post("/report", response_model=BenchmarkReport)
async def post_report(payload: ReportRequest) -> BenchmarkReport:
    if not payload.runs:
        raise HTTPException(status_code=400, detail="Need at least one run")
    report = build_report(payload.runs, model_label=payload.model_label)
    await _state["repo"].save_report(report)
    return report


@app.post("/compare", response_model=ABComparison)
async def post_compare(payload: CompareRequest) -> ABComparison:
    return compare_models(payload.report_a, payload.report_b)


@app.get("/runs/{run_id}", response_model=EvalRun)
async def get_run(run_id: str) -> EvalRun:
    run = await _state["repo"].get_run(run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}
