---
name: new-task
description: The Daftar workflow from a task to an open pull request: read the issue, plan, branch from main, build test-first, test, full review, open the PR, stop. Use when starting any change in this repo (an issue, a bug, a feature, "let's add X", "fix Y").
---

# New task

Steps in order. Do not skip one; say so if one cannot be done.

1. **Read the task.** `gh issue view <n>` for an issue. With no issue, write the goal and a "Done when" list and confirm them
   with the user before coding.
2. **Learn what it touches.** Find the code involved (grep the built page `dev/stage_full.html` for the final code, then map it
   back to its `dev/` source). Tell the user in a few lines: the problem, the files, the approach, the risks.
3. **Plan.** Write `.claude/tasks/YYYY-MM-DD_<short-name>.md` (git-ignored): goal, "Done when", files, approach, options you
   rejected and why. Keep research there, not in the issue.
4. **Branch.** `git fetch origin && git worktree add ../daftar-<short-name> -b <feat|fix|docs|chore>/<short-name> origin/main`.
   Work in that worktree; the main checkout stays on `main`.
5. **Build test-first.** For each behaviour: write `dev/tests/t_<feature>.py` (harness: `from harness import *`), run it, see it
   fail for the right reason, make the smallest change (a new part in `dev/v3parts/` that sorts last), rebuild with
   `sh dev/build_pages.sh`, see it pass, clean up. Keep it small: one or two focused tests per behaviour, reuse helpers, no new
   abstractions. Synthetic data only; "today" from `testclock.today()`.
6. **Test.** Run the new tests and the ones near the change: `sh dev/tests/suite.sh t_<a> t_<b>`. Add new tests to `LIST` in
   `dev/tests/suite.sh`. For UI changes take screenshots (phone 400px and laptop; dark mode, RTL, long text when relevant).
7. **Full review.** Run the `full-review` skill on the branch. Fix accepted findings test-first; record them in the plan file.
8. **Docs.** Update `dev/README.md` for any command, path, setting or behaviour change, and `CHANGELOG.md` for user-visible ones.
9. **Open the PR.** Push the branch and open a PR into `main` with the template (`.github/pull_request_template.md`): what and
   why, how it was checked, screenshots. CI runs the whole list; the PR gets a preview at
   `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/`.
10. **Stop.** Report the PR link, the CI state and anything not verified. A human merges. Later fixes go into the same PR.

## Never

- Push to `main`; edit built files; commit tokens, keys, private links, real names or real data (`CLAUDE.md` → Hard rules).
- Weaken a test to make it pass. Report a test that cannot pass with its evidence instead.
