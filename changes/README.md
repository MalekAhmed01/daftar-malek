# changes/

One small file for every pull request that changes the app. Because each has its own file, two pull requests never conflict here.

**Name:** `YYYY-MM-DD-short-name.md` (today's date, lowercase English letters, digits and `-`).

**Inside:** first what changed, in English, for developers. Then what is new for users, in simple Arabic (#101), one sentence per line: what it is
and where to find it. `build.py` puts those lines in «جديد في دفترك», and every account sees them once.

```md
- **Undo for team tasks.** Adding a task from the team page can be taken back. (#94)

## news
- لو ضفت تاسك من صفحة الفريق، تقدر ترجع فيه من الرسالة اللي تحت.
```

- Only for Malek's own copies (not the friends' beta): write `## news: owner`.
- Keep the name after merging: it is the release's id, so a renamed file is shown to everyone again.
- Nothing a user would notice: instead of the news part, write one line, `no news: why`.

The build stops with the file's name when something here is not right, and CI fails when a pull request changes `src/` or `scripts/patch_*.py`
without a file here. Changes from before 23 Dec 2026 are in `CHANGELOG.md`.
