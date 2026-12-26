# Security

## Reporting a problem

Do not open a public issue for a security problem. Contact the owner (@MalekAhmed01) privately, or use GitHub's
"Report a vulnerability" on the Security tab if it is enabled.

## What must never be in this repo

This repository is **public**. Never commit, and never paste into an issue, PR or comment:

- GitHub tokens, Supabase secret keys, AI provider keys, passwords.
- The private Apps Script links (`appscript/*.txt`, git-ignored).
- Real user data: tasks, notes, journal, money (`tests/db_live/` is git-ignored; tests use synthetic fixtures only).
- Real names of people or clients.

Values the published page needs (Supabase URL and publishable key, Apps Script links) live in repository **secrets** and are
written into the page only by the deploy workflow.

If a secret was committed: revoke it first (the history is public and may already be copied), then remove it.

## Rules for code

- Everything that goes into HTML passes through `esc()`, including ids, colours and dates read from data.
- Links read from data are checked before use (for example `okScriptUrl` for Apps Script).
- Keys travel in headers, not in URLs.
- Each build keeps its own `localStorage` keys (the trial copy and each preview put `trial:` and their own address before every name).
- The trial copy and pull-request previews keep invented rows in the visitor's browser. They have no key and no Supabase project, and their policy refuses GitHub.
