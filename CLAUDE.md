# CLAUDE.md

Rules for AI coding agents (Claude Code and others) working in this repo. Humans: see `CONTRIBUTING.md` and `docs/development.md`.

## The project in one paragraph

Daftar (دفتر) is a single-page Arabic (RTL) tasks and notes app that ships as **one static HTML file**. There is no framework
and no bundler: the source is plain files in `src/` (`index.html`, `css/*.css`, `js/NN_<feature>.js`), and `scripts/build.py`
joins them into one page. `scripts/patch_demo.py` and `patch_beta.py` then make the page with accounts, and `patch_trial.py` the trial copy of it.
Data lives in Supabase, one account per user (`/`, called the beta in the source), or in the owner's private GitHub repo (`/old/`).
Full guide: `docs/development.md`.

## Hard rules

1. **This repo is public.** Never commit or paste into a PR, issue or comment: tokens, keys, passwords, real names of people or
   clients, real user data (`tests/db_live/` is git-ignored for this reason), or the private links in `appscript/`.
   Move changes as specific files you have looked at, never by copying a whole folder from someone's machine.
2. **Never push to `main`.** Every change is a short-lived branch (`feat/…`, `fix/…`, `docs/…`, `chore/…`) cut from `main`,
   then a pull request into `main`. The `main` ruleset requires a PR and a green `tests` check.
3. **Never commit or hand-edit built pages** (`build/`, the `gh-pages` branch). The deploy
   workflow builds and publishes the site; merging into `main` is what changes production.
4. **Test-first.** For every behaviour you change: write a test, run it, see it fail for the right reason, then fix, then see it
   pass. If unsure a test really guards the fix, revert the fix and watch the test fail. Never weaken or delete an assertion to
   make a test pass; if a test encodes wrong behaviour, change it and say exactly why in the PR.
5. **Update the docs in the same PR.** Any change to a command, path, setting, secret, workflow or user-visible behaviour also
   updates `docs/development.md` (and this file when a rule changes).
6. **Ask before anything outward-facing or hard to undo:** merging, pushing to someone else's branch, changing repository
   settings, deleting branches or data.
7. **Commits and pull requests are in English:** commit messages, PR titles and PR descriptions. Name a button or a message by what it
   does ("the Save button"), not by its Arabic label. Arabic only when it is needed: the change is about that exact text, or the reader
   has to type or search for it; then say in English what it means. The app's own text and the `## news` lines in `changes/` stay in Arabic.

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

- **Read first:** `docs/code-rules.md` before changing `src/js/` or `scripts/patch_*.py`, and `docs/design-rules.md` before anything the user sees.
  Both are short lists of mistakes that kept coming back. The ones that lost work most often:
  - never write a stored document whole (`update`, `patch` or `create`, not `.set()`);
  - "not loaded" is not "does not exist";
  - after an `await`, check that the same thing is still open;
  - what is typed lives in a variable, not only in its box;
  - save the new one before deleting the old one;
  - it has to work, and be tested, in both stores (GitHub and Supabase).
- **A new feature or fix in the page:** edit the files in `src/` directly: markup in `index.html`, styles in `css/`, script in
  the `js/NN_<feature>.js` file it belongs to (all script files share one global scope and are joined in name order). Code only
  for Malek's own copies goes in a `*.owner.js` file or on a line starting with `@@owner@@` (`docs/development.md` explains the markers).
- **User-facing text** is simple Arabic that both an Egyptian and a Gulf user understand (decision on #101): no colloquial words, no heavy
  classical Arabic, buttons as verbal nouns (حفظ، حذف). The glossary is in issue #101. Much of the app is still in Egyptian Arabic until the
  one PR that moves it all, so do not rewrite other text in passing. Check RTL, long titles, a 400px phone, dark mode, empty and
  error states, and keyboard use.
- **Every change to the app has its own file in `changes/`** (`changes/README.md`): one line for developers, and what is new for users in
  simple Arabic under `## news`, or `no news: why`. The build adds the news lines to «جديد في دفترك». Do not add lines to `CHANGELOG.md`
  or `26_news.js`: every pull request used to conflict there.
- **Anything that goes into HTML** passes through `esc()`, including values you think are safe (ids, colours, dates).
  Links from data must be checked (see `okScriptUrl`).
- **Storage** goes through `db.collection(...).doc(...)` (GitHub store in `src/js/35_github_store.js`, Supabase store in
  `scripts/patch_beta.py`); never touch `localStorage` keys of another build.

## Tests

- Setup and commands: `docs/development.md` → Tests. Whole list: `sh tests/suite.sh`; some tests: `sh tests/suite.sh t_fold t_days`.
- Every test browser runs at 12:00 Cairo time on today's Cairo date (`tests/testclock.py`). In a test, take "today" from
  `testclock.today()`, never `datetime.date.today()`.
- Test data is synthetic (`tests/make_fixtures.py`). A test that needs a document adds it there with invented content, and
  must not depend on the day of the week or the hour.
- Tests run several at once (`JOBS`), so wait for results instead of fixed sleeps, and never write a file another test reads.
- New test files are named `t_<feature>.py` and are found by themselves.
- Do not run two `suite.sh` at once in one checkout (builds and fixtures are shared files). Use a separate worktree.

## CI and deploy

- `ci.yml`: every PR runs the whole list over 6 parallel jobs, 4 tests at a time in each; docs-only PRs skip the tests (`changes/` is not docs: it is in the page). The
  required check is `tests`.
- `preview.yml`: every PR gets a trial copy at `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/`: the page people use at `/`, with
  invented rows kept in the browser (no key, no Supabase, no data repo). Use it to try a change for real before merging.
- `deploy.yml`: after CI passes on `main`, builds `/` (accounts), `/old/` (data in GitHub), `/test/` and the redirects at `/beta/` and `/demo/`, and publishes them to `gh-pages`.
