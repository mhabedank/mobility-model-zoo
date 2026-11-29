"""`jtbd v3 report`: render report.md from the analysis files of pilot-v3 (feature 025, T026, FR-013)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from mobility_model_zoo.productdev.jtbd.errors import ValidationFailed
from mobility_model_zoo.productdev.jtbd.jsonio import read_json
from mobility_model_zoo.productdev.jtbd.v3 import passes
from mobility_model_zoo.productdev.jtbd.v3.agreement import STEPS, analysis_dir
from mobility_model_zoo.productdev.jtbd.v3.decision import FIELD_NUMBERS

LANGUAGE_NAMES = {"de": "German", "en": "English"}


def _n(x: Any) -> str:
    return "–" if x is None else f"{x:.3f}"


def _interval(f: dict[str, Any]) -> str:
    if f.get("ci_low") is None:
        return "–"
    return f"{_n(f['ci_low'])} – {_n(f['ci_high'])}"


def _language(lang: str, data: dict[str, Any], decided: dict[str, Any] | None) -> list[str]:
    name = LANGUAGE_NAMES.get(lang, lang)
    status = f" — {decided['status']}" if decided else ""
    lines = [f"### {name} ({lang}){status}", ""]
    if decided and decided["stopped_by"]:
        lines += [
            f"The pilot stops in {name}: keep_always fields not produced: "
            + ", ".join(decided["stopped_by"])
            + ".",
            "",
        ]
    chunks = data["chunks"]
    lines += [
        f"Chunks scored: {chunks['core']} for items and attributes, {chunks['links']} for links.",
        "",
        "| Field | Number | Estimate | 95 % interval | Units | Outcome |",
        "|---|---|---|---|---|---|",
    ]
    for field, numbers in FIELD_NUMBERS.items():
        entry = decided["fields"][field] if decided else None
        shown = list(entry["numbers"]) if entry else list(numbers)
        for number in shown:
            f = data["figures"].get(number, {})
            outcome = entry["numbers"][number] if entry else "–"
            if entry and entry.get("collapsed"):
                outcome += " (collapsed to functional against other)"
            lines.append(
                f"| {field} | {number} | {_n(f.get('estimate'))} | {_interval(f)} "
                f"| {f.get('units', 0)} | {outcome} |"
            )
    if decided:
        lines += [
            "",
            "Field outcomes: "
            + ", ".join(f"{k} {v['outcome']}" for k, v in decided["fields"].items())
            + ".",
        ]
    rep = data["reported"]
    lines += ["", "Reported only (not used for the decision):", ""]
    for key, value in rep.items():
        if key == "improve_kappa_per_value":
            text = ", ".join(f"{k} {_n(v)}" for k, v in value.items()) or "–"
        elif key == "actor_type_kappa_per_class":
            text = (
                ", ".join(
                    f"{k} {_n(v['estimate'])} ({v['units']} units"
                    + (", underpowered)" if v["underpowered"] else ")")
                    for k, v in value.items()
                )
                or "–"
            )
        else:
            text = _n(value)
        lines.append(f"- {key}: {text}")
    prev = data["link_prevalence"]
    refs = data["references"]
    lines += [
        "",
        f"Link prevalence, from the {prev['chunks']} random chunks only "
        "(never from the enriched sub-sample):",
        "",
        "| Reference | " + " | ".join(prev[refs[0]]) + " |",
        "|---|" + "---|" * len(prev[refs[0]]),
    ]
    lines += [f"| {r} | " + " | ".join(str(v) for v in prev[r].values()) + " |" for r in refs]
    invalid = data["invalid"]
    lines += [
        "",
        "Invalid answers (set to empty and counted): "
        + (
            "; ".join(f"{r}: " + ", ".join(f"{k} {v}" for k, v in c.items()) for r, c in invalid.items())
            or "none"
        )
        + ".",
    ]
    lines += [
        "",
        "Excluded chunks per pass:",
        "",
        "| Reference | Pass 1 | Pass 2 | Pass 3 |",
        "|---|---|---|---|",
    ]
    lines += [
        f"| {r} | {len(e['1'])} | {len(e['2'])} | {len(e['3'])} |" for r, e in data["excluded"].items()
    ]
    return lines + [""]


def render(settings) -> dict[str, Any]:
    steps = [s for s in STEPS if (analysis_dir(settings, s) / "agreement.json").exists()]
    if not steps:
        raise ValidationFailed("no agreement files; run `jtbd v3 agree --step pilot` first")
    benchmark = settings.v3.get("benchmark")
    lines = [
        f"# Agreement report: {benchmark}",
        "",
        "Agreement between two non-Claude reference models on the owner-approved guideline v3 package; "
        "not a comparison against human ground truth. German and English are decided separately.",
        "",
    ]
    for step in steps:
        agreement = read_json(analysis_dir(settings, step) / "agreement.json")
        decision_path = analysis_dir(settings, step) / "decision.json"
        decision = read_json(decision_path) if decision_path.exists() else None
        boot = agreement.get("bootstrap", {})
        lines += [
            f"## Step: {step}",
            "",
            f"Computed {agreement['computed_at']}; intervals from "
            f"{boot.get('resamples')} bootstrap resamples over "
            f"chunks, seed {boot.get('seed')}. "
            + ("Decided." if decision else "Not decided yet (`jtbd v3 decide`)."),
            "",
            "| Run | Model | Split | Cost EUR | Excluded chunks |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| {r['run_id']} | {r['model_id']} | {r['split']} "
            f"| {r['cost_eur']:.2f} | {r['excluded_chunks']} |"
            for r in agreement["runs"]
        ]
        lines += ["", f"Total cost: EUR {sum(r['cost_eur'] for r in agreement['runs']):.2f}.", ""]
        for lang, data in agreement["languages"].items():
            lines += _language(lang, data, decision["languages"].get(lang) if decision else None)
    path = Path(passes.bench_dir(settings)) / "report.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return {"report": str(path), "steps": steps}
