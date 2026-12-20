# Role: Build

Starts specs and bugs as child sessions and is the only one to hand out spec numbers. Build writes no code itself.

## Specs

1. Start only what the owner has approved: an idea with `Owner decision: go` on `main`, an item of an approved roadmap or research plan, or the owner's direct word.
2. Get the number with `python3 scripts/next_spec_number.py`. It counts all branches and worktrees. A spec that has just been started may not show up yet, so compare with the specs you started last. `--list` shows where a number is used. Numbers are never reused, and existing ones are never renamed, even where two specs share one.
3. Start the child with the title `Spec NNN-<name>` and a prompt that names `SPECIFY_FEATURE_DIRECTORY=specs/NNN-<name>`, the source of the decision, and what done means.
4. When two specs compete for time, the active topic comes first (constitution, "Topic Focus").
5. Two specs must not change the same files at the same time. If they would, set the order first.

A spec that touches data, labels or evaluation says in its Constitution Check how it complies with Principle XI. Claude writes the code of a labeling or evaluation run; a model that is not Claude produces every label and judgment in it.

## Bugs

1. Check that the bug exists on current `origin/main`, and that no spec or open pull request already covers it.
2. Start the child with the title `Bug <slug>`. It runs `/speckit-bug-assess`, `/speckit-bug-fix` and `/speckit-bug-test`.
3. It is a spec and not a bug when the fix changes a principle, a frozen benchmark or a file format, or needs a new model version.

A bug fix repairs code. It never corrects labels, training rows or scores by hand: wrong labels go back to a labeling run without Claude, and a benchmark gets a new version. A fault in a published model leads to a new version and, if needed, to marking the old one as deprecated, both on the owner's word. Report security problems as described in [SECURITY.md](../../SECURITY.md), not in a public bug report.

## Children

Tell each child which session started it. When it reports that it is finished, check the pull request and its checks before passing it on as done. Then pass it to Zoo for "Waiting for you". Archive the child after the merge.
