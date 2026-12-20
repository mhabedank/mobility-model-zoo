"""The next free spec number counts every branch and worktree (scripts/next_spec_number.py)."""

import importlib.util
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("next_spec_number", ROOT / "scripts/next_spec_number.py")
numbers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(numbers)


def git(repo: Path, *args: str) -> None:
    settings = ("user.name=Test", "user.email=test@example.org", "commit.gpgsign=false")
    config = [part for s in settings for part in ("-c", s)]
    subprocess.run(["git", "-C", str(repo), *config, *args], check=True, capture_output=True)


def add_spec(tree: Path, name: str) -> None:
    (tree / "specs" / name).mkdir(parents=True)
    (tree / "specs" / name / "spec.md").write_text("# Spec\n", encoding="utf-8")


@pytest.fixture
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    git(r, "init", "-q", "-b", "main")
    add_spec(r, "001-first")
    git(r, "add", ".")
    git(r, "commit", "-q", "-m", "first")
    return r


def test_empty_repository_starts_at_one(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    assert numbers.next_number(tmp_path) == "001"


def test_main_only(repo):
    assert numbers.next_number(repo) == "002"


def test_folder_on_an_unmerged_branch_counts(repo):
    git(repo, "switch", "-q", "-c", "some-topic")
    add_spec(repo, "004-unmerged")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "spec")
    git(repo, "switch", "-q", "main")
    assert not (repo / "specs/004-unmerged").exists()
    assert numbers.next_number(repo) == "005"


def test_remote_branch_name_without_a_folder_counts(repo):
    git(repo, "update-ref", "refs/remotes/origin/claude/007-only-a-name", "main")
    assert numbers.next_number(repo) == "008"
    assert numbers.numbers_in_use(repo)["007"] == {
        "007-only-a-name": "branch origin/claude/007-only-a-name"
    }


def test_uncommitted_folder_in_another_worktree_counts(repo, tmp_path):
    git(repo, "worktree", "add", "-q", "-b", "other", str(tmp_path / "other"))
    add_spec(tmp_path / "other", "009-not-committed")
    assert numbers.next_number(repo) == "010"


def test_gaps_are_not_filled_and_other_names_are_ignored(repo):
    git(repo, "branch", "012-later")
    git(repo, "branch", "fix-2026-numbers")
    git(repo, "branch", "2026-10-report")
    assert numbers.next_number(repo) == "013"


def test_number_of_a_merged_and_deleted_branch_stays_taken(repo):
    git(repo, "switch", "-q", "-c", "claude/014-no-folder")
    git(repo, "commit", "-q", "--allow-empty", "-m", "work")
    git(repo, "switch", "-q", "main")
    title = "Merge pull request #7 from owner/claude/014-no-folder"
    git(repo, "merge", "-q", "--no-ff", "-m", title, "claude/014-no-folder")
    git(repo, "branch", "-D", "claude/014-no-folder")
    assert numbers.next_number(repo) == "015"
    assert numbers.numbers_in_use(repo)["014"] == {"014-no-folder": "merged pull request #7"}


def test_list_shows_both_names_of_a_number_used_twice(repo, capsys):
    git(repo, "branch", "001-second-use")
    assert numbers.main(["--list", "--no-fetch", "--root", str(repo)]) == 0
    out = capsys.readouterr().out
    assert "001  001-first  (specs/ on " in out
    assert "001  001-second-use  (branch 001-second-use)" in out
