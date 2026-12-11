# Daftar (دفتر) — developer guide

A single-page Arabic (RTL) task/notes app. The whole app ships as ONE static HTML file. There is no framework and no bundler:
a base page plus a chain of Python patch scripts that rewrite it.

## Layout of this repo

| Path | What it is |
|---|---|
| `index.html`, `manifest.webmanifest`, `icon-*.png` (repo root) | The LIVE app (GitHub Pages). **Owner-only. Do not edit by hand.** |
| `test/` | The TRIAL build. This is where changes are tried first. |
| `beta/` | Friends' beta (Supabase backend). Owner-only for now. |
| `dev/` | **The source. Work here.** |

Inside `dev/`:

- `original.html` — the base page.
- `patch_*.py` — run in order by `build.sh` (each reads the previous output, `rep(old,new)` asserts the text exists exactly once).
- `v3parts/*.py` — feature modules applied by `patch_v3.py` in **alphabetical order** (that is why names are `zzz…`: later = applied later). Add a new feature as a new file that sorts last.
- `js/`, `pwa/` — script snippets and icons/manifests.
- `tests/` — Playwright tests (Python). `t_*.py` are the feature tests, `harness.py` is the shared browser harness.

## Build

```sh
cd dev
./build.sh stage.html test          # trial build (adds the trial banner)
python3 wrap.py stage.html stage_full.html   # wrap fragment into a full page
```

Open `stage_full.html` in a browser. Generated files (`*_full.html`, `stage.html`, `site.html`) are git-ignored.

## Tests

```sh
cd dev/tests
pip install playwright && playwright install chromium
mkdir -p npmm && (cd npmm && npm init -y >/dev/null && npm i mammoth@1.8.0)   # used to stub a CDN script
python3 make_fixtures.py        # writes SYNTHETIC data into tests/db_live (git-ignored)
python3 t_eventlog.py           # one test
sh suite.sh                     # the main list
```

Tests talk to an in-memory fake GitHub/Supabase (`gh_mock.py`, `sb_mock.py`); nothing real is touched.
**Known state:** some tests were written against a private data set and still expect specific task ids/titles
(`d1018-3`, etc.) or prebuilt `beta`/`demo`/`site` pages. They fail on the synthetic data until you extend
`make_fixtures.py` or point them at the right build. Fixing those is a good first task.

## Data

The app stores user data in a **separate private GitHub repo** through a token the user pastes in Settings. That data is
never in this repo and you will not have it. Use your own sandbox: either the synthetic fixtures above, or create your
own private data repo and token for your own test copy.

## Workflow (everything through branches + PRs)

1. `git switch -c feat/short-name` (or `fix/short-name`) from `main`.
2. Change code in `dev/`, run the relevant tests, build and look at it.
3. Open a PR to `main`. Describe what changed and how you checked it.
4. The owner reviews and merges. The owner publishes to `test/`, then to beta/live.

Rules: never push directly to `main`; never commit tokens, keys, real names or real user data; do not edit the built
files (`index.html`, `test/index.html`, `beta/index.html`) by hand — they are build output.
