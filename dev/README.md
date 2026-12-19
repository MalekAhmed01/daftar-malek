# Daftar (دفتر) — developer guide

A single-page Arabic (RTL) task/notes app. The whole app ships as ONE static HTML file. There is no framework and no bundler:
the page is kept as plain HTML, CSS and JS files in `dev/src/`, and `dev/build.py` joins them into one file.

## Layout of this repo

| Path | What it is |
|---|---|
| `index.html`, `manifest.webmanifest`, `icon-*.png` (repo root) | The LIVE app (GitHub Pages). **Owner-only. Do not edit by hand.** |
| `test/` | The TRIAL build. This is where changes are tried first. |
| `beta/` | Friends' beta (Supabase backend). Owner-only for now. |
| `dev/` | **The source. Work here.** |

Inside `dev/`:

- `src/` — **the app's source. Edit these files directly.**
  - `index.html` — the page markup. `@@css/base.css@@`, `@@css/app.css@@` and `@@js@@` mark where the stylesheets and the script go.
  - `css/base.css`, `css/app.css` — the two stylesheets (`app.css` holds the feature styles; later rules win, as in any stylesheet).
  - `js/NN_<feature>.js` — the script, one file per feature, joined in name order into one `<script>`. They share one global
    scope, so a function in `08_today.js` can call one in `01_core.js`. A new feature goes in the file it belongs to, or in a new
    file numbered where it should run.
  - `js/*.owner.js` — only in Malek's own copies (the live notebook with `DAFTAR_OWN=1`, and the trial copy); never in the beta.
  - A line in any `src/` file can start with `@@owner@@` (owner and trial builds only), `@@test@@` (trial build only) or
    `@@notest@@` (every build except trial). The marker is removed from the output.
  - `js/02_meet.js` ends with a `module.exports` line so `tests/meet_t.js` can load it in node; `build.py` drops that line.
- `build.py` — joins `src/` into one HTML fragment; `build.sh` wraps it (`build.sh OUT [test]`).
- `patch_stage.py`, `patch_demo.py`, `patch_beta.py` — turn the built page into the trial copy, the demo and the friends' beta
  (their own storage, data source and names). These still use `rep(old, new)`, which fails the build unless `old` appears exactly once.
- `pwa/` — icons and manifests.
- `tests/` — Playwright tests (Python). `t_*.py` are the feature tests, `harness.py` is the shared browser harness.

## Build

```sh
cd dev
./build.sh stage.html test          # trial build (adds the trial banner)
./build.sh site.html                # live build without the owner's extras (what the demo and beta start from)
DAFTAR_OWN=1 ./build.sh own.html    # Malek's own notebook (adds src/js/*.owner.js and the sleep script link)
python3 wrap.py stage.html stage_full.html   # wrap fragment into a full page
```

Open `stage_full.html` in a browser. Generated files (`*_full.html`, `stage.html`, `site.html`) are git-ignored.

## Tests

```sh
cd dev/tests
pip install 'playwright>=1.45' && playwright install chromium   # 1.45 or newer: the tests use its clock API
mkdir -p npmm && (cd npmm && npm init -y >/dev/null && npm i mammoth@1.8.0 axe-core@4.10.2)   # mammoth stubs a CDN script; axe-core is used by t_habits and t_money
python3 make_fixtures.py        # writes SYNTHETIC data into tests/db_live and four sample files (git-ignored)
python3 t_eventlog.py           # one test (needs ../stage_full.html: run `sh build_pages.sh` in dev/ first)
sh suite.sh                     # builds every page, then runs the main list
sh suite.sh t_fold t_days       # only these
STRICT=1 sh suite.sh            # a skipped test counts as a failure
PYTHON=/path/to/python T=180 sh suite.sh   # another interpreter, per-test timeout in seconds
JOBS=4 sh suite.sh              # 4 tests at once (about one per CPU core); lines then come in finishing order
```

- `suite.sh` first runs `build_pages.sh` (trial, live, demo and beta pages; all git-ignored names), so tests never run on a stale page. `NO_BUILD=1` skips it.
- `JOBS` is safe because every test has its own browser and in-page fakes, and `suite.sh` refreshes the fixtures once before
  starting. A test must therefore not write a file another test reads, and must wait for a result (`wait_for_function`, a locator)
  rather than sleep a fixed time: under load a fixed sleep is too short.
- A test passes only when it exits 0 and prints `0 failures`. A crash, a timeout or a missing file is reported as a failure with its last output lines, and `suite.sh` exits 1 when anything failed. Skipped tests are listed by name at the end and are not counted as passed.
- `suite.sh` needs `node` (meeting-parser test) and GNU `timeout` (macOS: `brew install coreutils`).
- `testclock.py` starts every test browser at 12:00 Cairo time on today's Cairo date, whatever zone your machine is in. The app changes with the hour (the end-of-day sheet opens by itself from 21:00 to 05:00), so the result must not depend on when or where you run. Fixtures are regenerated when the day changes or `make_fixtures.py` is edited. In a test, take "today" from `testclock.today()`, never from `datetime.date.today()`.
- Fixtures: all data is invented. Some tests address fixed ids (`d1018-3`, `s04`, `pj-site`, ...); `make_fixtures.py` creates them and says which test needs each. Add your own cases there, never real names or real data.
- `t_ios.py` needs WebKit: `playwright install webkit` plus its system libraries (`playwright install-deps webkit`, needs sudo). Without them it prints `SKIP`; with `STRICT=1` that fails the run.
- Screenshots go to git-ignored places (`tests/*.png`, `tests/out/`). `SHOTS_DIR=shots python3 t_content.py` refreshes the tracked reference images on purpose.

- Do not start a run just before midnight Cairo time, and do not run two `suite.sh` at once in the same checkout: the build and the fixtures are shared files.
- Some tests put a fake Apps Script URL into the served page, because the build reads the real ones from private files (`dev/appscript/*.txt`) that are not in the repo.

Tests talk to an in-memory fake GitHub/Supabase (`gh_mock.py`, `sb_mock.py`); nothing real is touched.

## CI, previews and deploy (GitHub Actions)

- **CI** (`.github/workflows/ci.yml`): on every pull request and every push to `main`/`dev`, builds every page and runs the whole
  list with `STRICT=1`, split over 4 parallel jobs (`SHARD=k/4`), each running 4 tests at once (`JOBS=4`) inside Microsoft's
  Playwright image (`mcr.microsoft.com/playwright/python`, same version as the pip package, browsers preinstalled). When every
  changed file is docs (`*.md`, `LICENSE`, issue/PR templates, `CODEOWNERS`), the test jobs are skipped. The required check is the
  job named `tests`; it passes when every shard passed or the change is docs only. Bumping Playwright means changing the version in
  both the image tag and the `pip install` line.
- **Preview** (`preview.yml`): every pull request from this repo gets a trial build at
  `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/` (data from the `test` branch of the data repo, its own browser
  storage). It is removed when the pull request closes. Pull requests from forks get no preview.
- **Deploy** (`deploy.yml`): after CI passes on a push to `main`, builds the site with `sh build_site.sh site` and publishes it to the
  `gh-pages` branch: `/` (live), `/test/` (trial copy), `/beta/` (friends' beta); `/demo/` is kept as it was and `/pr-preview/` is
  left to the preview job. A smoke check (`tests/site_smoke.py`) must pass first.
- **Private inputs** come from repository secrets: `APPSCRIPT_DEMO_URL`, `APPSCRIPT_SLEEP_URL` (written to `dev/appscript/*.txt`, which
  is git-ignored) and `DAFTAR_SB_URL`, `DAFTAR_SB_KEY` (the beta's Supabase project).
- **Version id:** `NV_ID` is a hash of the finished page (`wrap.py`), so rebuilding an unchanged page does not show «نسخة جديدة».
- Build the deployable site locally: `sh build_site.sh /tmp/site` (add `preview` for one trial build), then
  `python3 tests/site_smoke.py /tmp/site`.
- GitHub Pages must be set to serve the `gh-pages` branch (Settings → Pages); until then the old built files on `main` are served.

## Data

The app stores user data in a **separate private GitHub repo** through a token the user pastes in Settings. That data is
never in this repo and you will not have it. Use your own sandbox: either the synthetic fixtures above, or create your
own private data repo and token for your own test copy.

## Workflow (everything through branches + PRs)

1. Start from an issue in the **Ready** column of the [Daftar roadmap](https://github.com/users/mwarith/projects/1) board (or open one with the goal and a "Done when" list).
2. `git switch -c feat/short-name origin/main` (or `fix/…`, `docs/…`, `chore/…`). A `git worktree` keeps `main` clean.
3. Build test-first: a failing test, the smallest fix, then clean up. Run the relevant tests locally.
4. Before the PR: run the `full-review` skill and fix what it finds.
5. Open a PR into `main` with the template. CI runs the whole list; the PR gets a preview link to try it for real.
6. A human merges when `tests` is green. Merging deploys `/`, `/test/` and `/beta/` automatically.

Rules (full list in `CLAUDE.md` and `CONTRIBUTING.md`): never push directly to `main`; never commit tokens, keys, real names or
real user data; do not edit the built files (`index.html`, `test/`, `beta/`) by hand; update this README in the same PR as any
change to a command, path, setting or behaviour.
