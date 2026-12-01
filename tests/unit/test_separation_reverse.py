"""Reverse separation: benchmark snapshots share no source with training data (feature 025, T028)."""

import pytest
import yaml
from span_helpers import make_snapshot, prose, span_train_env, write_train_chunks

from mobility_model_zoo.productdev.jtbd.config import load_settings
from mobility_model_zoo.productdev.jtbd.corpus import separation
from mobility_model_zoo.productdev.jtbd.errors import ValidationFailed
from mobility_model_zoo.productdev.jtbd.sources import registry

BENCH_PAPER = "snap-53d0c1790348"  # used by main chunk ch-005 of the mini corpus


@pytest.fixture
def env(tmp_path):
    bench, train = span_train_env(tmp_path)
    return load_settings(bench), load_settings(train)


def _rules(bench, train):
    hits = separation.check_benchmark_against_training(bench, [train])
    return {h["snapshot_id"]: h["rules"] for h in hits}


def test_clean_training_data_passes(env):
    bench, train = env
    snap = make_snapshot(train, "https://example.net/clean-report", prose("clean"))
    write_train_chunks(train, [(snap, "en", "paper")])
    assert separation.check_benchmark_against_training(bench, [train]) == []


def test_shared_snapshot_id(env):
    bench, train = env
    write_train_chunks(train, [(BENCH_PAPER, "en", "paper")])
    assert _rules(bench, train)[BENCH_PAPER] == ["snapshot_id", "origin_url", "content_hash"]


def test_same_url_in_another_form(env):
    bench, train = env
    snap = make_snapshot(train, "http://www.example.org/protokoll-1/?utm_source=feed", prose("url"))
    write_train_chunks(train, [(snap, "en", "paper")])
    assert "origin_url" in next(iter(_rules(bench, train).values()))


def test_same_content_under_another_id(env):
    bench, train = env
    snap = make_snapshot(train, "https://example.net/copy", prose("copy"))
    bench_meta = yaml.safe_load((bench.snapshots_dir / BENCH_PAPER / "source.yaml").read_text())
    path = train.snapshots_dir / snap / "source.yaml"
    meta = yaml.safe_load(path.read_text())
    meta["raw_sha256"] = bench_meta["raw_sha256"]
    path.write_text(yaml.safe_dump(meta))
    write_train_chunks(train, [(snap, "en", "paper")])
    assert _rules(bench, train)[BENCH_PAPER] == ["content_hash"]


def test_supersession(env):
    bench, train = env
    snap = make_snapshot(train, "https://example.net/new-home-of-the-protocol", prose("moved"))
    registry.register(
        train,
        snap,
        "https://example.net/new-home-of-the-protocol",
        "2026-10-02T00:00:00+00:00",
        BENCH_PAPER,
    )
    write_train_chunks(train, [(snap, "en", "paper")])
    assert _rules(bench, train)[BENCH_PAPER] == ["supersession"]


def test_missing_training_chunks_fail_closed(env):
    bench, train = env
    with pytest.raises(ValidationFailed, match="cannot run"):
        separation.check_benchmark_against_training(bench, [train])
