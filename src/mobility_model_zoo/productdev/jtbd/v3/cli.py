"""`jtbd v3 …`: benchmark steps of pilot-v3 (contracts/cli.md of feature 025)."""

from __future__ import annotations

import json
import sys
from collections.abc import Callable
from typing import Any

import typer

from mobility_model_zoo.productdev.jtbd.config import Settings, load_settings
from mobility_model_zoo.productdev.jtbd.errors import PilotError, ValidationFailed

app = typer.Typer(
    no_args_is_help=True,
    help="Benchmark pilot-v3: separation, samples, freeze, agreement, decision.",
)

STEP = typer.Option("pilot", "--step", help="pilot, extension or holdout")


def _run(ctx: typer.Context, fn: Callable[[Settings], Any]) -> None:
    """As `jtbd.cli._run` (not imported: that module imports this one)."""
    try:
        settings = load_settings(ctx.obj["config"])
        if settings.v3 is None:
            raise ValidationFailed("`jtbd v3` needs a config with a `v3:` block")
        result = fn(settings)
    except PilotError as exc:
        print(f"error: {exc}", file=sys.stderr)
        raise typer.Exit(exc.exit_code) from exc
    if result is not None:
        print(json.dumps(result, indent=2, ensure_ascii=False, default=str))


@app.command("agree")
def agree_cmd(ctx: typer.Context, step: str = STEP) -> None:
    """Match items, compute every figure with bootstrap intervals, per language."""
    from mobility_model_zoo.productdev.jtbd.v3.agreement import run_agreement

    _run(ctx, lambda s: run_agreement(s, step))


@app.command("decide")
def decide_cmd(ctx: typer.Context, step: str = STEP) -> None:
    """Apply the decision rule of the brief to the agreement of one step."""
    from mobility_model_zoo.productdev.jtbd.v3.decision import run_decide

    _run(ctx, lambda s: run_decide(s, step))


@app.command("report")
def report_cmd(ctx: typer.Context) -> None:
    """Render report.md in the benchmark directory from the analysis files."""
    from mobility_model_zoo.productdev.jtbd.v3.report import render

    _run(ctx, render)


@app.command("separation")
def separation_cmd(ctx: typer.Context) -> None:
    """Reverse check of every pool snapshot against the training datasets in `v3.training`."""
    from mobility_model_zoo.productdev.jtbd.v3.bench import check_separation

    _run(ctx, check_separation)


@app.command("sample")
def sample_cmd(ctx: typer.Context, seed: int = typer.Option(None, "--seed")) -> None:
    """Draw pilot, holdout, enriched and full per language (only while the benchmark is a draft)."""
    from mobility_model_zoo.productdev.jtbd.v3.sample import run_sample

    _run(ctx, lambda s: run_sample(s, seed))


@app.command("extend-enriched")
def extend_cmd(ctx: typer.Context) -> None:
    """Extend the enriched link sample once, to its maximum size, before `decide`."""
    from mobility_model_zoo.productdev.jtbd.v3.sample import run_extend

    _run(ctx, run_extend)


@app.command("freeze-criteria")
def freeze_criteria_cmd(ctx: typer.Context) -> None:
    """Freeze chunks, samples, package, schemas, instructions, criteria and budget."""
    from mobility_model_zoo.productdev.jtbd.v3.bench import freeze_criteria

    _run(ctx, freeze_criteria)


@app.command("revise")
def revise_cmd(ctx: typer.Context, rationale: str = typer.Option(..., "--rationale")) -> None:
    """Record the one guideline revision after the owner re-approved the reassembled package."""
    from mobility_model_zoo.productdev.jtbd.v3.bench import revise

    _run(ctx, lambda s: revise(s, rationale))
