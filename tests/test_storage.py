"""Storage round-trip tests."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest

from feasibility_bench import EvalRunner, build_report
from feasibility_bench.storage import EvalRepository, init_db


@pytest.fixture
async def db():
    with tempfile.TemporaryDirectory() as tmp:
        db = await init_db(str(Path(tmp) / "test.db"))
        yield db
        await db.close()


async def test_save_and_load_run(db, brief_a_pompe, case_pompe):
    runner = EvalRunner()
    run = await runner.run(brief_a_pompe, case_pompe, model_label="model_a")
    repo = EvalRepository(db)
    await repo.save_run(run)

    loaded = await repo.get_run(run.run_id)
    assert loaded is not None
    assert loaded.model_label == "model_a"
    assert len(loaded.judgements) == 7


async def test_list_runs_for_model(db, briefs_a, all_cases):
    runner = EvalRunner()
    pairs = list(zip(briefs_a, all_cases))
    runs = await runner.run_many(pairs, model_label="model_a")
    repo = EvalRepository(db)
    for r in runs:
        await repo.save_run(r)

    listed = await repo.list_runs_for_model("model_a")
    assert len(listed) == 4


async def test_save_and_load_report(db, briefs_a, all_cases):
    runner = EvalRunner()
    pairs = list(zip(briefs_a, all_cases))
    runs = await runner.run_many(pairs, model_label="model_a")
    report = build_report(runs, model_label="model_a")
    repo = EvalRepository(db)
    await repo.save_report(report)

    loaded = await repo.get_report(report.report_id)
    assert loaded is not None
    assert loaded.weighted_overall_score == report.weighted_overall_score
    assert loaded.n_cases == 4
