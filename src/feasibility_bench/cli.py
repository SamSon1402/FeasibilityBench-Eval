"""CLI for FeasibilityBench-Eval.

Commands:
    eval       — run eval on a directory of briefs against a directory of test cases
    compare    — A/B compare two model directories
    heatmap    — render a colored heatmap of the latest eval
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from feasibility_bench import EvalRunner, build_report, compare_models
from feasibility_bench.models import Brief, TestCase

app = typer.Typer(help="FeasibilityBench-Eval — multi-axis eval harness.")
console = Console()


# --- Helpers -------------------------------------------------------------- #


def _load_test_cases(directory: Path) -> dict[str, TestCase]:
    """Load every test_case_*.json in directory, keyed by case_id."""
    cases: dict[str, TestCase] = {}
    for path in sorted(directory.glob("*.json")):
        case = TestCase(**json.loads(path.read_text(encoding="utf-8")))
        cases[case.case_id] = case
    if not cases:
        raise FileNotFoundError(f"No test cases in {directory}")
    return cases


def _load_briefs(directory: Path) -> list[tuple[Brief, str]]:
    """Load every brief_*.json in directory; return list of (brief, case_id)."""
    out: list[tuple[Brief, str]] = []
    for path in sorted(directory.glob("*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        case_id = payload.pop("_case_id")
        out.append((Brief(**payload), case_id))
    if not out:
        raise FileNotFoundError(f"No briefs in {directory}")
    return out


# --- Commands ------------------------------------------------------------- #


@app.command("eval")
def eval_cmd(
    briefs_dir: Path = typer.Argument(..., help="Directory of brief JSON files"),
    cases_dir: Path = typer.Argument(..., help="Directory of test case JSON files"),
    model_label: str = typer.Option("model_under_test", help="Label for this model"),
    threshold: float = typer.Option(0.85, help="Overall pass threshold"),
    json_out: bool = typer.Option(False, "--json", help="Emit JSON report"),
):
    """Run eval on all briefs against the matching test cases."""
    asyncio.run(_eval_async(briefs_dir, cases_dir, model_label, threshold, json_out))


async def _eval_async(briefs_dir, cases_dir, model_label, threshold, json_out):
    cases = _load_test_cases(cases_dir)
    briefs_with_case = _load_briefs(briefs_dir)

    pairs = []
    for brief, case_id in briefs_with_case:
        if case_id not in cases:
            console.print(f"[yellow]Skipping {brief.brief_id} — no case '{case_id}'[/yellow]")
            continue
        pairs.append((brief, cases[case_id]))

    if not pairs:
        console.print("[red]No valid (brief, case) pairs found[/red]")
        raise typer.Exit(1)

    runner = EvalRunner(overall_pass_threshold=threshold)
    runs = await runner.run_many(pairs, model_label=model_label)
    report = build_report(runs, model_label=model_label)

    if json_out:
        console.print(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False))
        return

    _print_report(report)


def _print_report(report) -> None:
    pass_label = (
        f"[green]{report.n_passed}/{report.n_cases} passed[/green]"
        if report.n_passed == report.n_cases
        else f"[yellow]{report.n_passed}/{report.n_cases} passed[/yellow]"
    )
    console.print()
    console.print(
        Panel.fit(
            f"[bold]{report.model_label}[/bold]\n"
            f"weighted overall score: [yellow]{report.weighted_overall_score:.3f}[/yellow]  · "
            f"{pass_label}",
            title="[cyan]Benchmark report[/cyan]",
            border_style="cyan",
        )
    )

    axis_table = Table(title="Per-axis aggregates", show_header=True, header_style="dim")
    axis_table.add_column("axis")
    axis_table.add_column("mean", justify="right")
    axis_table.add_column("min", justify="right")
    axis_table.add_column("max", justify="right")
    axis_table.add_column("pass-rate", justify="right")
    for a in report.by_axis:
        color = "green" if a.mean_score >= 0.9 else "yellow" if a.mean_score >= 0.75 else "red"
        axis_table.add_row(
            a.axis,
            f"[{color}]{a.mean_score:.3f}[/{color}]",
            f"{a.min_score:.3f}",
            f"{a.max_score:.3f}",
            f"{a.pass_rate*100:.0f}%",
        )
    console.print()
    console.print(axis_table)

    case_table = Table(title="Per-case scores", show_header=True, header_style="dim")
    case_table.add_column("case")
    axes_in_order = sorted({j.axis for r in report.case_runs for j in r.judgements})
    for axis in axes_in_order:
        case_table.add_column(axis[:5], justify="right")
    case_table.add_column("overall", justify="right")
    case_table.add_column("✓", justify="center")
    for run in report.case_runs:
        scores_by_axis = {j.axis: j.score for j in run.judgements}
        row = [run.case_id]
        for axis in axes_in_order:
            s = scores_by_axis.get(axis, 0.0)
            color = "green" if s >= 0.9 else "yellow" if s >= 0.75 else "red"
            row.append(f"[{color}]{s:.2f}[/{color}]")
        row.append(f"{run.weighted_score:.3f}")
        row.append("[green]✓[/green]" if run.overall_passed else "[red]✕[/red]")
        case_table.add_row(*row)
    console.print()
    console.print(case_table)
    console.print()


@app.command()
def compare(
    briefs_a: Path = typer.Argument(..., help="Directory of model A briefs"),
    briefs_b: Path = typer.Argument(..., help="Directory of model B briefs"),
    cases_dir: Path = typer.Argument(..., help="Directory of test cases"),
    model_a: str = typer.Option("model_a", help="Label for model A"),
    model_b: str = typer.Option("model_b", help="Label for model B"),
):
    """A/B compare two models on the same test cases."""
    asyncio.run(_compare_async(briefs_a, briefs_b, cases_dir, model_a, model_b))


async def _compare_async(briefs_a, briefs_b, cases_dir, label_a, label_b):
    cases = _load_test_cases(cases_dir)

    async def _eval_dir(briefs_dir, label):
        pairs = [(b, cases[cid]) for b, cid in _load_briefs(briefs_dir) if cid in cases]
        runs = await EvalRunner().run_many(pairs, model_label=label)
        return build_report(runs, model_label=label)

    report_a, report_b = await asyncio.gather(
        _eval_dir(briefs_a, label_a),
        _eval_dir(briefs_b, label_b),
    )
    cmp = compare_models(report_a, report_b)

    console.print()
    winner_color = "cyan" if cmp.overall_winner == "tie" else "green"
    console.print(
        Panel.fit(
            f"[bold]{cmp.model_a_label}[/bold] [dim]({cmp.a_overall_score:.3f})[/dim]  "
            f"vs  [bold]{cmp.model_b_label}[/bold] [dim]({cmp.b_overall_score:.3f})[/dim]\n"
            f"[{winner_color}]overall winner: {cmp.overall_winner}[/{winner_color}]",
            title="[cyan]A/B comparison[/cyan]",
            border_style="cyan",
        )
    )

    delta_table = Table(title="Per-axis deltas")
    delta_table.add_column("axis")
    delta_table.add_column(label_a, justify="right")
    delta_table.add_column(label_b, justify="right")
    delta_table.add_column("Δ", justify="right")
    delta_table.add_column("winner")
    for d in cmp.deltas:
        delta_color = "green" if d.delta > 0 else "red" if d.delta < 0 else "dim"
        winner_color = "cyan" if d.winner == "tie" else "green" if d.winner == label_b else "yellow"
        delta_table.add_row(
            d.axis,
            f"{d.model_a_score:.3f}",
            f"{d.model_b_score:.3f}",
            f"[{delta_color}]{d.delta:+.3f}[/{delta_color}]",
            f"[{winner_color}]{d.winner}[/{winner_color}]",
        )
    console.print()
    console.print(delta_table)
    console.print()


@app.command()
def heatmap(
    briefs_dir: Path = typer.Argument(..., help="Directory of brief JSON files"),
    cases_dir: Path = typer.Argument(..., help="Directory of test case JSON files"),
    model_label: str = typer.Option("model", help="Label for the model"),
):
    """Render a colored heatmap (cases × axes) for the latest eval."""
    asyncio.run(_heatmap_async(briefs_dir, cases_dir, model_label))


async def _heatmap_async(briefs_dir, cases_dir, model_label):
    cases = _load_test_cases(cases_dir)
    pairs = [(b, cases[cid]) for b, cid in _load_briefs(briefs_dir) if cid in cases]
    runs = await EvalRunner().run_many(pairs, model_label=model_label)

    axes = sorted({j.axis for r in runs for j in r.judgements})
    console.print()
    console.print(f"[bold]{model_label}[/bold] — heatmap (cases × axes)")
    console.print()

    # Header
    header = "case_id".ljust(18) + "".join(a[:5].center(8) for a in axes) + "overall".center(10)
    console.print(f"[dim]{header}[/dim]")

    for run in runs:
        scores = {j.axis: j.score for j in run.judgements}
        row = run.case_id[:17].ljust(18)
        for axis in axes:
            s = scores.get(axis, 0.0)
            cell = _heatmap_cell(s)
            row += cell.center(8)
        row += f"{run.weighted_score:.3f}".center(10)
        console.print(row)
    console.print()


def _heatmap_cell(score: float) -> str:
    """Render a 0-1 score as a colored block."""
    if score >= 0.9:
        return f"[green]█[/green]{score:.2f}"
    if score >= 0.75:
        return f"[yellow]█[/yellow]{score:.2f}"
    if score >= 0.5:
        return f"[red]█[/red]{score:.2f}"
    return f"[red on red]█[/red on red]{score:.2f}"


if __name__ == "__main__":
    app()
