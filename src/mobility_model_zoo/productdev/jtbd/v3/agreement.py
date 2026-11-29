"""Agreement of two references on pilot-v3, per field and language (feature 025, T024, research R5/R6).

The definitions are those of `pilot_thresholds.definitions` in the owner-approved brief:

- items are matched one to one at token IoU >= 0.5, the highest IoU first (`tokens`); the F1 at any
  overlap is reported beside it;
- core attributes: Cohen's kappa on matched items, evidence_type with linear weights; job_kind only on
  pairs both call job (and collapsed to functional against other, for the `on_fail` rule);
- mode and improve: Krippendorff's alpha with the MASI distance, both empty counting as agreement;
- executor_role and situation: a filled-or-empty kappa and a token F1 of the pointed strings;
- links: F1 on pairs of matched items (same ends, direction and relation), end to end beside it;
- units: items or links that at least one reference filled; intervals: bootstrap over chunks.

Items and attributes are scored on the core sample (random pilot, or the holdout); links on the core
plus the enriched sub-sample; link prevalence on the core only. A chunk without output from one
reference is excluded; a chunk where pass 2 (or 3) failed for one reference is left out of the pass-2
fields (or the links) and counted.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

import yaml

from mobility_model_zoo.productdev.jtbd.corpus.store import load_chunks
from mobility_model_zoo.productdev.jtbd.errors import ValidationFailed
from mobility_model_zoo.productdev.jtbd.jsonio import read_json, write_json
from mobility_model_zoo.productdev.jtbd.metrics import bootstrap_ci, f1_stat, kappa
from mobility_model_zoo.productdev.jtbd.v3 import passes
from mobility_model_zoo.productdev.jtbd.v3 import schema as v3
from mobility_model_zoo.productdev.jtbd.v3.tokens import iou, token_set, tokenize

MATCH_IOU = 0.5
BOOL = [True, False]
PASS2_FIELDS = ("job_kind", "mode", "improve", "states_solution", "executor_role", "situation")
STEPS = ("pilot", "extension", "holdout")
# Sample keys (as in samples.json) scored at each step: (items and attributes, links).
STEP_SAMPLES = {
    "pilot": (("pilot",), ("pilot", "enriched")),
    "extension": (
        ("pilot", "pilot_extension"),
        ("pilot", "pilot_extension", "enriched", "enriched_extension"),
    ),
    "holdout": (("holdout",), ("holdout",)),
}
WORDING = (
    "agreement between two non-Claude reference models; not a comparison against human ground truth"
)


# ---- samples ------------------------------------------------------------------------------
def _union(samples: dict[str, list[str]], keys: tuple[str, ...]) -> list[str]:
    out: list[str] = []
    for key in keys:
        out += [c for c in samples.get(key, []) if c not in out]
    return out


def step_samples(samples: dict[str, list[str]], step: str) -> dict[str, list[str]]:
    """Chunk ids of one language scored at `step`: `core` for items, `links` for links."""
    if step not in STEP_SAMPLES:
        raise ValidationFailed(f"unknown step {step!r}; use one of {', '.join(STEPS)}")
    core_keys, link_keys = STEP_SAMPLES[step]
    return {"core": _union(samples, core_keys), "links": _union(samples, link_keys)}


# ---- statistics ---------------------------------------------------------------------------
def masi(a: frozenset, b: frozenset) -> float:
    """MASI distance (Passonneau 2006); two empty sets agree."""
    if not a and not b:
        return 0.0
    inter = a & b
    jaccard = len(inter) / len(a | b)
    if a == b:
        m = 1.0
    elif a <= b or b <= a:
        m = 2 / 3
    elif inter:
        m = 1 / 3
    else:
        m = 0.0
    return 1.0 - jaccard * m


def masi_alpha(pairs: list[tuple[frozenset, frozenset]]) -> float:
    """Krippendorff's alpha for two coders with the MASI distance and no missing values."""
    if not pairs:
        return math.nan
    observed = sum(masi(a, b) for a, b in pairs) / len(pairs)
    counts = Counter(v for pair in pairs for v in pair)
    kinds = list(counts)
    total = 0.0
    for i, s in enumerate(kinds):
        for t in kinds[i + 1 :]:
            total += counts[s] * counts[t] * masi(s, t)
    n = 2 * len(pairs)
    expected = total / (n * (n - 1) / 2)
    if expected == 0:
        return 1.0 if observed == 0 else math.nan
    return 1.0 - observed / expected


def gwet_ac1(pairs: list[tuple[Any, Any]], categories: list) -> float:
    """Gwet's AC1 for two raters over a fixed list of categories."""
    if not pairs or len(categories) < 2:
        return math.nan
    n = len(pairs)
    p_a = sum(a == b for a, b in pairs) / n
    pis = [(sum(a == k for a, _ in pairs) + sum(b == k for _, b in pairs)) / (2 * n) for k in categories]
    p_e = sum(p * (1 - p) for p in pis) / (len(categories) - 1)
    return (p_a - p_e) / (1 - p_e) if p_e < 1 else math.nan


def _tokens(s: str) -> list[str]:
    return [s[a:b] for a, b in tokenize(s)]


def token_f1(x: str, y: str) -> float:
    """F1 of the white-space tokens of two pointed strings (multisets)."""
    tx, ty = Counter(_tokens(x)), Counter(_tokens(y))
    size = sum(tx.values()) + sum(ty.values())
    return 2 * sum((tx & ty).values()) / size if size else math.nan


def _mean(values: list[float]) -> float:
    values = [v for v in values if not math.isnan(v)]
    return sum(values) / len(values) if values else math.nan


def _kappa_of(labels: list | None = None, weights: str | None = None) -> Callable[[list], float]:
    return lambda ps: kappa([a for a, _ in ps], [b for _, b in ps], labels, weights)


def _r(x: float | None) -> float | None:
    return None if x is None or math.isnan(x) else round(float(x), 6)


# ---- matching -----------------------------------------------------------------------------
def match(
    text: str, items_a: list[dict], items_b: list[dict], any_overlap: bool = False
) -> dict[int, int]:
    """One-to-one matching of item indices a -> b on token IoU, the highest IoU first.

    Items whose quote was not located (no offsets) stay unmatched.
    """
    toks = tokenize(text)

    def sets(items):
        return [
            token_set(toks, (it["start"], it["end"])) if it.get("start") is not None else None
            for it in items
        ]

    sa, sb = sets(items_a), sets(items_b)
    candidates = []
    for i, x in enumerate(sa):
        for j, y in enumerate(sb):
            if x is None or y is None:
                continue
            value = iou(x, y)
            if (value > 0) if any_overlap else (value >= MATCH_IOU):
                candidates.append((-value, i, j))
    pairs: dict[int, int] = {}
    used_b: set[int] = set()
    for _, i, j in sorted(candidates):
        if i not in pairs and j not in used_b:
            pairs[i] = j
            used_b.add(j)
    return pairs


def _link_sets(out_a, out_b, pairs):
    """Per relation field: (links of A in B's indices, links of B, A's unmatched-end count, B's)."""
    matched_b = set(pairs.values())
    result = {}
    for field in v3.RELATION_FIELDS:
        a_in, a_out, b_in, b_out = set(), 0, set(), 0
        for link in out_a["links"]:
            if v3.RELATION_FIELD[link["relation"]] != field:
                continue
            if link["from"] in pairs and link["to"] in pairs:
                a_in.add((pairs[link["from"]], pairs[link["to"]], link["relation"]))
            else:
                a_out += 1
        for link in out_b["links"]:
            if v3.RELATION_FIELD[link["relation"]] != field:
                continue
            if link["from"] in matched_b and link["to"] in matched_b:
                b_in.add((link["from"], link["to"], link["relation"]))
            else:
                b_out += 1
        result[field] = (a_in, b_in, a_out, b_out)
    return result


# ---- one language -------------------------------------------------------------------------
def score_language(
    texts: dict[str, str],
    outputs: dict[str, dict[str, dict]],
    sets: dict[str, list[str]],
    *,
    resamples: int,
    seed: int,
) -> dict[str, Any]:
    """All figures of one language. `outputs` maps two reference names to {chunk_id: parsed output}."""
    if len(outputs) != 2:
        raise ValidationFailed(f"agreement needs exactly two references, got {sorted(outputs)}")
    ra, rb = sorted(outputs)
    out_a, out_b = outputs[ra], outputs[rb]
    universe = _union(sets, ("core", "links"))
    excluded = {
        ref: {
            "1": sorted(c for c in universe if c not in outputs[ref]),
            "2": sorted(c for c in universe if "2" in outputs[ref].get(c, {}).get("failed_passes", [])),
            "3": sorted(c for c in universe if "3" in outputs[ref].get(c, {}).get("failed_passes", [])),
        }
        for ref in (ra, rb)
    }
    core = [c for c in sets["core"] if c in out_a and c in out_b]
    link_chunks = [c for c in sets["links"] if c in out_a and c in out_b]

    def ok(cid: str, pass_no: str) -> bool:
        return pass_no not in out_a[cid].get("failed_passes", []) and pass_no not in out_b[cid].get(
            "failed_passes", []
        )

    figures: dict[str, dict[str, Any]] = {}

    def add(name, chunks, payloads, stat, units):
        present = {c for c, _ in payloads}
        all_units = payloads + [(c, None) for c in chunks if c not in present]

        def fn(ps):
            return stat([p for p in ps if p is not None])

        low, high = (
            bootstrap_ci(all_units, fn, resamples, seed) if resamples > 0 else (math.nan, math.nan)
        )
        figures[name] = {
            "estimate": _r(fn([p for _, p in all_units])),
            "ci_low": _r(low),
            "ci_high": _r(high),
            "units": units,
            "n": len(payloads),
        }

    # relevance and item matching
    relevance = [(c, (bool(out_a[c]["relevant"]), bool(out_b[c]["relevant"]))) for c in core]
    add("relevance_kappa", core, relevance, _kappa_of(BOOL), len(core))
    matches = {c: match(texts[c], out_a[c]["items"], out_b[c]["items"]) for c in link_chunks}

    def counts(c, pairs):
        tp = len(pairs)
        return (tp, len(out_a[c]["items"]) - tp, len(out_b[c]["items"]) - tp)

    item_counts = [(c, counts(c, matches[c])) for c in core]
    add("item_matching_f1", core, item_counts, f1_stat, sum(sum(p) for _, p in item_counts))
    any_counts = [
        (c, counts(c, match(texts[c], out_a[c]["items"], out_b[c]["items"], True))) for c in core
    ]

    # attributes on matched items
    pairs = [
        (c, out_a[c]["items"][i], out_b[c]["items"][j], ok(c, "2"))
        for c in core
        for i, j in sorted(matches[c].items())
    ]
    p2 = [(c, x, y) for c, x, y, good in pairs if good]

    def cat(field, labels, weights=None, rows=None):
        rows = [(c, (x[field], y[field])) for c, x, y, *_ in (rows if rows is not None else pairs)]
        add(
            f"{field}_kappa" if not weights else f"{field}_weighted_kappa",
            core,
            rows,
            _kappa_of(labels, weights),
            len(rows),
        )

    cat("kind", list(v3.KINDS))
    cat("actor_type", list(v3.ACTOR_TYPES))
    cat("evidence_scope", list(v3.EVIDENCE_SCOPES))
    cat("evidence_type", list(v3.EVIDENCE_TYPES), "linear")
    cat("states_solution", BOOL, rows=p2)
    truth = [
        (
            c,
            (
                x["states_solution"] and y["states_solution"],
                x["states_solution"] and not y["states_solution"],
                y["states_solution"] and not x["states_solution"],
            ),
        )
        for c, x, y in p2
    ]
    truth = [(c, tuple(int(v) for v in t)) for c, t in truth]
    add("states_solution_true_f1", core, truth, f1_stat, sum(1 for _, t in truth if any(t)))
    jobs = [
        (c, x, y)
        for c, x, y in p2
        if x["kind"] == y["kind"] == "job" and x["job_kind"] and y["job_kind"]
    ]
    cat("job_kind", list(v3.JOB_KINDS), rows=jobs)

    def collapse(v):
        return "functional" if v == "functional" else "other"

    collapsed = [(c, (collapse(x["job_kind"]), collapse(y["job_kind"]))) for c, x, y in jobs]
    add("job_kind_collapsed_kappa", core, collapsed, _kappa_of(["functional", "other"]), len(collapsed))
    for field in ("mode", "improve"):
        rows = [(c, (frozenset(x[field]), frozenset(y[field]))) for c, x, y in p2]
        add(f"{field}_masi_alpha", core, rows, masi_alpha, sum(1 for _, (a, b) in rows if a or b))
    for field in ("executor_role", "situation"):
        texts_ab = [(c, ((x[field] or {}).get("text"), (y[field] or {}).get("text"))) for c, x, y in p2]
        filled = [(c, (a is not None, b is not None)) for c, (a, b) in texts_ab]
        units = sum(1 for _, (a, b) in filled if a or b)
        add(f"{field}_filled_kappa", core, filled, _kappa_of(BOOL), units)
        both = [(c, token_f1(a, b)) for c, (a, b) in texts_ab if a is not None and b is not None]
        add(f"{field}_token_f1", core, both, _mean, units)

    # links on matched pairs, on chunks where pass 3 ran for both
    link_ok = [c for c in link_chunks if ok(c, "3")]
    by_chunk = {c: _link_sets(out_a[c], out_b[c], matches[c]) for c in link_ok}
    end_to_end = {}
    for field in v3.RELATION_FIELDS:
        rows, e2e = [], []
        for c in link_ok:
            a_in, b_in, a_out, b_out = by_chunk[c][field]
            tp = len(a_in & b_in)
            rows.append((c, (tp, len(a_in - b_in), len(b_in - a_in))))
            e2e.append((tp, len(a_in - b_in) + a_out, len(b_in - a_in) + b_out))
        add(f"{field}_f1", link_ok, rows, f1_stat, sum(sum(p) for _, p in rows))
        end_to_end[f"{field}_f1_end_to_end"] = _r(f1_stat(e2e))
    relations = []
    for c in link_ok:
        a_in, b_in, _, _ = by_chunk[c]["order"]
        b_ends = {(f, t): rel for f, t, rel in sorted(b_in)}
        relations += [(rel, b_ends[(f, t)]) for f, t, rel in sorted(a_in) if (f, t) in b_ends]

    # reported only
    rel_pairs = [p for _, p in relevance]
    used = sorted({v for _, x, y in p2 for v in (*x["improve"], *y["improve"])})
    per_value = {
        v: _r(kappa([v in x["improve"] for _, x, _ in p2], [v in y["improve"] for _, _, y in p2], BOOL))
        for v in used
    }
    classes = [
        k for k in v3.ACTOR_TYPES if any(k in (x["actor_type"], y["actor_type"]) for _, x, y, _ in pairs)
    ]
    per_class = {}
    for k in classes:
        a = [x["actor_type"] == k for _, x, _, _ in pairs]
        b = [y["actor_type"] == k for _, _, y, _ in pairs]
        units = sum(1 for p, q in zip(a, b, strict=True) if p or q)
        per_class[k] = {"estimate": _r(kappa(a, b, BOOL)), "units": units, "underpowered": units < 30}
    reported = {
        "relevance_raw_agreement": _r(sum(a == b for a, b in rel_pairs) / len(rel_pairs))
        if rel_pairs
        else None,
        "relevance_ac1": _r(gwet_ac1(rel_pairs, BOOL)),
        "evidence_scope_ac1": _r(
            gwet_ac1(
                [(x["evidence_scope"], y["evidence_scope"]) for _, x, y, _ in pairs],
                list(v3.EVIDENCE_SCOPES),
            )
        ),
        "item_matching_f1_any_overlap": _r(f1_stat([p for _, p in any_counts])),
        **end_to_end,
        "order_relation_kappa": _r(
            kappa([a for a, _ in relations], [b for _, b in relations], ["before", "during"])
        ),
        "improve_kappa_per_value": per_value,
        "actor_type_kappa_per_class": per_class,
    }

    prevalence: dict[str, Any] = {"chunks": len(core)}
    for ref, out in ((ra, out_a), (rb, out_b)):
        tally = Counter(v3.RELATION_FIELD[link["relation"]] for c in core for link in out[c]["links"])
        prevalence[ref] = {f: tally.get(f, 0) for f in v3.RELATION_FIELDS}
    invalid = {}
    for ref, out in ((ra, out_a), (rb, out_b)):
        tally = Counter()
        for c in universe:
            tally.update(out.get(c, {}).get("invalid", {}))
        if any(tally.values()):
            invalid[ref] = {k: v for k, v in sorted(tally.items()) if v}

    return {
        "references": [ra, rb],
        "chunks": {"core": len(core), "links": len(link_chunks)},
        "figures": figures,
        "reported": reported,
        "link_prevalence": prevalence,
        "invalid": invalid,
        "excluded": excluded,
    }


# ---- from a config ------------------------------------------------------------------------
def reference_outputs(settings) -> tuple[dict[str, dict[str, dict]], list[dict[str, Any]]]:
    """Parsed outputs of the complete reference runs on the current package, merged per model.

    Pilot and enriched chunks may come from separate runs of one model; for a chunk labeled twice, the
    later run wins. After a revision the package hash changes, so only runs on the new package count.
    """
    package_sha = passes.run_hashes(settings)["package_manifest_sha256"]
    outputs: dict[str, dict[str, tuple[str, dict]]] = {}
    runs = []
    for directory in sorted(settings.runs_dir.glob("run-*")):
        manifest_path = directory / "manifest.json"
        if not manifest_path.exists():
            continue
        manifest = read_json(manifest_path)
        if manifest.get("role") != "reference" or manifest.get("status") != "complete":
            continue
        if manifest.get("settings", {}).get("package_manifest_sha256") != package_sha:
            continue
        model = manifest["model_id"]
        runs.append(
            {
                "run_id": manifest["run_id"],
                "model_id": model,
                "split": manifest["split"],
                "cost_eur": manifest.get("cost_eur", 0.0),
                "excluded_chunks": len(manifest.get("excluded_chunks", [])),
            }
        )
        started = str(manifest.get("started_at", ""))
        for path in sorted((directory / "parsed").glob("*.json")):
            current = outputs.setdefault(model, {}).get(path.stem)
            if current is None or current[0] <= started:
                outputs[model][path.stem] = (started, read_json(path))
    if len(outputs) != 2:
        raise ValidationFailed(
            "agreement needs complete reference runs of exactly two models on the current package, "
            f"found {sorted(outputs) or 'none'}"
        )
    return {m: {c: data for c, (_, data) in chunks.items()} for m, chunks in outputs.items()}, runs


def analysis_dir(settings, step: str):
    return settings.data_dir / "analysis" / step


def criteria(settings) -> dict[str, Any]:
    return yaml.safe_load(settings.v3["criteria"].read_text(encoding="utf-8"))


def run_agreement(settings, step: str) -> dict[str, Any]:
    """`jtbd v3 agree --step`: score both references per language.

    Writes `analysis/<step>/agreement.json`.
    """
    if step not in STEPS:
        raise ValidationFailed(f"unknown step {step!r}; use one of {', '.join(STEPS)}")
    from mobility_model_zoo.productdev.jtbd.v3 import bench

    bench.before_agree(settings, step)
    samples_path = passes.bench_dir(settings) / "samples.json"
    if not samples_path.exists():
        raise ValidationFailed(f"no {samples_path}; run `jtbd v3 sample` first")
    samples = read_json(samples_path)
    outputs, runs = reference_outputs(settings)
    texts = {c.chunk_id: c.text for c in load_chunks(settings)}
    boot = criteria(settings).get("bootstrap", {})
    languages = {}
    for language in settings.v3["languages"]:
        sets = step_samples(samples.get(language, {}), step)
        missing = [c for c in _union(sets, ("core", "links")) if c not in texts]
        if missing:
            raise ValidationFailed(
                f"{len(missing)} sampled chunks are not in the pool, e.g. {missing[0]}"
            )
        languages[language] = score_language(
            texts,
            outputs,
            sets,
            resamples=int(boot.get("resamples", 2000)),
            seed=int(boot.get("seed", 0)),
        )
    result = {
        "benchmark": settings.v3.get("benchmark"),
        "step": step,
        "computed_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "bootstrap": boot,
        "runs": runs,
        "languages": languages,
        "wording": WORDING,
    }
    write_json(analysis_dir(settings, step) / "agreement.json", result)
    bench.after_agree(settings, step, runs)
    return {
        "step": step,
        "path": str(analysis_dir(settings, step) / "agreement.json"),
        "languages": {k: v["chunks"] for k, v in languages.items()},
    }
