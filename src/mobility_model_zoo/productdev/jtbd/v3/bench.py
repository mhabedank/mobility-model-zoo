"""Benchmark manifest and state machine of pilot-v3 (feature 025, T033).

Contract: specs/025-pilot-v3-benchmark/contracts/benchmark-manifest-v3.md.

States (data-model.md):

    draft -freeze-criteria-> criteria_frozen -agree pilot-> pilot_labeled
    pilot_labeled -decide-> decided | revise | pilot_labeled (an extension is pending)
    revise -revise (once)-> revise -decide holdout-> decided
    decided -> full_labeling -> frozen   (US4)

A transition the table does not allow is refused with exit 1; a frozen input that changed gives exit 3.
The manifest lives at `<benchmarks>/<v3.benchmark>/manifest.json`. A v3 config never uses the v1 freeze,
so no v1 manifest can take that path.
"""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from mobility_model_zoo.productdev.jtbd import guideline_package
from mobility_model_zoo.productdev.jtbd.corpus.store import load_chunks
from mobility_model_zoo.productdev.jtbd.errors import FrozenHashMismatch, ValidationFailed
from mobility_model_zoo.productdev.jtbd.freeze import sha256_bytes, sha256_canonical, sha256_text
from mobility_model_zoo.productdev.jtbd.jsonio import read_json, write_json
from mobility_model_zoo.productdev.jtbd.v3 import passes

STATES = ("draft", "criteria_frozen", "pilot_labeled", "decided", "revise", "full_labeling", "frozen")
TRANSITIONS = {
    ("draft", "criteria_frozen"),
    ("criteria_frozen", "pilot_labeled"),
    ("pilot_labeled", "pilot_labeled"),
    ("pilot_labeled", "decided"),
    ("pilot_labeled", "revise"),
    ("revise", "revise"),
    ("revise", "decided"),
    ("decided", "full_labeling"),
    ("full_labeling", "frozen"),
}
FROZEN_KEYS = (
    "chunks",
    "samples_sha256",
    "package",
    "labeler_schema_sha256",
    "instructions_sha256",
    "criteria_sha256",
    "budget_sha256",
)
REVISABLE = ("package", "instructions_sha256")
CRITERIA_EXTRA = ("bootstrap", "role_words")
# Splits a v3 label run may use, and the states that allow them.
SPLIT_STATES = {
    "pilot": ("criteria_frozen", "pilot_labeled"),
    "enriched": ("criteria_frozen", "pilot_labeled"),
    "holdout": ("revise",),
    "full": ("full_labeling",),
}


def _now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def manifest_path(settings) -> Path:
    return passes.bench_dir(settings) / "manifest.json"


def load_manifest(settings) -> dict[str, Any] | None:
    path = manifest_path(settings)
    return read_json(path) if path.exists() else None


def save_manifest(settings, manifest: dict[str, Any]) -> None:
    write_json(manifest_path(settings), manifest)


def state(settings) -> str:
    manifest = load_manifest(settings)
    return manifest["state"] if manifest else "draft"


def _event(manifest: dict[str, Any], event: str) -> None:
    manifest.setdefault("events", []).append({"at": _now(), "state": manifest["state"], "event": event})


def transition(manifest: dict[str, Any], to: str, event: str) -> None:
    current = manifest.get("state", "draft")
    if (current, to) not in TRANSITIONS:
        raise ValidationFailed(f"the benchmark cannot go from {current} to {to}")
    manifest["state"] = to
    _event(manifest, event)


def record_draft(settings, event: str) -> None:
    manifest = load_manifest(settings) or {"benchmark": settings.v3.get("benchmark"), "state": "draft"}
    _event(manifest, event)
    save_manifest(settings, manifest)


# ---- hashes ---------------------------------------------------------------------------------------
def current_hashes(settings) -> dict[str, Any]:
    package = settings.v3["package"]
    approval_path = package / "approval.json"
    approval = read_json(approval_path) if approval_path.exists() else {}
    run = passes.run_hashes(settings)
    samples = passes.bench_dir(settings) / "samples.json"
    languages = set(settings.v3["languages"])
    return {
        "chunks": {
            c.chunk_id: {"text_sha256": sha256_text(c.text), "language": c.language}
            for c in load_chunks(settings)
            if c.language in languages
        },
        "samples_sha256": sha256_canonical(samples) if samples.exists() else None,
        "package": {
            "manifest_sha256": run["package_manifest_sha256"],
            "approval_sha256": sha256_bytes(approval_path.read_bytes())
            if approval_path.exists()
            else None,
            "approved_by": approval.get("approved_by"),
            "approved_at": approval.get("approved_at"),
        },
        "labeler_schema_sha256": run["labeler_schema_sha256"],
        "instructions_sha256": run["instructions_sha256"],
        "criteria_sha256": sha256_canonical(Path(settings.v3["criteria"])),
        "budget_sha256": sha256_canonical(Path(settings.paths["budget"])),
    }


def changed_keys(settings, manifest: dict[str, Any]) -> list[str]:
    current = current_hashes(settings)
    return [k for k in FROZEN_KEYS if manifest.get(k) != current[k]]


def verify(settings, manifest: dict[str, Any] | None = None) -> dict[str, Any]:
    """Exit 3 when a frozen input changed since the freeze (or since the revision)."""
    manifest = manifest or load_manifest(settings)
    if manifest is None or manifest["state"] == "draft":
        raise ValidationFailed("the benchmark is not frozen; run `jtbd v3 freeze-criteria` first")
    changed = changed_keys(settings, manifest)
    if changed:
        raise FrozenHashMismatch(f"frozen inputs changed since the freeze: {', '.join(changed)}")
    return manifest


# ---- freeze-criteria ------------------------------------------------------------------------------
def check_criteria(settings) -> dict[str, Any]:
    """The criteria are the brief's `pilot_thresholds` verbatim, plus `bootstrap` and `role_words`."""
    criteria = yaml.safe_load(Path(settings.v3["criteria"]).read_text(encoding="utf-8"))
    brief = yaml.safe_load(Path(settings.v3["brief"]).read_text(encoding="utf-8"))
    extra = sorted(set(criteria) - {"pilot_thresholds", *CRITERIA_EXTRA})
    if extra:
        raise ValidationFailed(f"the criteria file has keys the brief does not: {extra}")
    if criteria.get("pilot_thresholds") != brief.get("pilot_thresholds"):
        raise ValidationFailed("the criteria file's pilot_thresholds differ from the approved brief")
    roles = criteria.get("role_words") or {}
    empty = [lang for lang in settings.v3["languages"] if not roles.get(lang)]
    if empty:
        raise ValidationFailed(
            f"role_words are empty for {empty}; propose them and get the owner's approval"
        )
    if not settings.test_fixture and not guideline_package._names_a_person(
        str(roles.get("approval") or "")
    ):
        raise ValidationFailed(
            "role_words need the owner's approval (`role_words.approval`, owner gate T035)"
        )
    return criteria


def check_separation(settings) -> dict[str, Any]:
    """`jtbd v3 separation`: the pool against every training dataset in `v3.training`."""
    from mobility_model_zoo.productdev.jtbd.config import load_settings
    from mobility_model_zoo.productdev.jtbd.corpus.separation import check_benchmark_against_training

    configs = settings.v3.get("training") or []
    if not configs and not settings.test_fixture:
        raise ValidationFailed(
            "no training datasets listed in `v3.training`; the reverse check needs them"
        )
    hits = check_benchmark_against_training(settings, [load_settings(p) for p in configs])
    if hits:
        shown = "; ".join(
            f"{h['snapshot_id']} vs {h['training']} ({', '.join(h['rules'])})" for h in hits[:5]
        )
        raise ValidationFailed(
            f"{len(hits)} benchmark snapshots share a source with training data: {shown}"
        )
    return {"training": [str(p) for p in configs], "hits": 0}


def freeze_criteria(settings) -> dict[str, Any]:
    """`jtbd v3 freeze-criteria`: draft -> criteria_frozen, before the first label (Principle IV)."""
    from mobility_model_zoo.productdev.jtbd.v3.sample import samples_path, validate

    manifest = load_manifest(settings) or {"benchmark": settings.v3.get("benchmark"), "state": "draft"}
    if manifest["state"] != "draft":
        raise ValidationFailed(f"the criteria are already frozen (state {manifest['state']})")
    if not samples_path(settings).exists():
        raise ValidationFailed("no samples.json; run `jtbd v3 sample` first")
    samples = read_json(samples_path(settings))
    validate(samples, settings.v3["languages"])
    pool = {c.chunk_id for c in load_chunks(settings)}
    unknown = sorted(
        c
        for lang in settings.v3["languages"]
        for name, ids in samples[lang].items()
        if isinstance(ids, list)
        for c in ids
        if c not in pool
    )
    if unknown:
        raise ValidationFailed(f"samples name chunks outside the pool: {unknown[:5]}")
    guideline_package.require_for_run(settings.paths["guideline"], settings.paths["examples"])
    check_criteria(settings)
    separation = check_separation(settings)
    manifest.update(
        frozen_at=_now(),
        **current_hashes(settings),
        separation=separation,
        runs={},
        outcomes={},
        absent_fields={},
        stopped={lang: None for lang in settings.v3["languages"]},
        revisions=[],
    )
    transition(manifest, "criteria_frozen", "criteria, samples, package, schemas and budget frozen")
    save_manifest(settings, manifest)
    return {"manifest": str(manifest_path(settings)), "state": manifest["state"]}


def record_extension(settings, added: dict[str, int]) -> None:
    """After `extend-enriched`: the new samples hash is recorded (allowed once, before decide)."""
    manifest = load_manifest(settings)
    if manifest is None:
        return
    if manifest["state"] != "draft":
        others = [k for k in changed_keys(settings, manifest) if k != "samples_sha256"]
        if others:
            raise FrozenHashMismatch(f"frozen inputs changed since the freeze: {', '.join(others)}")
        manifest["samples_sha256"] = current_hashes(settings)["samples_sha256"]
    _event(manifest, f"enriched sample extended once: {added}")
    save_manifest(settings, manifest)


# ---- labeling gate --------------------------------------------------------------------------------
def labeling_gate(settings, split: str) -> dict[str, Any]:
    """Frozen check and sample lock of `jtbd label` with a v3 config.

    Returns what the runner needs from a freeze: the hash that names the run.
    """
    manifest = verify(settings)
    if split not in SPLIT_STATES:
        raise ValidationFailed(
            f"a v3 benchmark labels the splits {', '.join(SPLIT_STATES)}, not {split!r}"
        )
    if manifest["state"] not in SPLIT_STATES[split]:
        raise ValidationFailed(
            f"the {split} chunks are locked in state {manifest['state']} "
            f"(allowed in {', '.join(SPLIT_STATES[split])})"
        )
    if split == "holdout" and not manifest.get("revisions"):
        raise ValidationFailed("the holdout is labeled only after the revision (`jtbd v3 revise`)")
    return {
        "hashes": {
            "guideline": manifest["package"]["manifest_sha256"],
            "criteria": manifest["criteria_sha256"],
        },
        "state": manifest["state"],
    }


# ---- agree, decide, revise ------------------------------------------------------------------------
AGREE_STATES = {
    "pilot": ("criteria_frozen", "pilot_labeled"),
    "extension": ("pilot_labeled",),
    "holdout": ("revise",),
}


def before_agree(settings, step: str) -> dict[str, Any]:
    manifest = verify(settings)
    if manifest["state"] not in AGREE_STATES[step]:
        raise ValidationFailed(f"`agree --step {step}` is not allowed in state {manifest['state']}")
    if step == "holdout" and not manifest.get("revisions"):
        raise ValidationFailed("the holdout is scored only after the revision")
    if step == "extension":
        samples = read_json(passes.bench_dir(settings) / "samples.json")
        if not samples.get("extended"):
            raise ValidationFailed("run `jtbd v3 extend-enriched` before `agree --step extension`")
    return manifest


def after_agree(settings, step: str, runs: list[dict[str, Any]]) -> None:
    manifest = load_manifest(settings)
    by_model: dict[str, list[str]] = {}
    for r in runs:
        by_model.setdefault(r["model_id"], []).append(r["run_id"])
    manifest.setdefault("runs", {})[step] = {m: sorted(ids) for m, ids in sorted(by_model.items())}
    if manifest["state"] == "criteria_frozen":
        transition(manifest, "pilot_labeled", "both references labeled the pilot")
    else:
        _event(manifest, f"agreement computed for step {step}")
    save_manifest(settings, manifest)


DECIDE_STATES = {"pilot": ("pilot_labeled",), "extension": ("pilot_labeled",), "holdout": ("revise",)}
# Fields whose earlier outcome a later step decides again.
REDECIDED = {"extension": ("extend", "underpowered"), "holdout": ("revise",)}


def after_decide(settings, step: str, decided: dict[str, Any], keep_always: list[str]) -> dict[str, Any]:
    """Merge the step's outcomes into the manifest and move the state."""
    from mobility_model_zoo.productdev.jtbd.v3 import decision as dc

    manifest = verify(settings)
    if manifest["state"] not in DECIDE_STATES[step]:
        raise ValidationFailed(f"`decide --step {step}` is not allowed in state {manifest['state']}")
    if step == "holdout" and not manifest.get("revisions"):
        raise ValidationFailed("the holdout is decided only after the revision")
    outcomes = manifest.setdefault("outcomes", {})
    for lang, result in decided.items():
        new = {f: e["outcome"] for f, e in result["fields"].items()}
        old = outcomes.get(lang)
        if step == "pilot" or not old:
            outcomes[lang] = new
        else:
            outcomes[lang] = {f: (new[f] if old.get(f) in REDECIDED[step] else old[f]) for f in old}
    stopped = manifest.setdefault("stopped", {})
    for lang, fields in outcomes.items():
        hit = [f for f in keep_always if fields.get(f) in dc.ABSENT]
        stopped[lang] = stopped.get(lang) or (hit[0] if hit else None)
    manifest["absent_fields"] = {
        lang: [f for f, o in fields.items() if o in dc.ABSENT] for lang, fields in outcomes.items()
    }
    live = {lang: fields for lang, fields in outcomes.items() if not stopped.get(lang)}
    pending = {o for fields in live.values() for o in fields.values()}
    if dc.REVISE in pending and step != "holdout" and not manifest.get("revisions"):
        transition(manifest, "revise", f"decide {step}: fields need the one revision")
    elif step == "pilot" and pending & {dc.EXTEND, dc.UNDERPOWERED}:
        transition(manifest, "pilot_labeled", "decide pilot: an extension is pending")
    else:
        transition(manifest, "decided", f"decide {step}")
    save_manifest(settings, manifest)
    return {"state": manifest["state"], "stopped": stopped, "absent_fields": manifest["absent_fields"]}


def revise(settings, rationale: str) -> dict[str, Any]:
    """`jtbd v3 revise --rationale`: record the one revision once the package is re-approved."""
    if not rationale or not rationale.strip():
        raise ValidationFailed("a revision needs a rationale")
    manifest = load_manifest(settings)
    if manifest is None or manifest["state"] != "revise":
        raise ValidationFailed(
            f"`revise` needs state revise, not {manifest['state'] if manifest else 'draft'}"
        )
    if manifest.get("revisions"):
        raise ValidationFailed("the one revision of this pilot is already recorded")
    guideline_package.require_for_run(settings.paths["guideline"], settings.paths["examples"])
    current = current_hashes(settings)
    others = [k for k in changed_keys(settings, manifest) if k not in REVISABLE]
    if others:
        raise FrozenHashMismatch(
            f"only the package may change for the revision; changed: {', '.join(others)}"
        )
    if current["package"]["manifest_sha256"] == manifest["package"]["manifest_sha256"]:
        raise ValidationFailed(
            "the package is unchanged; reassemble it from the revised brief and approve it"
        )
    fields = sorted(
        {
            f
            for fields in manifest.get("outcomes", {}).values()
            for f, o in fields.items()
            if o == "revise"
        }
    )
    manifest["revisions"] = [
        {
            "at": _now(),
            "rationale": rationale.strip(),
            "fields": fields,
            "package_manifest_sha256": current["package"]["manifest_sha256"],
            "previous_package": manifest["package"],
            "previous_instructions_sha256": manifest["instructions_sha256"],
        }
    ]
    manifest["package"] = current["package"]
    manifest["instructions_sha256"] = current["instructions_sha256"]
    transition(manifest, "revise", "revision recorded; the holdout is unlocked")
    save_manifest(settings, manifest)
    return {"state": manifest["state"], "fields": fields}
