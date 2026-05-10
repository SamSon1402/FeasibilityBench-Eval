"""Run eval for model_a across all 4 test cases and pretty-print the report."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from rich.console import Console
from rich.table import Table

from feasibility_bench import EvalRunner, build_report
from feasibility_bench.models import Brief, TestCase

console = Console()
DATA_DIR = Path(__file__).parent.parent / "data"


def _load_cases():
    return {
        c.case_id: c
        for c in (
            TestCase(**json.loads(p.read_text(encoding="utf-8")))
            for p in (DATA_DIR / "test_cases").glob("*.json")
        )
    }


def _load_briefs(model_dir: Path):
    out = []
    for p in sorted(model_dir.glob("*.json")):
        payload = json.loads(p.read_text(encoding="utf-8"))
        case_id = payload.pop("_case_id")
        out.append((Brief(**payload), case_id))
    return out


async def main() -> None:
    cases = _load_cases()
    briefs = _load_briefs(DATA_DIR / "briefs" / "model_a")
    pairs = [(b, cases[cid]) for b, cid in briefs if cid in cases]

    runner = EvalRunner()
    runs = await runner.run_many(pairs, model_label="claude-sonnet-4-7")
    report = build_report(runs, model_label="claude-sonnet-4-7")

    console.print()
    console.print(
        f"[bold]{report.model_label}[/bold] · "
        f"weighted score: [yellow]{report.weighted_overall_score:.3f}[/yellow] · "
        f"{report.n_passed}/{report.n_cases} cases passed"
    )
    console.print()

    # Per-axis bar chart
    console.print("[bold]Per-axis aggregates[/bold]")
    for a in report.by_axis:
        bar = "█" * int(a.mean_score * 24)
        color = "green" if a.mean_score >= 0.9 else "yellow" if a.mean_score >= 0.75 else "red"
        console.print(
            f"  {a.axis:14s} [{color}]{bar:24s}[/{color}] {a.mean_score:.3f}  "
            f"[dim](pass {a.pass_rate*100:.0f}%, min {a.min_score:.2f})[/dim]"
        )

    # Per-case table
    console.print()
    table = Table(title="Per-case scores", show_header=True, header_style="dim")
    table.add_column("case")
    axes = sorted({j.axis for r in runs for j in r.judgements})
    for axis in axes:
        table.add_column(axis[:5], justify="right")
    table.add_column("overall", justify="right", style="bold")
    table.add_column("✓", justify="center")
    for run in runs:
        scores = {j.axis: j.score for j in run.judgements}
        row = [run.case_id]
        for axis in axes:
            s = scores.get(axis, 0.0)
            color = "green" if s >= 0.9 else "yellow" if s >= 0.75 else "red"
            row.append(f"[{color}]{s:.2f}[/{color}]")
        row.append(f"{run.weighted_score:.3f}")
        row.append("[green]✓[/green]" if run.overall_passed else "[red]✕[/red]")
        table.add_row(*row)
    console.print(table)
    console.print()


if __name__ == "__main__":
    asyncio.run(main())
