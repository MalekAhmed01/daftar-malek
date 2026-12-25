---
name: full-review
description: Daftar's "full review" of a branch or pull request on exactly eight dimensions — security, best practices, correctness, performance, code redundancy, tests, failure modes and observability, usability and UI/UX — by three independent reviewers, then verification of every finding. Use when the user says "full review", "review this PR", or before opening a PR.
---

# Full review

"Full review" always means these eight dimensions. Cover all eight every time and report each by name, including the ones with
no findings.

| # | Dimension | What it checks in Daftar |
|---|-----------|--------------------------|
| 1 | **Security** | Anything that reaches HTML without `esc()` (ids, colours, dates included); links from data used without a check; keys in URLs or logs; anything that could leak the GitHub token in `localStorage` (same origin for live, test, beta and previews); Supabase rules (`supabase/beta/schema.sql`); real data, names or secrets added to this public repo. |
| 2 | **Best practices** | The repo's rules: `CLAUDE.md`, `CONTRIBUTING.md`, `docs/code-rules.md`, `docs/design-rules.md`, `docs/development.md`, and the conventions of the code around the change (the right `src/js/NN_*.js` file, `@@owner@@`/`.owner.js` for owner-only code, `rep()` anchors in `patch_stage/demo/beta.py`, simple Arabic copy, #101). Docs in sync: README, a file in `changes/`, workflow secrets. |
| 3 | **Correctness** | Wrong logic and edge cases: empty, whitespace and very long input; duplicates; deleting or renaming while in use; midnight, daylight-saving days and repeating tasks; Arabic text matching; two tabs or two devices editing; offline then online; an old open tab meeting newer data. Check the issue's "Done when" list item by item. |
| 4 | **Performance** | Work per render or per row that scans all tasks; extra renders per action; extra GitHub or Supabase requests; work in hidden tabs; unbounded caches. |
| 5 | **Code redundancy** | A helper that already exists (date helpers, `esc`, store calls), dead code (the old patch chain left some), two names for one thing. Point to the code to reuse. |
| 6 | **Tests** | Each behaviour change has a test that fails without it (revert the change and watch it fail when unsure); assertions on the backend (`pg.gh`, the Supabase mock) or the DOM, not only on in-memory arrays; no dependence on the hour, the day of the week or other tests; new tests are in `suite.sh`. |
| 7 | **Failure modes and observability** | Make every network or storage call fail (401, 403, 404, 409, 422, 429, 5xx, timeout, full `localStorage`): fail open or closed? Is data lost silently? Does the status pill or a toast tell the user? No "saved" while nothing was saved. |
| 8 | **Usability and UI/UX** | Empty, loading and error states; RTL and mixed Latin text; a 400px phone and a laptop; dark mode; long titles; keyboard and focus; 44px touch targets; copy a user understands; a change the user cannot find or undo. Try it on the PR preview. A diff with nothing user-facing gets "no user-facing change". |

## Optional tools

Use them when they are installed (see `CONTRIBUTING.md`); the review works without them:
- `mattpocock-skills:tdd` and `mattpocock-skills:code-review` for dimensions 2, 3 and 6.
- gstack `/cso --diff` for dimension 1 when the diff touches storage, login, imports or links.
- gstack `/design-review` or `/qa` on the PR preview for dimension 8.
Report a tool that could not run as not run.

## Steps

1. **Fix the scope.** `git fetch origin`; review only `git diff origin/<base>...HEAD` (the base is the PR's base, usually `main`).
   Save the diff to a file. Read the issue and the plan in `.claude/tasks/` first.
2. **Three independent reviewers**, run in parallel as subagents. Each covers all eight dimensions alone and does not see the
   others. Each starts from a different lens:
   - **A, plain:** a straight review of the diff, then a search for other places the same bug pattern exists that the change missed.
   - **B, user and on-call:** the 6–8 most natural things a user does that touch the change, traced through every state; then
     what the user sees when GitHub, Supabase or the network fails.
   - **C, line by line:** every changed function read adversarially (what input or timing breaks this line?); old vs new
     behaviour of every path the change touches; each new test checked to fail without its fix.
   A tiny change (about 30 lines, one file, no new behaviour) may use one reviewer.
3. **Brief them:** the diff file, the issue's "Done when", the lens. Read only: no edits, commits or pushes. Each returns, per
   dimension, `file:line — problem — failure scenario — fix — severity (high/medium/low)` or "no findings".
4. **Merge and verify.** Pool the reports, merge duplicates (note which reviewers raised each), and verify every finding
   against the code yourself. Prove behaviour claims with a test or a small probe when you can. Mark each accepted or rejected
   with a one-line reason.
5. **Fix** accepted findings test-first on the same branch, unless the user asked only for a review (then report and ask).
6. **Check.** Rebuild (`sh scripts/build_pages.sh`) and run the affected tests; CI runs the whole list on the PR.
7. **Record** a "Full review" section in the plan file: per dimension, findings, what was fixed, what was not and why.
8. **Report** one short block per dimension in the order above: findings, fixed, not fixed (with reason), then check results.

## Rules

- All eight dimensions, every time. A dimension with no findings still gets a line.
- A check that could not run is reported as not run, never as passed.
- Do not merge as part of a review.
