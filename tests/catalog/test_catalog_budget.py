"""A re-check ends inside its time budget, keeps what it did and rotates through the index."""

from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import threading
import time
from collections import defaultdict
from pathlib import Path

import httpx
import pytest
import yaml
from catalog_http import Web

from mobility_model_zoo.catalog import checks
from mobility_model_zoo.catalog.model import load

OK = ([{"check": "K4", "result": "pass"}], None, True)
WORKFLOW = Path(checks.__file__).parent / "templates" / "workflows" / "recheck.yml"


class Clock:
    def __init__(self):
        self.now = 0.0
        self.lock = threading.Lock()

    def __call__(self) -> float:
        return self.now

    def add(self, seconds: float) -> None:
        with self.lock:
            self.now += seconds


class FakeCatalog:
    """Entries given as id -> (host, day of the last K4 or None)."""

    def __init__(self, **entries):
        self.entries = {
            eid: {
                "landing_url": f"https://{host}/{eid}",
                "checks": [{"check": "K4", "at": f"{day}T04:00:00+00:00"}] if day else [],
            }
            for eid, (host, day) in entries.items()
        }


def _order(cat, monkeypatch, lanes=1, budget=None, seconds=1.0):
    monkeypatch.setattr(checks, "MAX_HOSTS", lanes)
    clock = Clock()

    def work(eid):
        clock.add(seconds)
        return OK

    return [eid for eid, _, _ in checks._in_lanes(cat, list(cat.entries), work, budget, clock)]


def test_never_and_longest_unchecked_entries_come_first(monkeypatch):
    cat = FakeCatalog(
        fresh=("a.test", "2026-12-01"),
        old=("a.test", "2026-10-14"),
        never=("b.test", None),
        older=("c.test", "2026-10-13"),
    )
    assert _order(cat, monkeypatch) == ["never", "older", "old", "fresh"]


def test_on_a_tie_the_host_with_most_entries_starts_first(monkeypatch):
    day = "2026-10-14"
    cat = FakeCatalog(a=("a.test", day), z1=("z.test", day), z2=("z.test", day), z3=("z.test", day))
    assert _order(cat, monkeypatch) == ["z1", "z2", "a", "z3"]


def test_budget_stops_new_entries(monkeypatch):
    cat = FakeCatalog(**{f"e{i}": ("a.test", "2026-10-14") for i in range(9)})
    assert _order(cat, monkeypatch, budget=3.0) == ["e0", "e1", "e2"]


def test_a_host_is_never_worked_on_twice_at_once():
    cat = FakeCatalog(**{f"e{i}": (f"h{i % 3}.test", None) for i in range(60)})
    active, seen = defaultdict(int), []
    lock = threading.Lock()

    def work(eid):
        host = cat.entries[eid]["landing_url"]
        host = host.split("/")[2]
        with lock:
            active[host] += 1
            seen.append(active[host])
        time.sleep(0.001)
        with lock:
            active[host] -= 1
        return OK

    got = [eid for eid, _, _ in checks._in_lanes(cat, list(cat.entries), work, None, time.monotonic)]
    assert sorted(got) == sorted(cat.entries) and max(seen) == 1


@pytest.mark.parametrize(("limit", "recorded"), [(0.0, True), (3600.0, False)])
def test_a_hanging_entry_does_not_hold_up_the_end(monkeypatch, limit, recorded):
    monkeypatch.setattr(checks, "GRACE_SECONDS", 0.1)
    monkeypatch.setattr(checks, "ENTRY_SECONDS", limit)
    release = threading.Event()

    def work(eid):
        if eid == "hangs":
            release.wait(30)
        return OK

    cat = FakeCatalog(hangs=("a.test", None), fine=("b.test", None))
    start = time.monotonic()
    try:
        got = {
            eid: r for eid, r, _ in checks._in_lanes(cat, list(cat.entries), work, 0.1, time.monotonic)
        }
    finally:
        release.set()
    assert time.monotonic() - start < 10
    assert got["fine"] == OK and ("hangs" in got) is recorded
    if recorded:  # counts as checked, so the next run does not start with it again
        assert got["hangs"][0][0]["detail"].startswith("check failed: no result after")


# ---- the whole run -----------------------------------------------------------------------------


def _run(catalog_dir, web, clock, **kw):
    log = []
    summary = checks.run(
        load(catalog_dir),
        transport=httpx.MockTransport(web),
        throttle=checks.Throttle(clock=clock, sleep=clock.add),
        say=log.append,
        clock=clock,
        **kw,
    )
    return summary, log


def _texts(catalog_dir):
    return {p.name: p.read_bytes() for p in (catalog_dir / "entries").glob("**/*.yaml")}


def test_two_short_runs_cover_everything_and_leave_the_rest_untouched(catalog_dir, monkeypatch):
    monkeypatch.setattr(checks, "MAX_HOSTS", 1)
    day = dt.date(2027, 6, 1)
    selected = set(checks.select(load(catalog_dir), None, None, 180, day))
    before = _texts(catalog_dir)
    summary, log = _run(catalog_dir, Web(), Clock(), today=day, budget=5.0)
    first = {n.removesuffix(".yaml") for n, t in _texts(catalog_dir).items() if t != before[n]}
    assert 0 < summary["checked"] < len(selected) and len(first) == summary["checked"]
    assert summary["not_reached"] == len(selected) - summary["checked"]
    assert "time budget used up" in log[-1]

    middle, order = _texts(catalog_dir), []
    real = checks.network_checks

    def spy(entry, *args):
        order.append(entry["id"])
        return real(entry, *args)

    monkeypatch.setattr(checks, "network_checks", spy)
    _run(catalog_dir, Web(), Clock(), today=day, ids=sorted(selected))
    rest = selected - first
    assert set(order[: len(rest)]) == rest and set(order) == selected
    assert _texts(catalog_dir) != middle


def test_finished_entries_are_on_disk_while_the_run_goes_on(catalog_dir, monkeypatch):
    monkeypatch.setattr(checks, "MAX_HOSTS", 1)
    before = _texts(catalog_dir)

    def killed(message):
        raise KeyboardInterrupt

    monkeypatch.setattr(checks, "SLOW_SECONDS", 0.0)  # `say` is called after the first entry
    with pytest.raises(KeyboardInterrupt):
        checks.run(
            load(catalog_dir),
            transport=httpx.MockTransport(Web()),
            throttle=checks.Throttle(sleep=lambda s: None),
            say=killed,
            today=dt.date(2026, 10, 11),
        )
    assert sum(t != before[n] for n, t in _texts(catalog_dir).items()) == 1


def test_a_trickling_body_is_cut_off():
    clock = Clock()

    class Trickle(httpx.SyncByteStream):
        def __iter__(self):
            for _ in range(10_000):
                clock.add(20.0)  # below the 30 s timeout between two chunks
                yield b"x"

    transport = httpx.MockTransport(lambda req: httpx.Response(200, stream=Trickle()))
    client = checks.make_client(transport, checks.Throttle(clock=clock, sleep=clock.add))
    with pytest.raises(httpx.ReadTimeout):
        client.get("https://slow.test/page")
    assert clock.now <= checks.BODY_SECONDS + 20.0


# ---- the workflow template ---------------------------------------------------------------------


def _steps():
    return yaml.safe_load(WORKFLOW.read_text())["jobs"]["recheck"]["steps"]


def test_workflow_ends_before_the_job_limit_and_commits_partial_results():
    check, commit = _steps()[-2:]
    budget = int(check["run"].split("--budget ")[1])
    assert budget + checks.GRACE_SECONDS / 60 < check["timeout-minutes"] < 360
    assert commit["if"] == "${{ !cancelled() }}"


@pytest.mark.skipif(not (shutil.which("git") and shutil.which("bash")), reason="needs git and bash")
def test_commit_step_survives_a_branch_that_moved(tmp_path):
    env = {
        **{k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
        "GITHUB_REF_NAME": "main",
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    def git(*args, cwd):
        res = subprocess.run(
            ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
        )
        return res.stdout

    who = ("-c", "user.name=t", "-c", "user.email=t@example.org")
    origin, owner, runner = tmp_path / "origin.git", tmp_path / "owner", tmp_path / "runner"
    git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    git("clone", "-q", str(origin), str(owner), cwd=tmp_path)
    git("checkout", "-q", "-B", "main", cwd=owner)
    (owner / "entries").mkdir()
    for name in ("a", "b", "c", "gone"):
        (owner / "entries" / f"{name}.yaml").write_text("v: start\n")
    git("add", ".", cwd=owner)
    git(*who, "commit", "-qm", "start", cwd=owner)
    git("push", "-q", "origin", "main", cwd=owner)
    git("clone", "-q", "--depth", "1", origin.as_uri(), str(runner), cwd=tmp_path)

    # during the run: the owner edits b, adds new, deletes gone; the run checked a, b and gone
    (owner / "entries" / "b.yaml").write_text("v: owner\n")
    (owner / "entries" / "new.yaml").write_text("v: owner\n")
    (owner / "entries" / "gone.yaml").unlink()
    git("add", "-A", cwd=owner)
    git(*who, "commit", "-qm", "owner", cwd=owner)
    git("push", "-q", "origin", "main", cwd=owner)
    for name in ("a", "b", "gone"):
        (runner / "entries" / f"{name}.yaml").write_text("v: recheck\n")

    script = _steps()[-1]["run"]
    subprocess.run(["bash", "-e", "-c", script], cwd=runner, env=env, check=True)
    files = git("ls-tree", "--name-only", "main", "entries/", cwd=origin).split()
    got = {f: git("show", f"main:{f}", cwd=origin).strip() for f in files}
    assert got == {
        "entries/a.yaml": "v: recheck",
        "entries/b.yaml": "v: owner",
        "entries/c.yaml": "v: start",
        "entries/new.yaml": "v: owner",
    }
    subprocess.run(["bash", "-e", "-c", script], cwd=runner, env=env, check=True)  # nothing to commit
    assert git("rev-list", "--count", "main", cwd=origin).strip() == "3"
