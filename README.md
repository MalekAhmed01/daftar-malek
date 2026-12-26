# Daftar Malek

Malek's daily task notebook: today's tasks and subtasks, projects, courses and books, clients, Pomodoro, notes and journal, and a weekly review. The app itself is in Arabic (right-to-left).

- **Site:** https://malekahmed01.github.io/daftar-malek/ (sign in with an account; a trial copy with invented data, no sign-in, at `/test/`)
- **Code:** one page (HTML, CSS and JavaScript, no libraries), built from the source in `src/`.
- **Data:** not in this repository. It lives in Supabase, with one account per user. The older notebook at `/old/` keeps its data in a private repository (`daftar-malek-data`) and reaches it with a key stored only in the owner's browser.

## For developers

| File | What it covers |
|---|---|
| [`docs/development.md`](docs/development.md) | Build, tests and deploy guide |
| [`docs/code-rules.md`](docs/code-rules.md) | Rules for the code, from mistakes that came back |
| [`docs/design-rules.md`](docs/design-rules.md) | Rules for screens, messages and the phone |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to take a change from issue to pull request |
| [`CLAUDE.md`](CLAUDE.md) | Rules for any AI agent working in the repository |
| [`SECURITY.md`](SECURITY.md) | Secrets and data, and how to report a vulnerability |
| [`CHANGELOG.md`](CHANGELOG.md) | Notable changes, in order |

Work is tracked on the [Daftar roadmap board](https://github.com/users/mwarith/projects/1).

## Changing and deploying

- Every change goes on a new branch from `main`, then a pull request. Never push directly to `main`.
- Every pull request runs the tests automatically and gets a preview at `/pr-preview/pr-<number>/`: the same page as `/`, with invented data kept in your browser.
- After a merge to `main`, GitHub Actions builds the site and the trial copy, and deploys them to `gh-pages`.

## Data format

Each collection is one JSON file in `data/` inside the data repository: `tasks`, `notes`, `routine`, `clients`, `focus`, `settings`, `config` and others. Each file is an object of the form `{"<id>": {...}}`.

## License

Copyright (c) 2026 Malek Ahmed. All rights reserved.
The code is published for use through the site only. No permission is granted to copy, modify, redistribute, sell or reuse this code, or use it in another service, without written permission from the owner.
