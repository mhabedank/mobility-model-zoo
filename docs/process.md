# Friction in the workflow

What slows the work down, and what we do about it. Any session reports friction to Zoo; Zoo keeps this list ([docs/sessions/zoo.md](sessions/zoo.md)). Status: `open`, `proposed`, `done` (with the pull request) or `dropped` (with the reason).

| Date | Problem | Evidence | Proposal | Status |
|---|---|---|---|---|
| 2026-12-20 | An overdue legal watch item turns the checks of every pull request red, also where nothing legal changed. | PR 66: `ai-act-art50-grace`, due 2026-12-16 | Let an overdue item block releases only and warn on pull requests | open |
| 2026-12-20 | Deleting merged branches freed their spec numbers: the script fell back from 028 to 026. | 026 and 027 existed only as branch names | `next_spec_number.py` also reads the titles of merged pull requests | done (this cleanup) |
| 2026-12-20 | A pull request stacked on another one was merged into that branch after the branch had gone to `main`, so its work is missing there. | PR 65, merged 19 seconds after PR 63 | Set the base of a stacked pull request to `main` before merging, and check that the merge commit is on `main` | open |
| 2026-12-20 | Drafts and local paths were committed although the rules forbid them; no check looks for local paths. | `drafts/`, 24 MB | Drafts stay outside the repository; add a check for local paths and private addresses | proposed |
