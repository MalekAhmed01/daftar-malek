# Contributing

How a change goes from idea to production. Agents follow the same steps (see `CLAUDE.md`).

## 1. Start from an issue

Work is tracked on the **[Daftar roadmap](https://github.com/users/mwarith/projects/1)** board (Ideas → Needs design → Ready →
In progress → Done). Every card is an issue in this repo.

- Pick an issue from **Ready**, assign yourself, and move it to **In progress**. Items in Ideas or Needs design are not built yet.
- New work: open an issue (templates: bug or feature) with the goal and a **"Done when"** list, and add it to the board. Early
  ideas and discussion go in the planning Google Doc first.
- Issues are public: no money figures, journal content, real names or private links in them.

Small, clear issues make small, reviewable PRs.

## 2. Branch

```sh
git fetch origin
git worktree add ../daftar-<short-name> -b feat/<short-name> origin/main
```

Names: `feat/…` new behaviour, `fix/…` a bug, `docs/…` docs only, `chore/…` tooling and cleanup, `ci/…` workflows.
The main checkout stays on `main`.

## 3. Build test-first

1. Write a test (`tests/t_<feature>.py`) for the behaviour, run it, and watch it **fail for the right reason**.
2. Make the smallest change that makes it pass (edit the files in `src/`, see `docs/development.md`).
3. Clean up, rebuild (`sh scripts/build_pages.sh`), and run the relevant tests: `sh tests/suite.sh t_<feature> t_<related>`.
4. A new `t_<feature>.py` runs by itself; no list to edit.

Rules for tests: synthetic data only (`tests/make_fixtures.py`), "today" from `testclock.today()`, nothing that depends on
the hour, the day of the week or the day of the month, never weaken an assertion to make it pass.

- A test does what the user does: it clicks the real button and types. Variables may set up the
  screen; the step being tested is a real click or real typing.
- Wait for the result (`ok(until(pg, "…"), "…")`), not for a time. A fixed wait is only for showing that nothing happens.
- A check added after the review is run against the old code too, to see it fail.
- "Failed once, passed on rerun" is not a pass: find the cause, or open an issue with the test's name and the run.

## 4. Review before the PR

Run the `full-review` skill (eight dimensions: security, best practices, correctness, performance, redundancy, tests, failure
modes, usability and UI/UX) and fix what it finds, test-first.

## 5. Open the pull request

- **One pull request, one section or one problem.** Once it is open it stops growing: the next idea is a new one. Do not put finished
  pull requests together in one; merge them one by one.
- **Look at the open ones first** (`gh pr list`, `gh pr diff <n> --name-only`): a fix lives in one pull request only. If yours needs one that is not
  merged, make that branch its base, one level deep, and change the base to `main` once it is merged.
- **Draft until you stop changing it.** A reviewer may continue your pull request on their own branch, named like yours plus
  `-reviewed`. From then on stop committing to yours, and ask before pushing to theirs.
- Into `main`, using the template. Say what changed, why, and how you checked it, and add `Closes #<n>` for its issue.
- Commit messages, the PR title and its description are in English. Arabic only when it is needed: the change is about that exact text, or
  the reader has to type or search for it. The `## news` lines in `changes/` stay in Arabic.
- UI changes: screenshots (phone 400px and laptop, light and dark when relevant).
- Update `docs/development.md` and, when the app changes, add a file in `changes/` in the same PR.
- CI must be green (`tests`). Try the change on the PR preview: `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/`.
  It is the page people use at `/`, with invented rows kept in your browser: no key and no sign-in. It has no shared clients, no welcome and no account window, so try
  those with the tests.

## 6. Merge and deploy

A human merges with **Squash** when `tests` is green and the change was tried. Merging deploys the whole site
automatically. To undo, open a revert PR.

Before merging:

- Saving, deleting, syncing, signing in or out, and SQL: ask the other person for a review before merging. Conflicts solved while merging are part of
  what is reviewed.
- Do not merge while a "by hand, before merging" step is open.

## Recommended tools for AI-assisted work

Optional. Nothing in the repo depends on them, and each person installs and updates them on their own machine.

- **mattpocock-skills** (Claude Code plugin): enabled in `.claude/settings.json`, so Claude Code offers to install it when you open
  the repo. Useful here: `mattpocock-skills:tdd` (red, green, refactor, matching the test-first rule) and
  `mattpocock-skills:code-review`.
- **gstack** (skills for Claude Code, needs Git and [Bun](https://bun.sh/)). Install once:

  ```sh
  git clone --single-branch --depth 1 https://github.com/garrytan/gstack.git ~/.claude/skills/gstack && cd ~/.claude/skills/gstack && ./setup
  ```

  Useful here: `/qa` and `/design-review` for UI changes (run them on the PR preview), `/cso --diff` before a PR that touches
  storage, login, imports or links, and `/review` for a quick look at a diff.

## Never

- Push to `main`, or edit the `gh-pages` branch by hand.
- Commit tokens, keys, private links, real names or real user data. The repo is public. See `SECURITY.md`.
- Copy a whole folder from your machine into the repo: add the specific files you changed, after looking at them.
