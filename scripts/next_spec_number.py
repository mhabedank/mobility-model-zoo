#!/usr/bin/env python3
"""Print the next free spec number (three digits). Only the Build session hands out numbers.

  scripts/next_spec_number.py          e.g. 028
  scripts/next_spec_number.py --list   every number in use, its names and where each was seen

specs/ on main alone hands out numbers twice: a spec that is not merged yet lives only on its own
branch or in another worktree, and some branches carry a number without a folder under specs/. So
this reads the specs/ folder of every local and remote branch and of every worktree (committed or
not), the numbers in branch names (`025-page-tint`, `claude/025-pilot-v3`), and the branch names in
the titles of merged pull requests, so that a number stays taken after its branch is deleted.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

NUMBERED = re.compile(r"^(\d{3})-.+")
MERGED = re.compile(r"^Merge pull request (#\d+) from \S+?/(\S+)$")


def git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True
    ).stdout


def numbers_in_use(root: Path) -> dict[str, dict[str, str]]:
    """Number -> {name: first place it was seen}."""
    used: dict[str, dict[str, str]] = {}

    def add(name: str, where: str) -> None:
        m = NUMBERED.match(name)
        if m:
            used.setdefault(m.group(1), {}).setdefault(name, where)

    for ref in git(root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes").split():
        short = re.sub(r"^refs/(heads|remotes)/", "", ref)
        for path in git(root, "ls-tree", "-d", "--name-only", ref, "specs/").splitlines():
            add(path.removeprefix("specs/"), f"specs/ on {short}")
        add(short.rsplit("/", 1)[-1], f"branch {short}")
    for title in git(root, "log", "--all", "--merges", "--format=%s").splitlines():
        if m := MERGED.match(title):
            add(m.group(2).rsplit("/", 1)[-1], f"merged pull request {m.group(1)}")
    for line in git(root, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            tree = Path(line.removeprefix("worktree "))
            for folder in tree.glob("specs/*/"):
                add(folder.name, f"worktree {tree.name}")
    return used


def next_number(root: Path) -> str:
    return f"{max((int(n) for n in numbers_in_use(root)), default=0) + 1:03d}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--list", action="store_true", help="list every number in use")
    ap.add_argument("--no-fetch", action="store_true", help="do not update the remote branches first")
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = ap.parse_args(argv)
    if not args.no_fetch:
        fetched = subprocess.run(
            ["git", "-C", str(args.root), "fetch", "-q", "origin"], capture_output=True, text=True
        )
        if fetched.returncode != 0:
            print("warning: git fetch failed, remote branches may be out of date", file=sys.stderr)
    if args.list:
        for number, names in sorted(numbers_in_use(args.root).items()):
            for name, where in sorted(names.items()):
                print(f"{number}  {name}  ({where})")
        return 0
    print(next_number(args.root))
    return 0


if __name__ == "__main__":
    sys.exit(main())
