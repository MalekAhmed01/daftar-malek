# CLAUDE.md

Rules for AI coding agents (Claude Code and others) working in this repo. Humans: see `CONTRIBUTING.md` and `dev/README.md`.

## The project in one paragraph

Daftar (دفتر) is a single-page Arabic (RTL) tasks and notes app that ships as **one static HTML file**. There is no framework
and no bundler: the source is plain files in `dev/src/` (`index.html`, `css/*.css`, `js/NN_<feature>.js`), and `dev/build.py`
joins them into one page. `dev/patch_stage.py`, `patch_demo.py` and `patch_beta.py` then make the trial, demo and beta copies.
Data lives in the user's own private GitHub repo (owner) or in Supabase (friends' beta).
Full guide: `dev/README.md`.

## Hard rules

1. **This repo is public.** Never commit or paste into a PR, issue or comment: tokens, keys, passwords, real names of people or
   clients, real user data (`dev/tests/db_live/` is git-ignored for this reason), or the private links in `dev/appscript/`.
   Move changes as specific files you have looked at, never by copying a whole folder from someone's machine.
2. **Never push to `main`.** Every change is a short-lived branch (`feat/…`, `fix/…`, `docs/…`, `chore/…`) cut from `main`,
   then a pull request into `main`. The `main` ruleset requires a PR and a green `tests` check.
3. **Never hand-edit build output** (`index.html`, `test/`, `beta/`, `demo/` at the repo root, `*_full.html`). The deploy
   workflow builds and publishes the site; merging into `main` is what changes production.
4. **Test-first.** For every behaviour you change: write a test, run it, see it fail for the right reason, then fix, then see it
   pass. If unsure a test really guards the fix, revert the fix and watch the test fail. Never weaken or delete an assertion to
   make a test pass; if a test encodes wrong behaviour, change it and say exactly why in the PR.
5. **Update the docs in the same PR.** Any change to a command, path, setting, secret, workflow or user-visible behaviour also
   updates `dev/README.md` (and this file when a rule changes).
6. **Ask before anything outward-facing or hard to undo:** merging, pushing to someone else's branch, changing repository
   settings, deleting branches or data.

## Where the work is tracked

- **Board:** [Daftar roadmap](https://github.com/users/mwarith/projects/1) (GitHub Projects, private; Malek and Mohamed). Every card
  is an issue in this repo. Columns:
  - **Ideas:** suggested, not agreed. Do not build.
  - **Needs design:** a design and Malek's OK come first. Do not write code for it.
  - **Ready:** agreed and designed. This is where work is picked from.
  - **In progress:** someone is on it, or a PR is open.
  - **Done:** merged or closed.
- **Issues:** `gh issue list --repo MalekAhmed01/daftar-malek --label <label>`; labels include `bug`, `enhancement`,
  `needs-design`, `idea`, `review-fix`, `accessibility`, `performance`, `chore`, `documentation`.
- **Ideas and discussion** start in the planning Google Doc («دفتر مالك: قايمة الفيتشرز والتاسكات»). Once agreed, an item becomes an
  issue on the board.
- Issues are public. Keep money figures, journal content, real names and private links out of them, and write "details in the
  planning doc" instead. Only an admin can delete an issue.
- Moving cards needs the `project` scope on your `gh` login (`gh auth refresh -s project`); otherwise ask a human to move them.

## Working on a task

Steps in order (details in `CONTRIBUTING.md`):

1. Take an issue from **Ready** (`gh issue view <n>`), assign yourself, and move its card to **In progress**. If there is no issue,
   write the goal and a "Done when" list first and open one.
2. Plan in `.claude/tasks/YYYY-MM-DD_<short-name>.md` (git-ignored): the goal, "Done when", the files involved, rejected options.
3. Branch from `main` (a `git worktree` beside the main checkout is best, so `main` stays clean).
4. Build test-first (rule 4). Keep changes small: no drive-by refactors, no new abstractions without need.
5. Run the relevant tests locally, then let CI run the whole list on the PR.
6. Run the `full-review` skill (8 dimensions) on the branch and fix what it finds, test-first.
7. Open the PR with the template: what changed, how it was checked, screenshots for UI changes, the preview link. Put
   `Closes #<n>` in the PR body, so merging closes the issue and moves the card to **Done**.
8. Stop. A human merges.

## How to change the app

- **A new feature or fix in the page:** edit the files in `dev/src/` directly: markup in `index.html`, styles in `css/`, script in
  the `js/NN_<feature>.js` file it belongs to (all script files share one global scope and are joined in name order). Code only
  for Malek's own copies goes in a `*.owner.js` file or on a line starting with `@@owner@@` (`dev/README.md` explains the markers).
- **User-facing text** is Egyptian Arabic, in the app's existing tone. Check RTL, long titles, a 400px phone, dark mode, empty and
  error states, and keyboard use.
- **A new feature is announced:** add a release at the end of `NEWS` in `dev/src/js/26_news.js` in the same PR (what it is and where to
  find it, in Egyptian Arabic). Every account then gets it once as a notification. `t_whatsnew` fails when a new `CHANGELOG.md` day has
  no release; a day with nothing for users says `<!-- no-news -->` under its heading.
- **Anything that goes into HTML** passes through `esc()`, including values you think are safe (ids, colours, dates).
  Links from data must be checked (see `okScriptUrl`).
- **Storage** goes through `db.collection(...).doc(...)` (GitHub store in `dev/src/js/31_github_store.js`, Supabase store in
  `dev/patch_beta.py`); never touch `localStorage` keys of another build.

## Tests

- Setup and commands: `dev/README.md` → Tests. Whole list: `sh dev/tests/suite.sh`; some tests: `sh dev/tests/suite.sh t_fold t_days`.
- Every test browser runs at 12:00 Cairo time on today's Cairo date (`dev/tests/testclock.py`). In a test, take "today" from
  `testclock.today()`, never `datetime.date.today()`.
- Test data is synthetic (`dev/tests/make_fixtures.py`). A test that needs a document adds it there with invented content, and
  must not depend on the day of the week or the hour.
- Tests run several at once (`JOBS`), so wait for results instead of fixed sleeps, and never write a file another test reads.
- New test files are named `t_<feature>.py` and are added to the `LIST` in `dev/tests/suite.sh`.
- Do not run two `suite.sh` at once in one checkout (builds and fixtures are shared files). Use a separate worktree.

## CI and deploy

- `ci.yml`: every PR runs the whole list over 4 parallel jobs, 4 tests at a time in each; docs-only PRs skip the tests. The
  required check is `tests`.
- `preview.yml`: every PR gets a trial build at `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/` (test data
  branch, never real data). Use it to try a change for real before merging.
- `deploy.yml`: after CI passes on `main`, builds `/`, `/test/`, `/beta/`, `/space/` and publishes them to `gh-pages`.
