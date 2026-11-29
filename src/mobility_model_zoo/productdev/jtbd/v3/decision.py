"""The decision rule of pilot-v3 as a pure function (feature 025, T025, research R7).

Source: `pilot_thresholds.decision`, `keep_always_stop` and `per_language` of the owner-approved brief,
copied verbatim into the criteria file. Every threshold and floor is read from that file.

Per number of a field, with its estimate, the lower bound of its interval and its units:

- fewer than MIN_UNITS units (or `min_true_items`): underpowered at the pilot, and the sample is
  extended once; still underpowered after that (extension or holdout): not measured;
- estimate below the floor: not produced;
- estimate between floor and threshold: one guideline revision (`revise`), scored again on a fresh
  holdout; at the holdout it is produced only if it meets the rule, else not produced;
- estimate at the threshold with the lower bound below the floor: extended once (`extend`); after the
  extension (or at the holdout) still below: not produced;
- otherwise produced.

A field with two numbers needs both: its outcome is the worse of the two. A field whose criteria carry
`on_fail` (job_kind) is scored again collapsed (`<field>_collapsed_kappa`, same threshold) before it is
dropped. A keep_always field that is not produced or not measured, at any step, stops the pilot in that
language. Each language is decided on its own.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from mobility_model_zoo.productdev.jtbd.errors import ValidationFailed
from mobility_model_zoo.productdev.jtbd.jsonio import read_json, write_json

PRODUCED = "produced"
REVISE = "revise"
EXTEND = "extend"
UNDERPOWERED = "underpowered"
NOT_MEASURED = "not_measured"
NOT_PRODUCED = "not_produced"
# Worst first: the outcome of a field with two numbers is the earlier of the two.
RANK = (NOT_PRODUCED, NOT_MEASURED, UNDERPOWERED, EXTEND, REVISE, PRODUCED)
ABSENT = (NOT_PRODUCED, NOT_MEASURED)
PENDING = (UNDERPOWERED, EXTEND, REVISE)

PILOT_STOPPED = "pilot_stopped"
OPEN = "open"
DECIDED = "decided"

# "with fewer than 30 the field is underpowered" (brief, pilot_thresholds.decision); a test keeps this
# constant and the text in step.
MIN_UNITS = 30

# The numbers of each field, named as in `pilot_thresholds.thresholds`. relevance_kappa stands for
# relevant and item_matching_f1 for quote (keep_always_stop).
FIELD_NUMBERS: dict[str, tuple[str, ...]] = {
    "relevant": ("relevance_kappa",),
    "quote": ("item_matching_f1",),
    "kind": ("kind_kappa",),
    "actor_type": ("actor_type_kappa",),
    "evidence_scope": ("evidence_scope_kappa",),
    "evidence_type": ("evidence_type_weighted_kappa",),
    "job_kind": ("job_kind_kappa",),
    "mode": ("mode_masi_alpha",),
    "improve": ("improve_masi_alpha",),
    "states_solution": ("states_solution_kappa", "states_solution_true_f1"),
    "executor_role": ("executor_role_filled_kappa", "executor_role_token_f1"),
    "situation": ("situation_filled_kappa", "situation_token_f1"),
    "actor_pair": ("actor_pair_f1",),
    "means_end": ("means_end_f1",),
    "order": ("order_f1",),
}
STEPS = ("pilot", "extension", "holdout")


def thresholds(criteria: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Flat {number: {threshold, floor, ...}} from a criteria file or its `pilot_thresholds`."""
    block = criteria.get("pilot_thresholds", criteria)
    return {name: spec for group in block["thresholds"].values() for name, spec in group.items()}


def decide_number(figure: dict[str, Any] | None, spec: dict[str, Any], step: str) -> str:
    if step not in STEPS:
        raise ValidationFailed(f"unknown step {step!r}; use one of {', '.join(STEPS)}")
    figure = figure or {}
    if (figure.get("units") or 0) < int(spec.get("min_true_items", MIN_UNITS)):
        return UNDERPOWERED if step == "pilot" else NOT_MEASURED
    estimate, low = figure.get("estimate"), figure.get("ci_low")
    threshold, floor = float(spec["threshold"]), float(spec["floor"])
    if estimate is None or estimate < floor:
        return NOT_PRODUCED
    if estimate < threshold:
        return NOT_PRODUCED if step == "holdout" else REVISE
    if low is None or low < floor:
        return EXTEND if step == "pilot" else NOT_PRODUCED
    return PRODUCED


def _worst(outcomes) -> str:
    return min(outcomes, key=RANK.index)


def decide(field: str, figures: dict[str, Any], criteria: dict[str, Any], step: str) -> str:
    """Outcome of one field in one language at `step`."""
    specs = thresholds(criteria)
    return _worst(decide_number(figures.get(n), specs[n], step) for n in FIELD_NUMBERS[field])


def decide_all(
    languages: dict[str, dict[str, Any]], criteria: dict[str, Any], step: str, keep_always: list[str]
) -> dict[str, Any]:
    """Outcomes per language: {lang: {fields, status, stopped_by, absent_fields}}."""
    specs = thresholds(criteria)
    unknown = sorted(set(specs) - {n for ns in FIELD_NUMBERS.values() for n in ns})
    if unknown:
        raise ValidationFailed(f"criteria name numbers no field uses: {unknown}")
    bad_keep = sorted(set(keep_always) - set(FIELD_NUMBERS))
    if bad_keep:
        raise ValidationFailed(f"keep_always names unknown fields: {bad_keep}")
    result = {}
    for language, figures in languages.items():
        fields: dict[str, dict[str, Any]] = {}
        for field, numbers in FIELD_NUMBERS.items():
            per = {n: decide_number(figures.get(n), specs[n], step) for n in numbers}
            entry: dict[str, Any] = {"outcome": _worst(per.values()), "numbers": per}
            if any("on_fail" in specs[n] for n in numbers):
                entry["collapsed"] = False
                if entry["outcome"] == NOT_PRODUCED:
                    name = f"{field}_collapsed_kappa"
                    outcome = decide_number(figures.get(name), specs[numbers[0]], step)
                    entry = {"outcome": outcome, "collapsed": True, "numbers": {name: outcome}}
            fields[field] = entry
        stopped_by = [f for f in keep_always if fields[f]["outcome"] in ABSENT]
        if stopped_by:
            status = PILOT_STOPPED
        elif any(e["outcome"] in PENDING for e in fields.values()):
            status = OPEN
        else:
            status = DECIDED
        result[language] = {
            "fields": fields,
            "status": status,
            "stopped_by": stopped_by,
            "absent_fields": [f for f, e in fields.items() if e["outcome"] in ABSENT],
        }
    return result


def run_decide(settings, step: str) -> dict[str, Any]:
    """`jtbd v3 decide --step`: apply the rule to `analysis/<step>/agreement.json`.

    Writes `decision.json` next to it.
    """
    from mobility_model_zoo.productdev.jtbd.v3.agreement import analysis_dir, criteria

    path = analysis_dir(settings, step) / "agreement.json"
    if not path.exists():
        raise ValidationFailed(f"no {path}; run `jtbd v3 agree --step {step}` first")
    agreement = read_json(path)
    brief = yaml.safe_load(Path(settings.v3["brief"]).read_text(encoding="utf-8"))
    keep_always = list(brief.get("drop_order", {}).get("keep_always", []))
    if not keep_always:
        raise ValidationFailed(
            "the brief names no drop_order.keep_always fields; the stop rule needs them"
        )
    crit = criteria(settings)
    languages = {lang: data["figures"] for lang, data in agreement["languages"].items()}
    outcomes = decide_all(languages, crit, step, keep_always)
    from mobility_model_zoo.productdev.jtbd.v3 import bench

    state = bench.after_decide(settings, step, outcomes, keep_always)
    write_json(
        analysis_dir(settings, step) / "decision.json",
        {
            "benchmark": agreement.get("benchmark"),
            "step": step,
            "keep_always": keep_always,
            "rule": crit.get("pilot_thresholds", {}).get("decision"),
            "languages": outcomes,
        },
    )
    return {
        "state": state["state"],
        "languages": {
            lang: {"status": v["status"], "stopped_by": v["stopped_by"]} for lang, v in outcomes.items()
        },
        "absent_fields": state["absent_fields"],
    }
