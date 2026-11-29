"""Three-pass labeling of one chunk with the approved guideline v3 package (feature 025, research R2-R4).

Pass 1 returns the items with their core attributes, pass 2 the other attributes and the pointers of
the fixed items, pass 3 the links between them (only with at least two items). Every prompt is made of
package files only, joined by separator lines: no word in it comes from code (constitution 3.2.0).
The fixed items reach passes 2 and 3 as JSON data after the chunk text.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

from mobility_model_zoo.productdev.jtbd import budget
from mobility_model_zoo.productdev.jtbd.corpus.store import load_chunks
from mobility_model_zoo.productdev.jtbd.errors import BackendFailure, ValidationFailed
from mobility_model_zoo.productdev.jtbd.freeze import sha256_bytes, sha256_text
from mobility_model_zoo.productdev.jtbd.jsonio import read_json, write_json
from mobility_model_zoo.productdev.jtbd.quotes import locate
from mobility_model_zoo.productdev.jtbd.v3 import schema as v3

SEP = "\n\n---\n\n"
PASSES = (1, 2, 3)
STATE_FILE = "v3-state.json"


# ---- prompts -------------------------------------------------------------------------------------
def system_prompt(package: Path, pass_no: int) -> str:
    parts = [(package / "guideline.md").read_text(encoding="utf-8")]
    parts += [p.read_text(encoding="utf-8") for p in sorted((package / "examples").glob("*.yaml"))]
    parts.append((package / "instructions" / f"pass{pass_no}.md").read_text(encoding="utf-8"))
    return SEP.join(parts)


def prompts(settings) -> dict[int, str]:
    return {n: system_prompt(settings.v3["package"], n) for n in PASSES}


def user_message(text: str, items: list[dict[str, Any]] | None = None) -> str:
    if items is None:
        return text
    return text + SEP + json.dumps(items, ensure_ascii=False, indent=2)


def run_hashes(settings) -> dict[str, Any]:
    """Hashes a v3 run records in its manifest settings (data-model.md, run manifest)."""
    package = settings.v3["package"]
    return {
        "passes": list(PASSES),
        "instructions_sha256": {
            str(n): sha256_bytes((package / "instructions" / f"pass{n}.md").read_bytes()) for n in PASSES
        },
        "labeler_schema_sha256": {str(n): v3.labeler_schema_sha256(n) for n in PASSES},
        "package_manifest_sha256": sha256_bytes((package / "package.json").read_bytes()),
    }


def prompt_sha256(all_prompts: dict[int, str]) -> str:
    return sha256_text("".join(all_prompts[n] for n in PASSES))


def schema_sha256() -> str:
    return sha256_text("".join(v3.labeler_schema_sha256(n) for n in PASSES))


# ---- splits --------------------------------------------------------------------------------------
def bench_dir(settings) -> Path:
    return settings.paths["benchmarks"] / settings.v3.get("benchmark", settings.benchmark_version)


def bench_state(settings) -> str | None:
    path = bench_dir(settings) / STATE_FILE
    return read_json(path).get("state") if path.exists() else None


def chunks_for(settings, split: str):
    """Chunks of a v3 split: from `samples.json` once drawn, else by the chunk's own split field."""
    samples = bench_dir(settings) / "samples.json"
    if samples.exists():
        data = read_json(samples)
        ids = {cid for lang in settings.v3["languages"] for cid in data.get(lang, {}).get(split, [])}
        return [c for c in load_chunks(settings) if c.chunk_id in ids]
    if split not in ("main", "holdout", "train"):
        raise ValidationFailed(f"split {split!r} needs samples.json (run `jtbd v3 sample` first)")
    return load_chunks(settings, split)


def check_split(settings, split: str, frozen: dict[str, Any]) -> None:
    state = bench_state(settings)
    if (
        split == "holdout"
        and state != "revise"
        and frozen.get("pilot_state") not in ("revise", "rerun_holdout")
    ):
        raise ValidationFailed("holdout chunks are locked until the benchmark state is `revise`")
    if split == "full" and state != "full_labeling":
        raise ValidationFailed("the full benchmark is locked until the state is `full_labeling`")


def estimate(settings, entry, n_chunks: int, chunks) -> float:
    """Upper bound: three calls per chunk (pass 3 is assumed for every chunk)."""
    if n_chunks == 0:
        return 0.0
    prompt_tokens = max(1, round(len(system_prompt(settings.v3["package"], 1)) / 4))
    avg_chunk = mean(c.token_count or len(c.text) // 4 for c in chunks) if chunks else 0
    avg_out = float(settings.pilot.get("assumed_output_tokens", 1500))
    return budget.estimate_run(
        settings, entry, n_chunks * len(PASSES), prompt_tokens + avg_chunk, prompt_tokens, avg_out
    )


# ---- locating ------------------------------------------------------------------------------------
def locate_pointer(text: str, pointer: str | None, quote_span: tuple[int, int] | None) -> dict | None:
    """Verbatim position of a pointer: inside the quote first, else nearest before it, else first."""
    if not pointer:
        return None
    hits = [m.start() for m in re.finditer(re.escape(pointer), text)]
    if not hits:
        return None
    pos = hits[0]
    if quote_span:
        start, end = quote_span
        inside = [h for h in hits if h >= start and h + len(pointer) <= end]
        before = [h for h in hits if h + len(pointer) <= start]
        pos = inside[0] if inside else (before[-1] if before else hits[0])
    return {"text": pointer, "start": pos, "end": pos + len(pointer)}


GERMAN = {"der", "die", "das", "und", "nicht", "ist", "ich", "mit", "zu", "den", "ein", "eine", "auf"}
ENGLISH = {"the", "and", "not", "is", "i", "with", "to", "a", "an", "of", "on", "does", "it"}


def detect_language(text: str) -> str:
    words = re.findall(r"\w+", text.lower())
    return "de" if sum(w in GERMAN for w in words) >= sum(w in ENGLISH for w in words) else "en"


def _link_ok(link: dict[str, Any], items: list[dict[str, Any]]) -> bool:
    a, b = items[link["from"]], items[link["to"]]
    if link["from"] == link["to"]:
        return False
    roles = (a.get("executor_role") or {}).get("text"), (b.get("executor_role") or {}).get("text")
    different_actor = a["actor_type"] != b["actor_type"] or (all(roles) and roles[0] != roles[1])
    if link["relation"] == "causes":
        return different_actor and "pain" in (a["kind"], b["kind"])
    if link["relation"] == "in_order_to":
        return not different_actor
    if link["relation"] == "during":
        return a.get("start") is None or b.get("start") is None or a["start"] <= b["start"]
    return True


# ---- calling -------------------------------------------------------------------------------------
def _call_pass(model, pass_no, system, user, chunk_id, raw_dir, retries, validate):
    """All attempts of one pass. Returns (answer or None, error, cost, model versions, attempt)."""
    from mobility_model_zoo.productdev.jtbd.labeling.runner import _answer_check

    if hasattr(model, "schema_name"):
        model.schema_name = f"jtbd_labeler_v3_pass{pass_no}"
    error, spent, versions, attempt = "no attempt", 0.0, [], 0
    for _ in range(retries + 1):
        attempt = len(list(raw_dir.glob(f"{chunk_id}.p{pass_no}.a*.json"))) + 1
        raw = raw_dir / f"{chunk_id}.p{pass_no}.a{attempt}.json"
        record = {
            "chunk_id": chunk_id,
            "pass": pass_no,
            "attempt": attempt,
            "request_ts": datetime.now(UTC).isoformat(),
        }
        try:
            result = model.call(system, user, v3.wire_schema(pass_no), f"{chunk_id}.p{pass_no}")
        except BackendFailure as exc:
            error = f"pass {pass_no}: {exc}"
            write_json(raw, {**record, "error": error, "parsed_candidate": None}, exclusive=True)
            continue
        spent += result.cost_eur
        mismatch = _answer_check(model, result.meta)
        if mismatch:
            write_json(
                raw,
                {
                    **record,
                    "error": "provider_mismatch: " + mismatch,
                    "backend_meta": result.meta,
                    "parsed_candidate": None,
                },
                exclusive=True,
            )
            raise ValidationFailed(f"compliance post-receive check failed (C-P6): {mismatch}")
        versions.append(result.model_version)
        write_json(
            raw,
            {
                **record,
                "latency_ms": round(result.latency_ms, 1),
                "model_version": result.model_version,
                "usage": result.usage,
                "backend_meta": result.meta,
                "cost_eur": result.cost_eur,
                "raw_body": result.raw_body,
                "parsed_candidate": result.parsed_candidate,
            },
            exclusive=True,
        )
        try:
            return validate(result.parsed_candidate), "", spent, versions, attempt
        except Exception as exc:  # noqa: BLE001 - schema or consistency failure of the answer
            error = f"pass {pass_no} schema invalid: {str(exc)[:200]}"
    return None, error, spent, versions, attempt


def _validate_pass1(data):
    answer = v3.Pass1Answer.model_validate(data)
    if answer.relevant != bool(answer.items):
        raise ValueError("relevant must be true exactly when there are items")
    return answer


def _validate_pass2(n_items):
    def validate(data):
        answer = v3.Pass2Answer.model_validate(data)
        indices = [i.index for i in answer.items]
        if len(set(indices)) != len(indices) or any(i >= n_items for i in indices):
            raise ValueError(f"pass 2 indices must be unique and below {n_items}")
        return answer

    return validate


def _validate_pass3(n_items):
    def validate(data):
        answer = v3.Pass3Answer.model_validate(data)
        if any(link.from_ >= n_items or link.to >= n_items for link in answer.links):
            raise ValueError(f"pass 3 links must name items below {n_items}")
        return answer

    return validate


def label_chunk_v3(
    model, all_prompts: dict[int, str], chunk, raw_dir: Path, parsed_dir: Path, retries: int
) -> tuple[str, float, list[str]]:
    """Label one chunk in three passes. Returns ("" or the pass-1 error, cost, model versions)."""
    cid, text = chunk.chunk_id, chunk.text
    spent, versions, done, failed = 0.0, [], {}, []

    p1, error, cost, vers, attempt = _call_pass(
        model, 1, all_prompts[1], user_message(text), cid, raw_dir, retries, _validate_pass1
    )
    spent, versions = spent + cost, versions + vers
    if p1 is None:
        return error, spent, versions
    done["1"] = {"attempt": attempt, "model_version": vers[-1]}
    fixed = [
        {"index": i, "kind": it.kind, "quote": it.quote, "actor_type": it.actor_type}
        for i, it in enumerate(p1.items)
    ]

    p2 = None
    if p1.items:
        p2, error, cost, vers, attempt = _call_pass(
            model,
            2,
            all_prompts[2],
            user_message(text, fixed),
            cid,
            raw_dir,
            retries,
            _validate_pass2(len(p1.items)),
        )
        spent, versions = spent + cost, versions + vers
        if p2 is None:
            failed.append("2")
        else:
            done["2"] = {"attempt": attempt, "model_version": vers[-1]}

    p3 = None
    if len(p1.items) >= 2:
        p3, error, cost, vers, attempt = _call_pass(
            model,
            3,
            all_prompts[3],
            user_message(text, fixed),
            cid,
            raw_dir,
            retries,
            _validate_pass3(len(p1.items)),
        )
        spent, versions = spent + cost, versions + vers
        if p3 is None:
            failed.append("3")
        else:
            done["3"] = {"attempt": attempt, "model_version": vers[-1]}

    merged = v3.merge(p1, p2, p3)
    invalid = {"quote": 0, "executor_role": 0, "situation": 0, "links": 0}
    used: list[tuple[int, int]] = []
    for item in merged["items"]:
        span = locate(item["quote"], text, used)
        if span:
            used.append(span)
            item["start"], item["end"] = span
        else:
            item["start"] = item["end"] = None
            invalid["quote"] += 1
        for key in ("executor_role", "situation"):
            raw_pointer = item[key]
            item[key] = locate_pointer(text, raw_pointer, span)
            if raw_pointer and item[key] is None:
                invalid[key] += 1
    links = [link for link in merged["links"] if _link_ok(link, merged["items"])]
    invalid["links"] = len(merged["links"]) - len(links)
    write_json(
        parsed_dir / f"{cid}.json",
        {
            "chunk_id": cid,
            "language": chunk.language or detect_language(text),
            "relevant": merged["relevant"],
            "items": merged["items"],
            "links": links,
            "invalid": invalid,
            "passes": done,
            "failed_passes": failed,
        },
    )
    return "", spent, versions
