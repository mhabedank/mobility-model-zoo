"""Seeded samples of pilot-v3 per language (feature 025, T031, research R10).

Per language, with `random.Random(f"{seed}:{language}")` over the sorted chunk ids of the pool:

- the random pilot and the holdout (locked until a revision), drawn first;
- the enriched link sub-sample, only from the remaining chunks in which code finds a word of the brief's
  closed `link_connectives` lists. An `actor_pair` word counts only together with at least two different
  role words of `criteria.role_words` (the approximation of the brief's condition, owner gate T035);
- `extend-enriched` extends the enriched sample once, to `enriched_max`, in the same draw order;
- the full benchmark is the rest of the pool.

The lists are used only to draw chunks: they never decide whether pass 3 runs or whether a link exists.
Link prevalence is estimated from the random pilot only (`v3.agreement`).
"""

from __future__ import annotations

import random
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml

from mobility_model_zoo.productdev.jtbd.corpus.store import load_chunks
from mobility_model_zoo.productdev.jtbd.errors import ValidationFailed
from mobility_model_zoo.productdev.jtbd.jsonio import read_json, write_json
from mobility_model_zoo.productdev.jtbd.v3 import passes

CONNECTIVE_FIELDS = ("means_end", "order", "actor_pair")
SETS = ("pilot", "holdout", "enriched", "enriched_extension", "full")


def _word_pattern(word: str) -> re.Pattern:
    """`um … zu`: both parts in one sentence; otherwise the whole word or phrase."""
    parts = [p.strip() for p in word.split("…") if p.strip()]
    body = r"(?!\w)[^.!?]*?(?<!\w)".join(r"\s+".join(map(re.escape, p.split())) for p in parts)
    return re.compile(rf"(?<!\w){body}(?!\w)", re.IGNORECASE)


def connective_patterns(brief: dict[str, Any]) -> list[tuple[str, str, re.Pattern]]:
    lists = brief["link_connectives"]
    return [
        (field, word, _word_pattern(word))
        for field in CONNECTIVE_FIELDS
        for word in lists.get(field, [])
    ]


def role_hits(text: str, role_words: list[str]) -> set[str]:
    """Distinct role words found, each as a word start (so inflected forms count: Paketboten).

    A listed word that starts with another listed word that was found is the same role
    (Paketbote, Paketboten), so one mention never counts as two roles.
    """
    found = {w.lower() for w in role_words if re.search(rf"(?<!\w){re.escape(w)}", text, re.IGNORECASE)}
    return {w for w in found if not any(w != o and w.startswith(o) for o in found)}


def find_connective(
    text: str, patterns: list[tuple[str, str, re.Pattern]], role_words: list[str]
) -> dict[str, str] | None:
    for field, word, pattern in patterns:
        if not pattern.search(text):
            continue
        if field == "actor_pair" and len(role_hits(text, role_words)) < 2:
            continue
        return {"field": field, "word": word}
    return None


def _inputs(settings):
    brief = yaml.safe_load(Path(settings.v3["brief"]).read_text(encoding="utf-8"))
    criteria = yaml.safe_load(Path(settings.v3["criteria"]).read_text(encoding="utf-8"))
    role_words = criteria.get("role_words") or {}
    return connective_patterns(brief), role_words


def shuffled(ids: list[str], seed: int, language: str) -> list[str]:
    order = sorted(ids)
    random.Random(f"{seed}:{language}").shuffle(order)
    return order


def draw_language(
    chunks: list, language: str, seed: int, sizes: dict[str, int], patterns, role_words: list[str]
) -> dict[str, Any]:
    """The sample of one language."""
    ids = sorted(c.chunk_id for c in chunks if c.language == language)
    texts = {c.chunk_id: c.text for c in chunks}
    need = sizes["pilot"] + sizes["holdout"]
    if len(ids) < need:
        raise ValidationFailed(
            f"{language}: the pool has {len(ids)} chunks, the pilot and holdout need {need}"
        )
    order = shuffled(ids, seed, language)
    pilot, holdout, rest = order[: sizes["pilot"]], order[sizes["pilot"] : need], order[need:]
    hits = {c: find_connective(texts[c], patterns, role_words) for c in rest}
    candidates = [c for c in rest if hits[c]]
    enriched = candidates[: sizes["enriched"]]
    sample = {
        "pilot": sorted(pilot),
        "holdout": sorted(holdout),
        "enriched": sorted(enriched),
        "enriched_extension": [],
        "full": sorted(set(rest) - set(enriched)),
        "connectives": {c: hits[c] for c in sorted(enriched)},
        "enriched_shortfall": max(0, sizes["enriched"] - len(enriched)),
    }
    return sample


def validate(samples: dict[str, Any], languages: list[str]) -> None:
    """Sets are disjoint per language and every language is present."""
    for language in languages:
        data = samples.get(language)
        if not data:
            raise ValidationFailed(f"samples.json has no sets for {language}")
        seen: dict[str, str] = {}
        for name in SETS:
            for cid in data.get(name, []):
                if cid in seen:
                    raise ValidationFailed(f"{language}: {cid} is in both {seen[cid]} and {name}")
                seen[cid] = name


def samples_path(settings) -> Path:
    return passes.bench_dir(settings) / "samples.json"


def draw(settings, seed: int) -> dict[str, Any]:
    patterns, role_words = _inputs(settings)
    chunks = load_chunks(settings)
    sizes = settings.v3["sizes"]
    samples: dict[str, Any] = {"seed": seed, "sizes": sizes, "extended": False}
    for language in settings.v3["languages"]:
        samples[language] = draw_language(
            chunks, language, seed, sizes, patterns, role_words.get(language, [])
        )
    validate(samples, settings.v3["languages"])
    return samples


def run_sample(settings, seed: int | None = None) -> dict[str, Any]:
    """`jtbd v3 sample`: draw and write samples.json; only while the benchmark is a draft."""
    from mobility_model_zoo.productdev.jtbd.v3 import bench

    if bench.state(settings) != "draft":
        raise ValidationFailed(f"the samples are frozen (state {bench.state(settings)})")
    seed = int(settings.v3["seed"] if seed is None else seed)
    samples = draw(settings, seed)
    write_json(samples_path(settings), samples)
    bench.record_draft(settings, f"samples drawn with seed {seed}")
    return {
        "samples": str(samples_path(settings)),
        "seed": seed,
        "counts": {
            lang: {name: len(samples[lang][name]) for name in SETS} for lang in settings.v3["languages"]
        },
    }


def run_extend(settings) -> dict[str, Any]:
    """`jtbd v3 extend-enriched`: extend the enriched sample once to `enriched_max` per language."""
    from mobility_model_zoo.productdev.jtbd.v3 import bench

    if bench.state(settings) not in ("draft", "criteria_frozen", "pilot_labeled"):
        raise ValidationFailed(
            f"the enriched sample can be extended only before `decide` (state {bench.state(settings)})"
        )
    path = samples_path(settings)
    if not path.exists():
        raise ValidationFailed("no samples.json; run `jtbd v3 sample` first")
    samples = read_json(path)
    if samples.get("extended"):
        raise ValidationFailed("the enriched sample was already extended once")
    patterns, role_words = _inputs(settings)
    chunks = load_chunks(settings)
    sizes = {**settings.v3["sizes"], **samples.get("sizes", {})}
    texts = {c.chunk_id: c for c in chunks}
    added = {}
    for language in settings.v3["languages"]:
        data = samples[language]
        rest = set(data["full"])  # never a pilot, holdout or enriched chunk
        words = role_words.get(language, [])
        ids = [c.chunk_id for c in chunks if c.language == language]
        new, hits = [], {}
        for cid in shuffled(ids, int(samples["seed"]), language):
            if len(data["enriched"]) + len(new) >= sizes["enriched_max"]:
                break
            if cid in rest and (hit := find_connective(texts[cid].text, patterns, words)):
                new.append(cid)
                hits[cid] = hit
        data["enriched_extension"] = sorted(new)
        data["full"] = sorted(rest - set(new))
        data["connectives"].update({c: hits[c] for c in sorted(new)})
        added[language] = len(new)
    samples["extended"] = True
    samples["extended_at"] = datetime.now(UTC).isoformat(timespec="seconds")
    validate(samples, settings.v3["languages"])
    write_json(path, samples)
    bench.record_extension(settings, added)
    return {"samples": str(path), "added": added}
