# Contributing

How a change goes from idea to production. Agents follow the same steps (see `CLAUDE.md` and the `new-task` skill).

## 1. Start from an issue

Open an issue (templates: bug or feature) with the goal and a **"Done when"** list: what must be true for the work to count as
finished. Small, clear issues make small, reviewable PRs.

## 2. Branch

```sh
git fetch origin
git worktree add ../daftar-<short-name> -b feat/<short-name> origin/main
```

Names: `feat/…` new behaviour, `fix/…` a bug, `docs/…` docs only, `chore/…` tooling and cleanup, `ci/…` workflows.
The main checkout stays on `main`.

## 3. Build test-first

1. Write a test (`dev/tests/t_<feature>.py`) for the behaviour, run it, and watch it **fail for the right reason**.
2. Make the smallest change that makes it pass (usually a new part in `dev/v3parts/`, see `dev/README.md`).
3. Clean up, rebuild (`sh dev/build_pages.sh`), and run the relevant tests: `sh dev/tests/suite.sh t_<feature> t_<related>`.
4. Add the new test to `LIST` in `dev/tests/suite.sh`.

Rules for tests: synthetic data only (`dev/tests/make_fixtures.py`), "today" from `testclock.today()`, nothing that depends on
the hour or the day of the week, never weaken an assertion to make it pass.

## 4. Review before the PR

Run the `full-review` skill (eight dimensions: security, best practices, correctness, performance, redundancy, tests, failure
modes, usability and UI/UX) and fix what it finds, test-first.

## 5. Open the pull request

- Into `main`, using the template. Say what changed, why, and how you checked it.
- UI changes: screenshots (phone 400px and laptop, light and dark when relevant).
- Update `dev/README.md` (and `CHANGELOG.md` for anything a user would notice) in the same PR.
- CI must be green (`tests`). Try the change on the PR preview: `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/`.

## 6. Merge and deploy

A human merges with **Squash** when `tests` is green and the change was tried. Merging deploys `/`, `/test/` and `/beta/`
automatically. To undo, open a revert PR.

## Never

- Push to `main`, or edit the built files (`index.html`, `test/`, `beta/`, `demo/`) by hand.
- Commit tokens, keys, private links, real names or real user data. The repo is public. See `SECURITY.md`.
- Copy a whole folder from your machine into the repo: add the specific files you changed, after looking at them.
