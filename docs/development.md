# Daftar (دفتر) — developer guide

A single-page Arabic (RTL) task/notes app. The whole app ships as ONE static HTML file. There is no framework and no bundler:
the page is kept as plain HTML, CSS and JS files in `src/`, and `scripts/build.py` joins them into one file.

## Layout of this repo

| Path | What it is |
|---|---|
| `src/` | **The app. Work here.** `index.html`, `css/`, `js/`, plus `share/` (the shared-countdown page) and `pwa/` (icons, manifests) |
| `tests/` | Playwright tests (Python). `t_*.py` are the feature tests, `harness.py` the shared browser harness |
| `scripts/` | Build and deploy: `build.py`, `build_pages.sh`, `build_site.sh`, and the `patch_*.py` that make the page with accounts (called the beta) and the trial copy |
| `scripts/sb_backup.py`, `scripts/templates/` | Backup, restore and compare one account (rows and files), and the nightly workflow for the private data repo |
| `supabase/beta/` | The beta's database: `schema.sql`, then `storage.sql` (the bucket for files), run by hand, and their tests `rls_test.sql` and `storage_test.sql` |
| `supabase/space/` | The shared space's database (#115), run by hand. See "Shared space" below |
| `changes/` | One file per change: a line for developers and the news for users |
| `docs/` | This guide |
| `build/` | Built pages. Git-ignored; made by `scripts/build_pages.sh` |
| `appscript/` | Private Apps Script links on the owner's machine. Git-ignored, never committed |

The published site is not on `main`: the deploy workflow builds it and puts it on the `gh-pages` branch.

**Coming from before 23 Dec 2026** (everything was in `dev/`): move `dev/appscript/` to `appscript/`, install `tests/npmm` again (see Tests), then
delete what is left of `dev/`. On an open branch, merge `main`: git moves your files, and CI says when one stayed in `dev/`. In tests,
`../stage_full.html` is now `../build/stage_full.html`.

In more detail:

- `src/` — **the app's source. Edit these files directly.**
  - `index.html` — the page markup. `@@css/base.css@@`, `@@css/app.css@@` and `@@js@@` mark where the stylesheets and the script go.
  - `css/base.css`, `css/app.css` — the two stylesheets (`app.css` holds the feature styles; later rules win, as in any stylesheet).
    **Colours live only at the top of `base.css`:** «ميرمية» (default) and «رمل» (`data-look="sand"` on `<html>`), each in light and dark. Use the
    variables (`--accent`, `--accent-soft`, `--red`…), never a colour code, and never let a colour be the only sign of something. The look is
    kept in `localStorage` (`daftar-look`), like light/dark (`daftar-theme`). Dark is black, or «جرافيت» (`data-dark="graphite"`, `daftar-dark`): surfaces and text only, checked by `tests/t_dark_graphite.py`. Text sizes are 12, 13, 15, 17, 20 and 26px; larger is for big
    numbers only. The countdown posters keep their own pens. `tests/t_colors.py` checks the colours, their contrast and the sizes.
    **The look goes on before the page is drawn:** a small script at the top of `index.html` (`<script id="look">`) holds the three keys, reads them and marks `<html>`.
    The trial and accounts copies put their own storage (`LS`) in it, so it has to stay the first script. Everything else is in `21_theme.js`.
    The font's link comes after the styles: the page is drawn in its own colours while a slow font is still on its way.
    **The light/dark switch** (`data-theme-flip`) is on every page: beside the title from 960px, with the round buttons under it, like the search button.
    It writes the same setting as Settings. A press goes to the opposite of what is on screen, and a second press brings back the setting from
    before (or «تلقائي», when the page was opened since then and the device shows that look), so trying it does not stop the page from following the device. It does not call `render()`, does not take the cursor, and is
    not a press «outside» for what closes on one, so nothing typed is lost. A new page without the header needs its own: add the button and call `themePaint()`.
    Windows over the page (sign-in, a task, a note on a phone, the first-run card, the tour) have none, and the book reader has its own three papers. Tests: `t_theme_switch.py`.
    **One filled button in a page:** `.btn.primary` (`.ct-btn.pri` in content) is for the page's main action only; when a form or a bar opens with its
    own, the other turns plain (`tests/t_main_action.py`). The side panel and windows over the page count on their own. Nothing floats over the page on a computer: the assistant is in the header.
  - `js/NN_<feature>.js` — the script, one file per feature (two-digit number, lowercase name), joined in name order into one
    `<script>`. A new feature goes in the file it belongs to, or in a new file with a free number (see
    `code-rules.md`); do not renumber files. Every file must end with a newline.
  - **The files share one global scope, and the order matters.** Much of the code came from the old patch chain, which added
    features by wrapping an earlier function: `{const _o=openEditor;openEditor=function(...){...;_o(...)}}`. Do not add new wrappers. Some wrappers sit in
    a file before the function they wrap (for example `openEditor` lives in `33_tasks_editor.js` and is wrapped in
    `14_layout_routes.js` and `21_theme.js`); that works only because `function` declarations are hoisted. So do not turn such a
    `function` into a `const`, and re-run the whole test list after moving code between files.
  - Some files still hold small pieces of other features where the old patches put them (for example `nightFix` is in
    `01_core.js`). Search all of `src/js/` before changing a helper.
  - `js/*.owner.js` — only in the notebook on GitHub (`DAFTAR_OWN=1`, and the tests' copy of it); never in the beta or the trial copy.
  - A line in any `src/` file can start with `@@owner@@` (owner and test builds only), `@@test@@` (test build only) or
    `@@notest@@` (every build except test). The marker is removed from the output. Any other `@@` stops the build with the
    file and line (write `"@"+"@"` in code that really needs it). `tests/t_build.py` checks that owner and test parts stay
    out of the plain build, the beta and the trial copy.
  - `js/02_meet.js` ends with a `module.exports` line so `tests/meet_t.js` can load it in node; `build.py` drops that line.
- `scripts/build.py` — joins `src/` into one HTML fragment and, for the tests' copy of the notebook on GitHub, runs `patch_stage.py`; `scripts/build.sh OUT [test]` calls it.
- `scripts/patch_demo.py`, `patch_beta.py`, `patch_trial.py` — one after the other, turn the built page into the demo, the page with accounts and the trial copy
  (their own storage, data source and names). `patch_stage.py` makes the notebook on GitHub that most tests open; it is not published. These still use `rep(old, new)`, which fails the build unless `old` appears exactly once.
- `src/js/31_date_picker.js` — the date and time picker. Write a plain `<input type="date">` or `type="time">` (with `min`/`max` if needed): on a
  computer it gets the notebook's picker and an Arabic value by itself, and still sends `input` and `change`; on a touch screen it stays the
  phone's own. After setting `.value` from code call `pkSync()`; to open it from a button use `if(pkOpen(input))return;` before `showPicker()`.
  Code that must not redraw while someone is in a field asks `focusEl()`, not `document.activeElement`: with the popup open the focus is in it.
  Tried in Chromium and WebKit, not in Firefox. A field where empty means nothing goes in `PK_KEEP`, so it has no «امسح».
- `src/share/countdown.html` + `scripts/build_share.py` — the shared-countdown page, published as `c/` next to every copy (`/c/`, `/old/c/`, `/test/c/`, and `/beta/c/` for links already shared,
  and in previews). It shows the countdown written after `#` in its address, or all of someone's on one page (`v:2`); nothing is stored or sent. It takes its date code
  from `src/js/29_countdown.js` (between `share:start` and `share:end`) its colours and small cards from `app.css` (between the same two marks), and carries the font
  (`src/share/readex-pro.woff2`, Readex Pro, OFL 1.1, cut down) inside itself. It shares an origin with
  the notebook, so its policy (CSP) allows only its own script and requests to its own site (`connect-src 'self'`): do not loosen it further.
  An open page asks for its own address every 15 minutes, and when you come back to it, and reloads when `share-version` changed.
- Pictures behind countdowns (`src/js/30_countdown_photo.js`; in an account they are in Supabase Storage) are kept in `files/cdn/<img>.jpg` of the data repo, and on the device in IndexedDB
  (`daftar-cdn`), where the big page on the same device reads them (`img-src blob:`). A shared link carries `mini`, a copy 16 dots wide, not the picture.

## Opening with no network (#42)

`src/pwa/sw.js` is a service worker published next to the `index.html` of every copy (`build_site.sh` copies it; `src/js/37_offline.js`
registers it). It keeps the page, the icons, the manifest and the fonts on the device.
- A kept page **opens at once**. The new one is fetched behind it and shows on the next open, or after «حدّث» on the «نسخة جديدة» bar, so after
  a deploy a device opens the older page once. An error answer (also 404, a bad publish) or half a page does not replace the kept one. With no kept page, or if the browser's cache
  storage fails, the request goes to the network. The «نسخة جديدة» check always goes to the network, and what it gets is kept. A deploy needs
  no version number in `sw.js`.
- When the kept page cannot be brought up to date (a moved page, below; a redirect; no room on the device), the worker keeps a note, `ask-first`:
  the next open asks the network first, and the kept page shows if it fails or takes more than 4 seconds. The kept page is never dropped.
- The same happens when the page was kept more than 7 days ago (`FRESH`, by the `Date` the server sent with it): a device that was closed for months must not
  start with a page of months ago.
- So **after a deploy an older page runs once more on each device, up to 7 days old**: a change to the database or to how data is written must work with every
  version of the last 7 days, and a broken publish needs two opens after the fix.
- After an upgrade in `src/vendor` (pdf.js, CodeMirror) the older page still asks for the older folder: keep that folder for a week.
- It answers for its own `index.html` only. `/old/`, `/test/`, `/beta/` and previews under the main folder are left to their own workers, and data
  calls (GitHub, Supabase) are never touched: what shows offline is what the store already keeps in this browser.
- A copy works offline after it was opened once with network; the fonts after the second time.
- A page with `<meta name="daftar-moved" ...>` near its top is shown but never kept: an address that only sends to another one must not replace the notebook a
  device keeps. This has to be on people's devices before such a page is published (#45). While a device keeps a
  notebook, that page is shown only when the address above it (`../`, where it sends) has arrived too: on a weak line the kept notebook opens.
- A pull request's preview registers no worker, so try this on `/test/`.
- **To switch it off**, make `build_site.sh` publish `src/pwa/sw-off.js` under the name `sw.js` (one line in `assets()`), and skip `t_offline`. Deleting the file leaves it running on people's devices.
- Tests: `t_offline.py`, against a local server. Other tests get no worker (`testclock.install` stubs `register`), because a worker's
  requests would pass their fake servers. A new test that opens the app on the faked github.io pages must call `testclock.install`.

## Build

```sh
sh scripts/build_pages.sh                       # every page the tests open, into build/
sh scripts/build.sh stage.html test             # only the tests' copy of the notebook on GitHub -> build/stage.html
sh scripts/build.sh site.html                   # plain build: no owner-only parts (what the demo and beta start from)
# DAFTAR_SB_URL=… DAFTAR_SB_KEY=… before any of them: with the shared clients (build_pages.sh gives stage.html an invented project)
DAFTAR_OWN=1 sh scripts/build.sh own.html       # Malek's own notebook (adds src/js/*.owner.js and the sleep script link)
```

Open `build/trial_full.html` in a browser, through a local server (`python3 -m http.server -d build`): it is the page people use, with invented rows and no sign-in.
The writing box and the PDF reader do not load there (their files come from the published site only): try those on the preview.
When `appscript/sleep_url.txt` exists, the owner and test builds (`own.html`, `stage.html`, and the deployed `/old/` page) carry that Apps Script link; the script itself still needs its key (`SLEEP_KEY`). Don't post these files.

### The page's Content-Security-Policy (#47)

`wrap.py` puts a `<meta http-equiv="Content-Security-Policy">` in every page, written by `scripts/csp.py`. Only the page's own two scripts
(the look at the top and the app, each named by its hash) and the pinned mammoth file run: no inline handlers (`onclick="..."`), no `javascript:` links, no `eval`.

- **A new outside address** (an API, a script, a font, an image host) has to be added in `scripts/csp.py`, or the browser refuses it.
  The Supabase address is read from the built page, so `DAFTAR_SB_URL` needs nothing extra.
- Images from other sites are not allowed (`img-src 'self' data: blob:`).
- A build stops when `DAFTAR_SB_URL` is not the project's address alone (`https://name.supabase.co`, no path), or the sleep or demo script link is
  not on the Apps Script hosts. The deploy also stops when `DAFTAR_SB_KEY` is empty.
- **What protects the key is that no other script runs, not the list of places.** Anyone can have a script on `script.google.com` or a repo on
  `api.github.com`, so a script that did run could send the key there. Do not loosen `script-src` because of `connect-src`.
- Every page under `malekahmed01.github.io` can read the browser storage of the others. Previews built before 25 Dec 2026 have no policy.
- A `<meta>` policy does not stop a link or a redirect from leaving the page, and cannot forbid being put in a frame (`frame-ancestors`); GitHub Pages sends no headers of ours.

## Tests

```sh
cd tests
pip install 'playwright>=1.45' && playwright install chromium   # 1.45 or newer: the tests use its clock API
mkdir -p npmm && (cd npmm && npm init -y >/dev/null && npm i mammoth@1.8.0 axe-core@4.10.2 @electric-sql/pglite@0.6.4)   # mammoth stubs a CDN script; axe-core checks accessibility; PGlite is a real Postgres inside node, for the t_space tests and t_storage_db
python3 make_fixtures.py        # writes SYNTHETIC data into tests/db_live and four sample files (git-ignored)
python3 t_eventlog.py           # one test (needs build/stage_full.html: run `sh ../scripts/build_pages.sh` first)
sh suite.sh                     # builds every page, then runs the main list
sh suite.sh t_fold t_days       # only these
STRICT=1 sh suite.sh            # a skipped test counts as a failure
PYTHON=/path/to/python T=180 sh suite.sh   # another interpreter, per-test timeout in seconds
JOBS=4 sh suite.sh              # 4 tests at once (about one per CPU core); lines then come in finishing order
```

- `suite.sh` first runs `build_pages.sh` (the notebook on GitHub, live, demo, beta and trial pages; all git-ignored names), so tests never run on a stale page. `NO_BUILD=1` skips it.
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
- Some tests put a fake Apps Script URL into the served page, because the build reads the real ones from private files (`appscript/*.txt`) that are not in the repo.

Tests talk to an in-memory fake GitHub/Supabase (`gh_mock.py`, `sb_mock.py`); nothing real is touched.

Pages are served under their real policy: `testcsp.py` (imported by `testclock.py`) recomputes the scripts' hashes (not for the `c/` page), because some tests edit the
script, and adds `'unsafe-eval'` (for `wait_for_function`) and the two font hosts in `connect-src` (for axe). A test with its own web
server passes the page through `testcsp.serve()`. A refusal reported in the console fails the test, on every page it opens (`testcsp.py` watches each new
page), unless the test sets `pg.csp_expected`. `t_csp` runs `stage_full.html`, the beta and the trial copy with the published bytes. Add axe with `pg.evaluate(AX)`; `add_script_tag` is refused.

## CI, previews and deploy (GitHub Actions)

- **CI** (`.github/workflows/ci.yml`): on every pull request and every push to `main`, builds every page and runs the whole
  list with `STRICT=1`, split over 6 parallel jobs of about the same length (`SHARD=k/6`, from the seconds in `tests/times.txt`), each running 4 tests at once (`JOBS=4`) inside Microsoft's
  Playwright image (`mcr.microsoft.com/playwright/python`, same version as the pip package, browsers preinstalled). When every
  changed file is docs (`*.md` outside `changes/`, which is part of the page, `LICENSE`, issue/PR templates, `CODEOWNERS`), the test jobs are skipped. The required check is the
  job named `tests`; it passes when every shard passed or the change is docs only. Bumping Playwright means changing the version in
  both the image tag and the `pip install` line.
- **Preview** (`preview.yml`): every pull request from this repo gets a trial copy (see below) at
  `https://malekahmed01.github.io/daftar-malek/pr-preview/pr-<N>/`. It is removed when the pull request closes. Pull requests from forks get no preview.
  GitHub sometimes does not run that removal (a newer job took its place in the queue for `gh-pages`, or the pull request was closed with conflicts), so every deploy
  also removes the previews of pull requests that are not open (`scripts/old_previews.sh`, test `t_old_previews.py`). To do it without a merge, run Deploy by hand on `main`.
- **Deploy** (`deploy.yml`): after CI passes on a push to `main`, builds the site with `sh scripts/build_site.sh site` and publishes it to the
  `gh-pages` branch (see «One address» below); publishing leaves `/pr-preview/` alone, and the last step removes the previews of pull requests that are not open (a warning when
  it could not: the next deploy tries again). A smoke check (`tests/site_smoke.py`) must pass first.
- **Private inputs** come from repository secrets: `APPSCRIPT_DEMO_URL`, `APPSCRIPT_SLEEP_URL` (written to `appscript/*.txt`, which
  is git-ignored) and `DAFTAR_SB_URL`, `DAFTAR_SB_KEY` (the Supabase project of the beta and of the shared clients).
- **Version id:** `NV_ID` is a hash of the finished page (`wrap.py`), so rebuilding an unchanged page does not show «نسخة جديدة».
- **News for users:** every pull request that changes the app adds one file to `changes/` (see its README); `build.py` puts its «## news» lines at `@@news@@` in
  `src/js/26_news.js`. After an update every account (own notebook, beta, each trial copy) sees them once. `config/app` remembers the newest release read
  (`seenRelease`) and which ones (`seenNews`), so one that lands after a newer one is still shown.
  In tests the harness marks it as read; `page(news=None)` opens a notebook that has not.
- Build the deployable site locally: `sh scripts/build_site.sh /tmp/site` (add `preview` for the trial copy alone), then
  `python3 tests/site_smoke.py /tmp/site`.
- GitHub Pages serves the `gh-pages` branch (Settings → Pages).

### The trial copy: `/test/` and previews (#45)

`scripts/patch_trial.py` takes the page people use at `/` and leaves out the server and the sign-in. Since 26 Dec 2026 it needs no GitHub key, no Supabase project and no
data repo, and its policy (`scripts/csp.py`) refuses both.

- **Its rows** are in IndexedDB. The store is the accounts' own (`SupabaseDB` in `patch_beta.py`: the queue, the tabs, the conflicts); only `sbFetch`, the one function that talks
  to Supabase, is another: it answers from the browser. **A change that asks the server for something new** (another table, filter or `rpc`) needs its answer there too (`TR_ASKS`), or the
  preview gets a 404.
- **It starts with the examples** of `patch_demo.py` (`DEMO_SEED`, `DEMO_EXTRA`), dated from the day it was first opened. The button in its bar deletes everything and brings them back.
- **Its names are its own.** Every use of `localStorage` and `indexedDB` in the page's script goes through `trLS` and `trDB`, which put `trial:<address>:` before the name, so `/test/`,
  each preview and the real notebook in the same browser never meet, whatever a change stores. Outside that script (`c/`, a test) use the full name. `sessionStorage` is not covered: it is the tab's.
- **What it does not have:** the shared clients, signing in, the welcome of a new account, the account window, sending feedback and the shared assistant (a free key of your own works). Test those with the fake Supabase (`tests/sb_mock.py`).
- **Before a pull request closes, press the start-over button in its preview** if you put a key of the assistant or a large file there: what was tried stays in your browser, and the page that
  can delete it is gone. Do not clear the whole site's data for this: that also deletes the PDFs of the real notebook's books, which have no other copy. The names to delete by hand start with `trial:`.
- Do not link your real Obsidian folder in a trial copy: it writes the journal's examples into your files. Use an empty folder.
- Tests: `t_trial.py` (`python3 t_trial.py own_names` runs one part). `site_smoke.py` fails when a trial copy asks any server for something.

### One address (#45)

- **`/`** is the page with accounts (Supabase), for everyone. In the source and the tests it is still called the beta (`patch_beta.py`, `beta_full.html`).
- **`/old/`** is the owner's notebook with its data in GitHub, as it was at `/`. It uses the same browser storage (`gh-cfg`, `gh-pending`, ...), so an edit
  still waiting on a device from before is sent when `/old/` is opened there. It is closed by `data/moved.json` (see «Closing the old notebook»), so it takes no new edits.
  It is built without the Supabase project: the shared clients are at `/` only.
  To retire `/old/` 30 days after the move, publish `sw-off.js` as `/old/sw.js` and `moved.html` as `/old/index.html`, and keep `/old/c/` for countdown links already
  shared. Deleting the folder is not enough: a device that opened it keeps opening its own copy.
- **Edits that are not in the account.** The main page shows a card with a link to `/old/` while a device has edits that were not sent (`btOldEdits()`), and names those that reached GitHub after the
  old notebook was closed (`gh-late`, `btLate()`), until they are ticked off (for that account; the bar at `/old/` has its own button).
- **What a device keeps by address** (the Obsidian folder, the books' PDFs, the reader's look, a note not finished) is named by `AT` (`01_core.js`), not by `location.pathname`: `/` keeps the names it had
  at `/beta/`, and `/old/` those it had at `/`. Nothing has to be copied, and undoing the move brings each back to its own. New storage named by address uses `AT` too. Copied once from the GitHub
  notebook on the same device: the owner's look and journal folder name, and each PDF of a book his account has (`btOldBooks()`; the originals stay). The Obsidian folder is not: it is linked again in the
  account, or two notebooks would write the same files.
- **Someone who had only the shared clients at `/`** keeps the sign-in: `daftar-share-session` becomes the notebook's session at the first open. After the welcome they are at their shared clients.
- **`/beta/` and `/demo/`** are `src/pwa/moved.html`: they send to `/` with what follows `?` and `#`. The sign-in is kept, because the browser's storage belongs to
  the whole site and its names did not change. `/beta/` keeps `sw.js`, because devices that opened it have its worker. After changing the script in `moved.html`, correct its hash in the policy (`t_one_link`
  fails with the page not moving). Its worker never keeps `moved.html` (it looks for the
  `daftar-moved` mark), so a device with no network still opens the notebook it has; the `NV_ID` in the page makes tabs that are still open show «نسخة جديدة».
  **`sw.js` with that rule must be published before the redirect**, so devices have it by then. A phone or computer with the beta installed should add `/` again: its icon opens the old address.
- **What someone wrote in the retired trial page** is still in their browser (`demo:db:*`). After signing in, `btDemoOffer()` offers to add it to the account: without the examples that were not changed,
  the bin and the settings. Tasks from a section the account does not have go to «شخصي».
- **Before publishing it:** the owner's data is in the account and compared (`docs/move-to-accounts.md`, 3.4), or `/` would look empty to him. On that day rename `changes/2026-12-25-one-address.md` to
  the day's date: a release older than the last 40 somebody read is not shown, and this news tells people to add the new address. Write down the last commit of `gh-pages`.
- **To undo it:** a revert pull request. `/` is the GitHub notebook again and `/beta/` the accounts, with everything the devices keep. Then take `data/moved.json` away, put `demo/index.html` back
  on `gh-pages` from the commit you wrote down (the deploy keeps the page it finds there, which is the redirect by then), and tell people to open `/beta/`: who added `/` to a screen gets the GitHub
  connect screen. Those who had only the shared clients sign in once more.

## Days and midnight (#13)

Move between days with `plusDays(n)` (from today) or from noon of a date, never with `Date.now()+n*864e5`: the days the clock changes have 23 or 25 hours.
A page left open moves to the new day by itself (`dayTurn` in `28_render.js`). Tests: `t_dates.py`.

## Analytics: the week and the last 30 days (#56)

`#/analytics` has two tabs (`anTab`, `data-antab`): the week (`weekView` in `28_render.js`, opens first: goals, done by section, done day by day) and 30 days (the charts below, with the wider look as one of the cards). `#/week` and a saved `week` view open the week tab. The menu entry is hidden only when both `analytics` and `week` are in the hidden list. Tests: `t_week_tab.py`.

`src/js/41_insights.js`: plain sentences from tasks and routine days, computed in the page. A comparison is shown only with at least 3 days on each side. Tests: `t_insights.py`.

`src/js/49_analytics.js`: the analytics page (`#/analytics`). Totals compared with the 30 days before, a line of done tasks (SVG, today on the left), a ring of focus by section, six months of money (a month with daily transactions is counted from the ledger alone, any other from the sheets) and a habits grid; pressing a day or a month writes its numbers. Sleep is shown as bars. Nothing is sent anywhere. Sleep and money appear only when those sections are on. Tests: `t_analytics.py`, `t_analytics_ledger.py`.

## The watch page and pictures in notes

`src/js/50_watch.js`: `#/watch`. One row in `watch` is a video (`w<ytId>`, no `kind`), a YouTube playlist (`l<list id>`, `kind:"list"`, `ref` the list id, `ytId` the video of its picture) or a Spotify track, album, playlist, episode or show (`s_<type>_<id>`, `kind:"spotify"`, `ref` `<type>/<id>`, `thumb`). `wvOk` refuses any other shape, on arrival and in the import of a downloaded file (`BT_ROW`). Mixes (`RD…`) and private lists (`WL`, `LL`) are refused: they cannot be embedded. A `watch?v=…&list=…` address is taken as the video alone; the list is added by its `playlist?list=…` address. Also on a row: `list` (the id of its list), `pin` (also shown in the pinned row), `loop`, `done`, `pos`, `idx` (the video reached in a playlist).

Its notes are the ordinary note `notes/n<id>`, saved with `patch` (text merged line by line). That id is made again when the note was deleted, so restoring one from the bin joins it with the newer note (`restoreNote`). The notes are plain; for YouTube ⌘ or Ctrl with the left or right arrow on an empty line, or the button, writes `- [m:ss](https://youtu.be/<id>?t=s)` there (`?list=<list>&t=s` in a playlist; pressing it goes to that video of the list). Spotify notes have no minute: its player says nothing without its script. Titles and pictures come from each site's oEmbed; a private Spotify playlist has none there, so an item can be renamed from its menu, and a written name is never replaced.

`src/js/53_watch_pages.js`: the pages, their menus and the window that adds links. The first page has a fixed size however much is kept: pinned, one card for each listening list, up to 4 half-watched, up to 4 newly added, and a tile for each list. A list (and a search) shows 20 at a time; a list also has an order and a channel filter. `wvView` (cards, the default, or two columns) is a preference of this device. Addresses: `#/watch`, `#/watch/list/<id>` (`none`: items in no list), `#/watch/item/<id>` and `…/full`; go to one with `wvGo(at)`, never by setting `wvId` or `wvList`, so that Back and Forward work. On Back each page is as it was left (`wvKept`: scroll, search, finished tab, order, channel, how many were shown), so the browser's own scroll restoration is off; "up" and finishing an item step back when that page is the one before (`wvGoUp`); next and previous on the full screen replace the address, so one step leaves it. While something is typed in the search only `.wv-results` is drawn again (`wvFind`), never the box. A list is a row of its own in `watch`, `c_<id>` with `kind:"shelf"`, `title` and `order` (`wvListOk`); items name it by id, so renaming or removing a list is one write, and items of a removed list are shown under no list. The notes are beside the video or under it (`localStorage` `wvLay`), or both on the full screen (`body.wv-full`, with the browser's own full screen where it exists). The controls under the YouTube player and in the small player are commands sent with `postMessage` (`wvPress`, `wvCtl`); Spotify's player takes none without its script, so it keeps only its own.

`src/js/67_session_alert.js`: the end of a session or a break as a notification (`sayOutside`, also used by meetings), only when the page is hidden or not in use. On a phone only the
page's worker may show one, and a press on it is answered in `src/pwa/sw.js`. Permission is asked only when the person presses for it («لا» is kept on the device, `timerAsk`). The screen stays on
(`navigator.wakeLock`) while the timer runs and the page is shown, not when it is paused, and for an hour at most after the time was up. `settings/pomo` has `notify` and `awake`.
Two tabs of one notebook share one timer: each follows what the other wrote in `pomo` (`saFollow`), and the tab that is looked at keeps the hidden one quiet (`pomoSeen`).
A page that the phone has stopped tells nothing until it is opened again: that needs a push server. A hidden tab can be up to a minute late.

`src/js/68_focus_log.js`: the sessions of a day on the timer's page, with arrows to the days before, a change of a session's task (with undo), and a form for a session that was not timed
(`man:true`: its `at` is when it was written). Tests: `t_session_alert.py`, `t_focus_log.py`.

`src/js/54_float_timer.js`: the timer in a window over other programs (`documentPictureInPicture`; Chrome and Edge on a computer, no button elsewhere). Drawn again by `paintPomo`, ticks with its own window's clock, lives only while the page is open. `localStorage.pomoFloat` = left open, so the next timer started by hand opens it. Test: `tests/t_pomo_float.py` (fakes the window with a frame).

`src/js/52_player.js`: the one player, in `#wv-player`, **outside `#view`**, because an iframe that is moved or redrawn loads again and stops. On the item's page it is laid over `.wv-slot` (`wvPlace`, run by observers on `#view` and `body`); on other pages it is a small box in a corner, or a bar above the bottom tabs and the timer on a phone, with a close button. On a wide window the small box is moved by its bar and sized from its edges (`.wv-edge`, beside the frame, never over it: YouTube forbids anything over its player), with the arrow keys on its name; on a phone it moves up and down. The volume and mute that were set are kept in the browser (`wvSound`): each new player is told them with its first answer, and a change made on the player's own speaker is kept too (`wvHeardSound`). Its place is kept in `localStorage` `wvSeat` as parts of the window (`wvDragTo`, `wvSpot`), and the sums are in the CSS. On a full screen at least 960px wide and not low (`wvAfloat`, `body.wv-afloat`) the writing fills the screen, the controls are along the bottom and the video is this same floating card over the writing; narrower or lower screens keep them apart. While a window is open (`wvCorner`: `OVS`, the assistant, the window of open steps, a computer's add window, a phone's sections sheet; not a task or a note beside the list) it moves to its first corner even on the item's page, above the window, and `.overlay`, `.ct-scrim` and `.ai-ov` get room for it, so what plays is never hidden; the sign-in wall ends it. `wvPlace` runs from a `MutationObserver` on `body`, so it writes to the page only what changed, or it would call itself forever. It follows to another page only after something was played (for Spotify: after a press inside its frame). Rules to keep: at least 200×200 for YouTube (Spotify's small player is 152 high), visible while it plays, one at a time, no sound-only mode (YouTube's developer policies; 144p cannot be forced either). YouTube's frame is from `www.youtube.com/embed`, not `youtube-nocookie.com`: the browser's own YouTube sign-in, and so Premium without ads, can only be known there. It is driven by `postMessage`; Spotify's is `open.spotify.com/embed`; neither's script is loaded. Spotify plays 30-second previews to a browser that is not signed in to it; in a signed-in desktop browser Malek got a full song (26 Dec 2026). Phones are unchecked. The place is saved every 30 seconds, on pause, on leaving and on closing; something played to the end starts over, unless repeat is on. If the frame says nothing for 12 seconds (`wvWait`), the page says so and offers another try. Words the store refused are kept for that item until the page is reloaded (`wvLost`). The page cannot block the ads of these frames.

`src/js/55_watch_writing.js`: on a phone (at most 600px wide, touch), focus in an item's notes sets `body.wv-writing`: the page holds still, the video stays at 200px at the top (the player is `position:fixed` then) and the notes fill what is left of `visualViewport` (`--wv-vh`, `--wv-top`; under 520px the controls under the video are hidden, `body.wv-kb`). It ends on «إنهاء الكتابة», when the focus leaves the page (not for a press on the video), when the keyboard goes and the screen is tall again (Android's Back), when the phone is turned on its side, or when the page is left; the page's scroll place comes back. Under 340px of visible height the heading and the writing's buttons are hidden (`body.wv-tight`). The small player is never narrower than 402px, where the video beside the controls is 16:9 and 200 high; a mouse drags it from anywhere on its bar, buttons included (a press without a move still presses). From 960px wide the controls stand in a column beside the video (`.wv-rail`), so the bar holds only the name and the close button; narrower screens keep them in the bar. Not for Spotify, whose player is too high. Also: on the watch page a phone's bottom «+» opens the window of a new link (`wvAddOpen`), and the small player has a button back to its page (`.wv-mini-back`). Test: `tests/t_watch_phone.py`.

- **After a reload** the player comes back, not playing: `wvRemember` (from `wvLeave`) keeps the item and its place in `sessionStorage` `wvOpen`, only for a player that would follow to another page, and `wvResume` starts it when the rows arrive. Closing the player or signing out removes it; a new browser tab starts clean (a reopened or duplicated one may not). It names its account (`vOwner()`). Its place is used only when the store holds one this tab knew (`wvKnown`); another device's place wins.
- **The place in a list** is the video's id (`vid`) with its number (`idx`) and second (`pos`). When the player gives the list as it is now, `wvListFix` goes to that video, or, when it was taken out, to the start of the one that has its number.
- **Another device** may store a newer place while this player is paused: `wvNewer` takes it, so the old one is not written over it. Nothing moves while something plays.
- **Room for the player:** a new window or a bar at the bottom of the screen must end above it (`--wv-h` in `src/css/app.css`, with a rule for the phone and one with the timer). A phone on its side (up to 500px high) has the player on the left and the page beside it.
- **Windows and pages:** a page that opens from inside a window takes that window's step in the history (`ovStep` in `14_layout_routes.js`), so the address is the page's. To leave every window before going to a page, use `wvUncover()`; it refuses while a task has words that are not saved.

**Keyboard** (`src/js/56_keys.js`; a key is known by `e.code`, so Arabic and English layouts do the same). On a video's page: space or K plays and pauses, ← → go 10 seconds back or on, ↑ ↓ raise and lower the sound by 5 (so they do not scroll that page), M mutes, F is the full screen, ⌘/Ctrl+Enter plays and pauses while writing the notes, and «Escape» with nothing open leaves the writing box, then goes back from the video. On other pages only K, for the small player (space starts the focus timer there). Nothing happens while something is open over the page (`keysBusy`), and space still presses a button reached with Tab. A mouse press on the video takes the keyboard into YouTube's frame, where the page hears no keys, so it is taken back after a moment; not after a keyboard's way in, for Spotify, or in the player's own full screen. Elsewhere in the app: «/» opens the search on either layout; a menu and the phone's sections sheet take a step of «back» like a window does, so it closes them first; it also and returns to the place in a long page (`routeY`; scroll restoration is the app's on every page); closing a task or the search gives the cursor back to what had it (`ovReturn` in `14_layout_routes.js`). Tests: `t_keys.py`.

`src/js/00_watch_state.js`: the two files' variables, read before the stores, which can deliver rows while the script is still running. Tests: `t_watch.py`, `t_watch_sound.py`, `t_watch_listen.py`, `t_watch_review.py`, `t_watch_pages.py`, `t_watch_ux.py`, `t_watch_float.py`, `t_watch_float_room.py`, `t_watch_hear.py`, `t_watch_251.py`, `t_watch_player.py`, `t_watch_keeps.py`, `t_watch_moves.py`, `t_watch_screens.py`, `t_watch_reload.py`.

A list with `listen:true` on its `c_` row is for listening (chosen when it is made, or from its menu). Its items are never counted finished (`wvDoneIs`; the stored `done` is kept for when the list is turned back), do not fill «أكمل من حيث توقفت», have their own row of one-press tiles at the top of the first page, and a press plays them in the floating card without leaving the page (`wvListen`, `wvStart(v,true)`). Their page with the notes is a line of the card's menu.

`src/js/51_pictures.js`: a picture dropped or pasted on any writing box is shrunk to 1600px, saved as `files/pics/<name>.jpg` (the data repo, or the account's storage) and written as `![](file:files/pics/<name>.jpg)`. `sb_backup.py` carries these files. Limits: a picture needs a connection; the Obsidian file keeps the line but cannot show the picture. The page puts a minute or a picture in with `mdInsert()`, not by writing `value`, so it is one step for undo.

**A picture that nobody has any more** is deleted from storage 8 days later (`picSweep`, every 10 minutes while the page is open): no section, draft, open file or box has its name, the notes, the journal and the bin have loaded and are the newest, and the time is the site's (`siteNow`). `pics` in the browser's storage: `seen` is what this device uploaded or found in the words, `gone` since when one is in none of them, `keep` what a page of the library or of Obsidian showed (their words are not here to ask, so it is never deleted). A file no device knows of stays. Tests: `t_watch.py`, `t_watch_keeps.py`.

## The writing box of the notes and the journal

`src/js/47_md_editor.js`. The text is Markdown and its look shows while typing; the signs (`**`, `##`) show only where the cursor is. The
`<textarea>` (`#j-text`, `#n-text`, `#km-text`) stays in the page, out of sight, and is still the box: read and write its `value`, selection and
`readOnly` as before, and listen to its `input`. The editor is only drawn over it (`mdMount`, called by `render()` and `kmPaint()`), and what is
typed reaches the textarea at once. The focus is on the editor, so ask `focusEl()` or `mdOf(element)`, not `document.activeElement`, which box it is.
The same note or day drawn again keeps its undo history; another one starts a new one. A text written by the page (`mdTake`) changes only the lines that differ, so undo still finds what was typed between them. Alt+Enter ticks the box of the line, or opens the link at the cursor. Not drawn yet: tables, pictures, `[[links]]` and `#tags`.

The editor is **CodeMirror 6** (MIT) in `src/vendor/codemirror-6.44.3/`, about 100 KB on the line, loaded when the notes or the journal open and kept by
`sw.js`. If it cannot load, the plain textarea and the notes' read view (`mdToHtml`) are used. To update: change the versions in
`scripts/codemirror/package.json`, run `npm install --ignore-scripts && npm run build` there (`package-lock.json` pins every package), put the file in a
new versioned folder with its LICENSE, and change `MD_LIB` and the smoke check. `entry.mjs` lists what the page uses from it. The page's own build does not need npm.
Tests: `t_md_editor.py` (journal), `t_md_notes.py`, `t_md_states.py` (closed notebook, slow or broken file, composing, keys, touch); `harness.py` sends a click on a covered textarea to its editor.

## Journal and the Obsidian folder

`src/js/06_markdown_journal.js`. A day is saved with `patch` (`{was}`), so typing on a page that did not load, or in an old offline copy, is merged
with what is stored, in every store. The day's Obsidian file is read right before it is written (`jFileTurn`), and what is new in it is merged
in. What is new is told by the text each file had when this browser last read or wrote it (`J_FILES`, in IndexedDB, the last 90 used, with the file's
time). With no such text, or when an older copy of the file came back, each line of both sides is kept. Opening the journal only shows what is new in the
file; it is saved with the next edit. The numbers the notebook writes are recognised by their hidden line, heading and known lines (`jStrip`), and what
the user wrote under them or between them is kept. The folder belongs to the account or data repo it was linked in: it and `J_FILES` are dropped at logout, on
disconnecting, and when another account or repo opens the notebook in the same browser (`jForget`, `vaultBoot`). Nothing is written before the store has answered
in this visit, so an offline edit reaches the file when the network is back. A day whose file could not be written waits in `jWait`, also for
the next visit: the browser may ask for the folder again each time. An empty,
missing or unreadable file never empties a day. `tests/t_journal_file.py`, `t_journal_file2.py`, `t_journal_file3.py`, `t_beta_journal.py`, `t_beta_journal_folder.py`.

## The last words (#14)

`src/js/42_last_words.js`: when the page is hidden or closed the journal is saved at once, and a note still in its box is kept in `note-draft:<path>` with the notebook it
belongs to (`vOwner`). It is dropped after saving, after 7 days, on sign-out and in another notebook. Tests: `t_last_words.py`.

## Saving in «المحتوى»

A card can be open on a page older than what is stored, so it never writes a whole document. The draft keeps what it was made from
(`base`) and sends only the difference: title and fields one by one, script lines by id with `doc(id).patch(…, {blocks:"rows"})`.
A new or moved line is placed beside the line it was typed after, and words typed in a line that another device removed bring that line back.
A script is editable only after it really loaded (one that is missing from an old offline copy did not), only templates are written to
`config/content` and only after it loaded, and «رجوع» goes back to the page it was made on. `tests/t_content_safety.py`,
`t_content_devices.py` and `t_beta_content.py` hold these rules. Still last-writer-wins: the same line edited on two devices, and the
list of templates.

## Using «المحتوى»

- From 1280px a card opens in the side panel; below that (or enlarged) it is a window over the page (`#ct-ov`), one step of Back like the others
  in `OVS` (`src/js/14_layout_routes.js`). Back closes an open menu first, then the window.
- From 2400px the page is zoomed: rects and pointers are screen pixels, styles are page pixels. Divide by `ctZoom()`.
- A drag drops where «سيبه هنا» shows: the column at the pointer, also below its last card or in the gap beside it (`ctColAt`). Outside the
  board nothing shows and nothing moves.
- `#ct-saved` says «اتحفظ» only when nothing of this section waits in the browser (`ctWaits`), in both stores.
- Search covers video titles (first) and the text of the scripts, and says so when the scripts are not loaded.
- `tests/t_content_ux.py`, `t_content_drop.py` and `t_content_ways.py` hold these rules.

On a phone (600px and under) the board shows one wide column with the next one peeking in, and the tools slide in one row. `tests/t_phone_pages.py` checks
content, countdown and focus on a real touch screen (`has_touch`, `is_mobile`): a narrow desktop window does not get the finger-size styles.

## Content archive

`arch = {at, reason}` on a video document; nothing else about it changes and no file moves. The board, table and counts skip it, search
lists it last and says «في الأرشيف», and only «استعادة» (or «رجوع» on the toast) brings it back (`arch: null`). The weekly trash cleaning never sees it. Code:
`src/js/39_content_archive.js`. «إغلاقها كملغاة» drops the video's open tasks and their open sub-tasks (`tests/t_content_archive_fix.py`),
and «رجوع» puts them back as they were. A video that a filter hides is not archived with a selection (`tests/t_content_archive_ways.py`).

## Habits

The page starts with a card for today or yesterday above the month grid (`src/js/23_habits.js`); the running streak counts across months. Tests: `t_habits_card.py`.
A name in a list keeps its own direction (`dir="auto"`) and is aligned `right`, not `start`: with `start` an English name jumps to the far side of its row.

## Navigation (#22)

Every place belongs to one of three groups: «اليوم» (today, upcoming, all and the section filters), «العمل» (clients, projects, team) and
«المزيد» (the rest). The group decides which button or side-list row is marked, and the places of a group are switched at the top of the page
(`#segs`, painted by `paintShell` in `src/js/07_shell_nav.js`). Under 960px there is a bottom bar with «+», and «المزيد» is a sheet; from
960px there is one side list (`#side`), and the timer bar sits at its foot. The addresses (`#/today`, `#/area/work`, `#/projects`, …) are
what bookmarks use: do not rename them with the visible names.

## Notes (25 Dec)

A one-column list by default (the grid is one button, kept in `keepList`). The open note (`src/js/13_keep.js`) sits beside the list from 900px (`body.k-docked`, not a window for «back»), and takes the screen at 600px and under. Only what was typed since it opened is written (`kChanges`), after 5 seconds of pause, when the tab is hidden and on close. It is sent as a change to what the note was made from (`kmO`, `kWrite`): the text with `{was}`, a list by item id, so what another device saved meanwhile stays. `kSync` takes that into the open note at once, except while a word is being composed: the cursor and undo stay with what is typed here. Two versions of the same line are both kept (spaces at the end of a line do not count); of the same item or title, the last one. A note that one device made a list while another wrote in its text is stored with both: `kOne` shows the lines as items, and the next save of the list makes them so. The undo after a text was made a list, or a list a text (`kBackTo`), keeps what was written since, here or elsewhere. Still lost: what another device changed in a list at the moment it is turned into a text here, or when both turn the same text into a list. What is typed in the «new item» box is in the draft (`kc.add`, `kmD.add`), and `lwItem` makes it an item whenever the note is closed, turned into a text, copied, archived or made a task, and when the app goes to the background; the save after a pause leaves it alone. Tests: `t_notes_two_devices.py` (and `_supabase`), `t_beta_notes_two_devices.py`, `t_notes_new_item.py`. The colour of a note is a line at its edge in the list, the open note and the composer (`--kn`); only grid cards are filled. On a phone the search box is behind a button (`kFind`). Tests: `t_notes_reader.py`, `t_notes_layout.py`.

A note may carry `client` (one name, the same as on tasks; 26 Dec, #26). It is chosen in the note, listed on that client's card unless archived, taken along when the client is renamed and copied onto a task made from the note. The card's new-note button uses the notes composer (`kNewFor`) and returns only when it is closed on purpose. Shared clients (`supabase/space/`) do not see notes.

## Quick add, «+» (#121)

`src/js/36_capture.js` is the sheet opened by «+» in the phone bar, «+ إضافة» above the side list and the N key.

- It focuses the field inside the tap (iOS opens the keyboard only then): no timer or animation before `focus()`.
- Its options are rows inside the sheet, and `mousedown` on its buttons is cancelled, so the keyboard stays open.
- It saves through `qaRead` / `qaStore` (`28_render.js`), the same path as the box on «اليوم»; an idea goes to the notes as typed.
- The sheet follows `visualViewport`, so it sits on the keyboard. It is in `OVS` (`14_layout_routes.js`), so phone «back» closes it.
- The saved line says when the words are only on this device (`capHeld`), for both stores.
- The box on «اليوم» stays until the sheet has been tried on a real iPhone and a real Android phone.

## «رجوع» after a move or an add (#94)

Every message that says a task was moved or added says where it went and has «رجوع» (Ctrl+Z while it is on screen): its day, its project, a step made into
its own task, back to the notes, a lesson or a video's task put in «اليوم», a new task from any place, a step that opened a finished task again, and what
the assistant applied, all of it at once.
It puts back only the fields that action changed, and leaves one that was changed again since. A project that closed because its last open step left it opens
again. A failed undo says «تعذّر التراجع» and can be pressed again. The helpers are in `01_core.js` (rule 6 of `code-rules.md`), the tests are
`t_postpone.py` and `t_undo_moves.py`. Closing an edited existing task's window, or switching from it to another task, also shows «اتحفظ» with «رجوع» (or «تعذّر حفظ بعض التعديلات» with «رجوع» when a later save failed) to put back only the writes made by that window — including subtasks added from it and edits made before promoting it (#147, `t_undo_edit.py`). Actions in the window with their own undo toast (done toggle, delete) keep theirs unless a later write is recorded. Without «رجوع»: deleting a section in Settings, which asks first where its tasks go.

## Redraws while data arrives (#12)

A store hands over data that arrives by itself (opening, an answer from the server) inside `onArrival`; `render()` then waits 16 ms, so what comes together is drawn once
(the wait is at the top of `render()` in `28_render.js`). A handler must not read the page right after its own `render()`. Tests: `t_open_draws.py`.

## A book's PDF (#54)

«مكتبتي» (`bookShelf`) sits on top of «المشاريع»: the cover is the PDF's first page, drawn once and kept beside the file on this device; a book without a file here gets a cloth cover from its title. The reader's look (paper, white, night) is kept in `daftar-reader:<path>`.

`src/js/40_book_reader.js`: the file is kept in this browser only (IndexedDB `daftar-books:<path>`, up to 200 MB); it is never uploaded. Page, reading log and page notes are in the task's `book` and sync.
Deleting an account takes its books' files off this device (`bkWipe`: a file keeps who added it in `of`, because every account opened in the browser shares the store). Signing out leaves them: there is no other copy.

Pages are drawn with **pdf.js** (`pdfjs-dist` 6.5.438 from npm, legacy build for older Safari, Apache-2.0; tarball
`sha512-vg8Pw1x+AFKy4AMDvhuWl5cOYV8d698UoEANoFFhc79hqXDnZQqnOXoxw3HG907WHOg1JYOvLhP756boddFxpA==`). Its files are copied unchanged into
`src/vendor/pdfjs-6.5.438/`; `build_site.sh` puts `vendor/` next to each copy and `sw.js` keeps what was loaded, for offline reading.
WebAssembly is off (`useWasm:false`), so the two `*_nowasm_fallback.js` decoders read scanned books and the CSP needs no `wasm-unsafe-eval`.
`scripts/csp.py` allows scripts from `https://malekahmed01.github.io/daftar-malek/`: a fork or another host must change it.
If pdf.js cannot load, the browser's own viewer is used. To update: `npm pack pdfjs-dist@<v> --ignore-scripts`, check the integrity,
copy the same files into a new versioned folder and change `BK_PDFJS`, the smoke check and this paragraph. Tests: `t_book_reader.py`.

## Data

The app stores user data in a **separate private GitHub repo** through a token the user pastes in Settings. That data is
never in this repo and you will not have it. Use your own sandbox: either the synthetic fixtures above, or create your
own private data repo and token for your own test copy.

The daily sheet, the postponement counter and the event history (`events-YYYY-MM-<device>`, `20_eventlog.js`) go on and off together (`evOn()`):

- In the owner's notebook on GitHub they are always on.
- In an account (Supabase) they are a switch, Settings → «الشيت اليومي», kept as `on` in `config/eventlog`. Off until someone turns it on, and nothing is
  recorded before that. A notebook moved from GitHub has the row without `on` and stays on. Turning it off keeps what was recorded and the first day (`since`).
  The days it was off are kept as `offs: [[from, on again], …]`: the event log counts and writes no postponement for them, and no sheet is asked for. («تحتاج إلى موعد» does count them: below.)

**«تحتاج إلى موعد»** (#77, `48_needs_a_day.js`): the line above «اليوم» holds the tasks that wait for a day. Where a task belongs is worked out
when the page is drawn (`needsDay(t)`), so the page moves and writes nothing by itself, and it works with the switch above off too. In it: an open
task with no deadline, not repeating, not marked «لاحقاً» (`park`), with no day ahead, and one of: put off 3 days or more (`ndCount`, which does not
start at `since` and does not skip the switched-off days); a main task that holds others whose day passed; a main task made from `ND_FROM` on that never had a day. `ppFrom` is where the
count starts again: a day given to a task in the box, a day chosen from the calendar, and a day removed by hand set it (`ndPrep`). The third
«أجّل» takes the day off (`ndAfter`). A task with a deadline never leaves «اليوم» by itself, and one due today, tomorrow or earlier shows there with no
day (`dueSoon`), unless it was given a later day up to the deadline. Three exceptions: a main task that
holds others shows on its day only, so once that day passed it waits in the line until its deadline is near; a task put off to «لاحقاً» when its deadline had come
already does not come back for it; and somebody else's task (`assignee`) shows only when it was given a day here (`dueQuiet`). The days a task waits in the line are not
days it missed: when it gets a day, only the days that put it there are stored in `pp` (`ndMissedBy`), so yesterday's sheet stays as it was.
There is no decision window at 3 postponements any more.

**Five tasks a day** (`63_five_a_day.js`): «اليوم» shows five tasks at most («مهام اليوم»), and the others are one closed line under them, «إن بقي وقت». `dayPlan()`
gives both lists. Which five is worked out when the page is drawn, and nothing is written for it. The order: a deadline up to tomorrow and what was put
in the day by hand (all of these show, even past five), then important, repeating, the other two priorities, and among equals the one put off fewer times.
The number in the menu and at the top of the page is what shows. Two days are kept on a task, each written with something the user did (`fdPrep`):

- `pick`: the day it was put in «اليوم» by hand, from anywhere in the page or with «إلى اليوم» in the line. Tasks added with `scripts/daftar_tasks.py` do not get it.
- `out`: the day it left the five: finished, put off, skipped, or sent to the client. Until midnight its place stays empty, so nothing comes up
  instead of it and the day only gets shorter. A task that waited under the line has no place to keep and does not get it. A task that is deleted, or finished
  or moved with `scripts/daftar_tasks.py`, gets no mark either (only the page knows which five show), so the next one takes its place.
  The same for an old task made from a note (no `noteKind`), which goes back to the notes when it is put off, and for a task that becomes a project with its first step.

What is under «إن بقي وقت» is still planned for the day: it counts as put off at midnight, and after 3 days goes to «تحتاج إلى موعد» like any other task.
The daily sheet judges a day against five at most, so what waited does not make it low (`dsStats`). Open tasks of an earlier day count too (`dsCarried`), as they are among the five. The «late» heap and its button that moved everything to today are gone.

**Daily habits on Today** (`66_habits_today.js`): the routine items (`config/routine`) are small ticks above the tasks (as rows, ten habits left no task on a phone's screen; under the tasks no habit was seen). They are not tasks: they take no place of the
five and are not in the menu's number. One is added with a `"rows"` patch, so a habit added on another device stays. Names, order and removing are in the settings
(«العادات اليومية»). The habits page (`23_habits.js`) and the daily sheet read the same items. Tests: `t_habits_on_today.py`.

Settings → «المساعد» keeps what the owner wrote about themselves in `config/assistant` as `{about}` (1000 characters at most). `aiCall()` adds it
to the assistant's instructions, so it goes to whichever service answers. Empty adds nothing.

The trash is emptied for good a week after deleting, by the site's clock (`siteNow()` in `35_github_store.js`: the `Date` header of the page itself).
The same difference stamps what is deleted. It is measured when the page opens, and again only when something in the trash looks old: until the site has answered
once, or if the device's clock is changed after that, a deletion can be stamped wrong and be emptied early or late. With no network, or a host that sends no `Date`, the emptying waits. The test harness sends the header from the
tests' clock. A calendar request is given up after `CAL_WAIT` (20 s). Every request carries the meeting's id (`mid`), and the script people paste into Google (`calScript`,
tested by `tests/calscript_t.js`) keeps the event's id under it, so a lost answer does not make a second event. A copy of the script from before 29 Dec 2026 ignores
`mid`: it works as before until its owner pastes the new one and deploys a new version (the link does not change).

`61_kept_on_device.js` keeps two things in the browser, for one notebook (`vOwner()`), removed at sign-out: the draft of an open file (`fdKeep`, called when the page is
hidden) and the calendar deletes and edits that did not arrive (`calRetry`, when the link is read and when the connection is back). `tests/t_nothing_lost.py`.

The saves of one meeting wait for each other (`calSave`, `src/js/03_meetings.js`), and only the last one shows a message. An event is deleted with its meeting only
when the meeting was deleted here or the store confirms it is gone (`calDeleted`). Closing the page asks while one is waiting, and signing out waits for it
(`calBusy`, which counts deletions too). `tests/t_calendar_queue.py`, for both stores.

Day data (daily sheet, `daysheet`, one document per day), for anything that reads it:

- The sheet's day starts at 06:00 (`evWd()`), the calendar date at midnight (`today()`). Use `dsDoneDay(task)` for the work day a task was finished in.
  Routine ticks have no time, so they stay on the calendar date.
- A document can hold only `{d, sleep}`: a day whose sheet was never opened. No `status`, `mood` or `upd` there.
- `sum.k` is how the day was: `good`, `ok` or `heavy`, or "" for not said. `sum.why` is the user's line about the day.
- `feel` (`upset`, `angry`, `worry`, `tired`, `bored`; asked on a day that is not good) and `why` are maps of `id: true|false`. `why` holds what weighed
  on a day (`sleep`, `client`, `money`, `family`, `health`, `delay`, `ext`) or what helped on a good one (`hsleep`, `hard`, `sport`, `out`, `pray`,
  `calm`). A cause the user typed is `b:text` (weighed) or `g:text` (helped). A day whose rating changed can hold both kinds: read the ones that match `sum.k`.
- `unplanned` is `{ledger row id: true|false}`: purchases of that day marked as not planned. Rows in the categories «اشتراكات», «فواتير» and «صدقة»
  cannot be marked. The amount stays in the ledger; the sheet never writes there. Rows are matched by their calendar date, while the sheet's day
  runs to 06:00: a purchase saved after midnight with the default date shows on the next day's sheet.
- «تقرير الشهر» (a tab of «التحليلات», `65_month_report.js`) reads one month's sheets, finished tasks and ledger rows; the only thing it writes is the monthly step below. It draws no
  conclusion from fewer than 14 rated days, and names a cause only when it was chosen on at least 3 heavy days. The sleep card of «30 يومًا» leaves
  out the days before the first finished task. It opens on the last month while this one has fewer than 14 rated days; heavy and good days are compared
  only from 3 of each, and an average needs 3 days that have the thing measured; days with a purchase are left out until the ledger is here; causes that tie are all named; its tests are `t_month_report*.py`.
- The monthly step (the same tab): one step for the next month, chosen from an idea for the month's named cause or typed. It is kept in
  `config/monthstep` = `{steps: {"<YYYY-MM it is for>": {t, c, d}}}` (`t` the step, `c` the cause keys it was chosen for, `d` the day), changed only
  with `patch()` on that month's entry, and `null` once removed. The newest month's report and the one before it ask for it, from 14 rated days, or
  when a step is already stored. The saved step is always shown as text; the box holds words that are not saved, or the saved ones after «تعديل الخطوة». When causes tie, an idea is stored
  with its own cause and typed words with all of them. The report of the month it is for shows the heavy days with each of those causes (all heavy days when there is none)
  out of the rated days, before and in that month. It compares the two shares only when the month is over and both months have 14 rated days, calls a
  difference of under two days of that month no clear difference, and claims no cause. With fewer than 14 rated days an edited step keeps the causes
  it had. Restoring a file into an account adds the steps of the months the account has none for,
  after asking the server (`db.current`). Tests: `t_month_step*.py`.
- Old sheets also hold `energy`, `mood` (0 or missing: not recorded), `angry`, `av` (it had the nerves button), `spent`, `reasons` and `skip`. Nothing
  asks for them any more, and nothing removes them.
- What is typed in the sheet (the own cause, the line about the day, the note for tomorrow) has no length limit. The three boxes are textareas that
  grow with the text (`dsGrow`); Enter adds no line.
- The sheet opens any day of the last 30 (not before `since`, not a day the switch was off): the arrows at its top, or «الشيت اليومي» on the
  analytics page. Only today and yesterday can be snoozed, ask for a note for tomorrow, and be counted as hard days; correcting a day that was closed never
  changes that count. The button shows, and the sheet opens, only once the sheets have loaded.
- `sleep` is `{from, to, cuts, min?, auto?}`; `min` is the slept minutes when the script sends them. `slFill()` in
  `src/js/25_sleepcal.js` (every account; the Settings row shows once `settings/sleepcal` has the script's address) fills it from the calendar for the last 60 finished days, 10 a minute, only where it is empty. Days without a
  sleep block are remembered in `localStorage` (`sl-none`) and asked for again after 6 hours (last 3 days) or 14 days. A day the script
  fails on is left for 6 hours. A rejected key or a script that is down is said in Settings under «النوم من الكالندر».

### Saving to GitHub (`/old/`)

`src/js/35_github_store.js` keeps every collection as one file, `data/<collection>.json`, in the private data repo.
- An edit shows on screen at once. It is kept in this browser (`gh-pending`) until GitHub has it, and sent in one commit per file.
- A conflict (another device committed first) re-reads the file and puts the waiting edits on top, at most 3 times in a row.
- Before the daily sheet closes old days or opens by itself, and before silent postponements are logged, `db.current([...files])` asks
  GitHub that the copy in memory is still the newest (a phone page can be days old). Offline they wait.
- A daily sheet is never written whole: `create()` if this device has no document for the day, then `update()` with only the fields
  touched there. `update(fields, unless, merge)` is left out when the stored status is in `unless` (a finished day is not closed again); the
  keys in `merge` (`sum`, `skip`, `reasons`, `feel`, `why`, `unplanned`) are added into the stored group, so each answer is written on its own.
- A document that holds many entries or a long text (a routine day, a money month, a journal day, a note) is never written whole either:
  `patch(change, how, empty)` sends only the change, and makes the document from `empty` when there is none. The merge is in
  `src/js/38_doc_merge.js` (used by the GitHub, Supabase and demo stores). `how`, per key: `"map"` adds the changed entries (routine
  `done`; unticked is `false`); `"rows"` changes a list by row id (`_add:i` inserts, `_move:i` moves, `_del:true` removes, an edit of a
  removed row is dropped); `{was}` merges a text line by line from the text the edit started from, keeping both versions of a line changed on both (spaces at a line's end are no change; `t_text_merge.py`).
  In a list whose order matters (a script), also send `_after:<id of the row before>`, so the row lands beside it even when another device
  added rows above; `_back:{fields}` on an edit puts a removed row back instead of dropping the edit. `empty: null` never makes a document.
- Patches wait under their own queue key (`gh-patches:<repo>`, so they never go to another repo; `sbdb:<uid>:patches`), so a tab still running an older version never sends
  them. The two queues are joined in the order the edits were made (`queueJoin`). The document keeps `edits: {page: last patch number}`, so a patch sent twice is applied once. Nothing removes old keys (about 20 bytes for each page that wrote the row).
- A new screen that edits such a document writes the same way, and keeps no copy of its own that outranks the store's.
- A failure never empties the notebook. The red pill says why it failed and how many edits are waiting.
- Retries back off from 2 s and stop after 8 tries. A wait GitHub asks for (429, rate limit) covers every call until it is over.
- They start again:
  - on a new edit, when the network comes back, or when the tab is shown again;
  - when the red pill is tapped (for passing failures).
- A dead key, no permission, a missing repo or branch, a refused save (422) or a broken file opens the connect screen instead.
- Edits left from last time in a collection nothing has opened are loaded and sent 5 seconds after the start, or after another tab made them.
- Two open tabs share the waiting edits. A tab reloads, without putting its edits back, when another tab
  changes the repo or disconnects; a new key saved there is taken in place.
- Changing the repo or disconnecting with edits still waiting asks first.
- Tests: `t_sync_*.py`, against the fake GitHub in `tests/gh_mock.py` (`gh.fail()` forces an answer: a status, headers, or no answer).

### Saving in the friends' beta (Supabase)

`src/js/43_account.js` holds the session (also used by the shared clients, in every build), `scripts/patch_beta.py` the store (`SupabaseDB`), the login and the account window; `supabase/beta/schema.sql` the table, the limits and
the row security.
- **`schema.sql` is run by hand** in Supabase > SQL Editor, again after every change to it (it is safe to repeat). `rls_test.sql` checks the rules.
- Edits wait in this browser (`sbdb:<account>:pending`) until the server has them. The rows are read again first, and nothing is
  written when that read fails.
- Open tabs of one account share the waiting edits: each shows the others' edits, and one tab at a time saves a section (Web Locks). The keys
  of sent edits are kept for a week in `sbdb:<account>:sent:<section>` (random keys, no content, so a logout leaves them), so no tab sends
  one again. A tab closed before it could send leaves its edits to the others.
- A request without an answer is given up after 20 s (more for a big save) and tried again. When the server asks to wait, no section is read or
  saved before then; tapping the pill says how long. Supabase hides `Retry-After` from browsers, so a 429 is taken as a minute.
- An edit of a row that was deleted on another device is dropped, and a message says so, with «رجوع» to bring the row back with the edit.
  Only `config` rows are created by an update.
- `create()`, `update(fields, unless, merge)`, `patch()` and `current([...sections])` mean the same as in the GitHub store (above). Edits made with
  `create` or with conditions wait under a key of their own (`sbdb:<account>:rules`): a tab from before 25 Dec 2026 would take them for a delete.
  So do all edits of a daily sheet and of `config/eventlog`. Logging out from such an old tab leaves them in the browser; the same account sends them at its next login.
  An edit's key holds the order it was made in, so the three waiting lists join in the right order.
- The event history (`events-*`) is only added to, by one device: the page never reads it back, the minute check skips it, and it is not kept in the
  offline copy. The device's id (`ev-dev`) stays after a logout, so the same late days are not written again under another one.
- An edit that leaves the row as it is on the server is not written.
- When the network comes back or the page is shown again, waiting saves and reads go at once.
- When the browser storage is full, the offline copy makes room for the waiting edits; if that is not enough, the pill says not to close the page.
- «اتحفظ» is not said while an edit can only stay in this browser.
- A row is replaced only while its `updated_at` is the one that was read, and a new row is added only if it is not there yet. When another device
  was faster, nothing is written: the row is read again and the edit goes on top. Edits to different fields are both kept, and so are different entries of documents written with
  `patch()` (routine, money, journal). The same field, a note's checklist included, and documents written whole with `set()` are still the last device's.
- Every changed row is a request of its own, twelve at a time (two with the browser's preflight, because each URL is new), and is noted as sent
  as soon as it is written. New rows go in one request.
- Half an emoji and the NUL character are left out of every edit, because Postgres cannot store them.
- A row the server refuses (over 256 KB, or text it cannot store) is named in the pill, stays in the browser and does not stop the others.
- Every minute, in a visible tab, only ids and stamps are read, then the rows whose stamp changed. A section with waiting edits is skipped.
- Logging out ends the session on the server and in the other tabs, and waits for unsent edits of any tab. A tab never takes over
  another account's session: it starts again.
- Days, minutes and timer numbers are cleaned where rows enter the page (`safeDays`, `safeSession`, `safeNums` in `01_core.js`),
  because they are printed as they are.
- Tests: `t_beta*.py` with the fake server `tests/sb_mock.py`; new ones use `tests/beta_harness.py`. A test written for the GitHub store can run on an
  account too: `page(build=SB_BUILD)` in `tests/harness.py`, with `pg.gh` standing for the account's rows (`t_dailysheet_supabase.py`, `t_eventlog_supabase.py`,
  `t_stale_sheet_supabase.py`, `t_day_sheet_supabase.py`).

## Money page

The page has three tabs (`ldTab`): transactions (the one it opens on), wallets, and the work and expense sheets.

**The ledger** (`src/js/57_ledger.js`): one document per month, `ledger/<YYYY-MM>` = `{m, tx:[…]}`, changed row by row with `patch()`, and the wallets in `config/wallets` (`{list:[{id,name,cur,open}]}`). A row is `{id, d, k, a, w, to, a2, fee, cat, note, who, at}`: `k` is `exp`, `inc`, `move`, `lend` or `borrow`; `a` is positive; `a2` is what arrived when a transfer changes currency; the fee leaves `w` on top of `a`. The month's totals count pound wallets only, and leave transfers and loans out (a fee is spending). A new entry starts with the wallet of the newest hand-typed row. Imported rows have no `at`. A form keeps the row or wallet as it was when it opened (`ldEdit.was`) and sends only what was changed in it. A row whose wallet is gone has no currency (`ldGone`) and is in no total.

**Import** (`src/js/58_ledger_import.js`): the CSV that Khazen Ameen exports, found by its column names. A row's id is a hash of its date, account, amount, type and words (and its place among equal rows), so importing again adds nothing; the two lines of a transfer become one row. A row that looks like one typed by hand, or like an imported one that this file does not have as it was, is offered unticked. A wallet renamed here is found by the id an import gave it. A month over 240 KB is refused (the server takes 256). Rows deleted here come back on the next import of a file that holds them. Tests: `t_ledger.py`, `t_ledger_import.py`, `t_ledger_safety.py`, `t_ledger_two_devices.py`.

**The sheets:**

Above the month's tables: what is still owed (from every month) and the month's unpaid expenses; on a phone each table row is one short line that opens its form (`mnyOpen`, `mnyLine`), and the month is a single line (`#mny-ms`) (`src/js/24_money.js`). Tests: `t_money_overview.py`, `t_money_phone.py`.

## Status of a client's work (#263)

`src/js/59_client_status.js`. A client task (`stJob`: work area, a client, `canDeliver`) has `stage`: `""` in progress, `"review"`, `"edits"`;
any other value shows as in progress. Delivered is done with `deliveredOn`. `sentOn` is the day it went to review.

- In review (`inReview`) it is not in «اليوم» or «تحتاج إلى موعد», and no day counts as a postponement. Sending it takes its day off and sets `ppFrom`.
  Back from review or to edits: today, counted from today. A day given by hand also puts it back in progress.
- A status is written with `window.evSrc="decision"`: no event in the log. «أكمل غداً» moves the day to tomorrow and keeps only the days missed before today.
- `scripts/daftar_tasks.py` does the same when it finishes a task or gives it a day. Tests: `t_client_status.py`, `t_sb_tasks.py`.

**The inbox** (`src/js/60_client_inbox.js`): «الإنبوكس» under «العمل» in the side list, or `#ibx-top` in the header while the side list is not on
the screen (only when there is something in it). It opens a 340px window (`#ibx`, in `OVS`), never by itself.

- A task in review is asked about on `askOn`, or a day after `sentOn` when there is none (`ibxNext`). «ليس بعد» sets `askOn` two days ahead; sending
  to review again clears it. The number on the item is what needs an answer today. No device notifications.
- **Shared drafts** (accounts only): my videos (assigned to me) in stage `draft`. The server keeps no day for them and needs no change:
  `config/inbox` = `{shared:{<item id>: day to ask}}`, counted from the first time this account's page saw the draft (200 at a time, 3000 ever: a partner decides how many), and cleared when it is seen in
  another stage. «وافق» delivers the item, «تعديلات» sets its stage to `changes`.
- The shared space is read when the notebook opens, when the inbox opens, when the page is looked at again, and every 5 minutes (`ibxPull`).
- Tests: `t_client_inbox.py`.

## Client agreements (#167)

The agreement on a client's card («العمل» ← «العملاء»), for the owner of the notebook alone. The code is the second part of `src/js/34_clients.js`.

- **Data:** `deals` (`clientId`, `count`, `start`, `end`, `price` or null, `cur`, `bdone` / `bpaid` = delivered and paid before it was written
  here) and `dealpays` (`dealId`, `amount`, `day`, optional `egp`), one row each, so two devices do not write over each other. A task has `deliveredOn`,
  and `closedAt` = when it was marked finished (`doneAt` can be an earlier day chosen in the editor).
- **Decimals** (#45): `price`, `bpaid` and `amount` keep 3 decimals in KWD (1000 fils) and 2 in every other currency (`dlDec`). A payment row
  has no currency of its own, so it is read with up to 3 and rounded by the agreement's currency when it is typed and summed. The shared space's
  `project_prices.price` is still `numeric(12,2)`, and `project_deal_save` casts to it: widen both before the app writes a KWD price there,
  or a change in the third decimal is dropped as «no change».
- **Pounds received** (`egp` on a payment): on an agreement in another currency, what the owner types as actually received. Stored as typed
  (piastres), never worked out from a rate, and the field is absent when left empty. Shown on the payment's line and summed under «المدفوع»
  and under «الدفعات» (`dealEgp`), with a note when some paid money has none (a payment without it, or `bpaid`). A payment is not edited:
  to correct it, delete it and add it again.
- **History:** every edit writes one row in `dealedits` (`dealId`, `at`, `from` and `to` = the whole agreement before and after, `note` = the
  optional reason). It is shown under «التفاصيل», the latest first and the first agreement last. A payment is not an edit.
- **Delivered** = a finished task with `deliveredOn`. Finishing a client's work sets it that day (`stPrep`, below), unless it was closed with a
  note; `write()` clears it when a task is opened again. Tasks finished before #263 without it are still listed as waiting to be delivered.
- **The first day splits:** a delivery belongs to the last agreement that had started by that day (`dealFor`), as in `project_deals` below.
  Before the first one it belongs to none. Deleting a delivered task takes it off the count. So a new agreement starts by default after the
  last one, or on a day that takes no delivery from it (`dlFirst`), and the form says what another first day would move (`dlWarn`).
- **The day of a delivery** is today when the button is pressed, and is corrected under «التفاصيل» (`dealDay`), from 2000-01-01 to today.
- A client with an agreement no longer shows the old package (`target` / `since`); the package's fields are kept.
- Until `deals`, `dealpays` and `clients` have loaded (`dlReady()`), nothing can be added and two clients cannot be merged. Two clients that both have an
  agreement are never merged: the deliveries would be split again.
- Not connected to «المالية»: a payment written here is not added there.
- A client that becomes shared later (#115) needs an import in SQL that keeps the old delivery days, and a table for payments.

### Library files and countdown pictures (`supabase/beta/storage.sql`, #45)

Where the page (in accounts) and `sb_backup.py` keep them: Supabase Storage.

- **To apply, by hand:** Supabase > SQL Editor: `schema.sql` again (its `delete_my_account` changed), then `storage.sql`, then `storage_test.sql`. The last one ends
  with an error on purpose, which rolls it back; the text must start with `ALL PASSED`. All three are safe to run again.
- **One private bucket, `notebook`**, 20 MB a file (the page's own limit). An account can list, download, upload and delete only names that start with its own
  user id. Nobody else can, and a visitor sees nothing.
- **Names:** `<user id>/<path>`, and the row holds `<path>` only, so a row can move to another account. A library file is `files/<row id>-<version>` in the row's `path`;
  a picture is `files/cdn/<img>.jpg`, from the card's `img`. Storage takes no Arabic letters in a name, so the file's own name stays in the row's `name`.
- **A name is written once.** There is no update policy, so Storage refuses to replace a file, for everybody. To save an edited file: upload it under a new
  `<version>`, then save the row, then delete the old file. So an old copy never overwrites a newer file, and no cache answers with the old text.
  **For the page:** the new `path` must not go through a plain `update()`. The store reads the row again and puts the edit on top (`SupabaseDB.send`), so an old copy would point the
  row at its own older text without a word. Save it only while the row still has the `path` that was opened; if not, delete the new file and tell the user.
- **`delete_my_account()` answers `files_left`** while the account has files: SQL cannot delete their bytes, and nobody could reach them afterwards. The page
  deletes them first, through the Storage API.
- Storage answers HTTP 400 to every refusal and puts the real status in the body (`statusCode`: 404 not there, 409 the name is taken, 413 too big, 403 not allowed).
- **Free plan** ([pricing](https://supabase.com/pricing), read 24 Dec 2026): 1 GB of files for the whole organization, 50 MB a file, 5 GB of traffic a month (another 5 GB from the cache),
  and a project without activity for a week is paused. There is no limit per account: every account that can sign in could fill the 1 GB.
- Tests: `t_storage_db.py` (both SQL files on a real Postgres; Supabase's own tables come from `storage_stub.sql`) and `t_sb_files*.py` (the copy tool against the fake
  server in `sb_mock.py`). There is no real Storage server in them: its answers were taken from its source code.

- **Files** (library and countdown pictures) are in the private bucket of `supabase/beta/storage.sql`, one folder per account; run that
  file (then `storage_test.sql`) before using them. A name is written once: an edit uploads `files/<id>-<version>`, moves the row to it
  only if the row is the one that was read, then deletes the old file. Deleting an account deletes its files first, and it is refused while
  a file is still on its way.
- What is typed in a library file is `fOpen.draft`; `fOpen.text` is the stored text and changes only after a save that worked, so a redraw or
  another section loses nothing. A file open for reading follows a change made on another device (`fFollow`); one open for editing is left alone,
  and its save is refused. `tests/t_library_edits.py`, for both stores.
- **Signing out** first puts what was typed a moment ago into the queue (`btTyped`: a note waits 5 s) and is refused while a library file has unsaved
  text. The other open tabs do the same (`btPut`) before they reload. `btWipeLocal()` sets `sbGone`: until the reload nothing is stored or sent, so a late save or poll cannot write the notebook back. The page
  of a deleted account is shown after a reload for the same reason. `tests/t_account_leave.py`.

### Backup, restore and compare one account (`scripts/sb_backup.py`, #45)

Plain Python 3, nothing to install. It signs in as the account, so row security keeps it to that account's rows (no service role key), and it
signs out only its own session. Set four variables in the shell: `DAFTAR_SB_URL`, `DAFTAR_SB_KEY` (the publishable key), `DAFTAR_SB_EMAIL`,
`DAFTAR_SB_PASSWORD`. Type the password with `read -rs DAFTAR_SB_PASSWORD && export DAFTAR_SB_PASSWORD`, so it is not kept in the shell history.

```sh
python3 scripts/sb_backup.py backup  DIR                  # every row and file of the account into DIR
python3 scripts/sb_backup.py compare DIR                  # DIR against the account
python3 scripts/sb_backup.py compare DIR --github DATA    # the GitHub store's data/ folder, and its files/, against DIR (no sign-in)
python3 scripts/sb_backup.py restore DIR                  # dry run: says what would change
python3 scripts/sb_backup.py restore DIR --apply          # write the rows that are missing or different, and the files they name
python3 scripts/sb_backup.py import DATA                  # the GitHub store's data/ and files/ into the account (see the move, below)
```

- `DIR` holds `data/<collection>.json` (`{"<id>": data}`, the same shape as the GitHub store, so `git diff` reads well), `files/<sha256>` (the contents of a
  file, under their own hash), `updated_at.json` and `manifest.json` (rows and a checksum per collection; `files`: the size and hash of each path). Capitals and unusual characters in a collection name are written as `%xx`.
  `DIR` holds real data: **keep it out of this repo.**
- Exit code: 0 done or no difference, 1 `compare` found a difference, 2 error, 3 backed up, but look at it: more than half of the rows are gone, or a file could not be
  read. Only collection names, ids, paths and counts are printed.
- **Files:** `backup` downloads only what the last backup in `DIR` does not have. `compare` and `import` download every file to check it, which counts as traffic.
  A file that no row names is kept and mentioned, and is not a difference. `compare` never says `PASS` while a row's file is missing in the account.
- **A file that is gone from the account, or cannot be read,** does not stop the backup of the rows. The last copy stays in `DIR` while a row names the file, the manifest lists it under
  `missing`, and the exit code is 3 the first night (later nights only warn, or they would hide the next loss). `restore DIR --only-missing --apply` puts it back. When Storage
  does not answer at all, the rows are saved, the files stay as they were in the last backup, and the exit code is 3.
- A backup made before files were kept (no `files` in its manifest) still works for the rows: `compare` says so, and restoring it never deletes a file. The other way
  round, the old script does not write into a folder that has `files/`: move the commit id of the nightly job forward, not back.
- A backup is replaced only by a complete read. It is kept as it was when a request fails or is cut, when rows keep changing during the read,
  when the sign-in is another account's, and when the account reads as empty (`--allow-empty` if it really is). The last line says how many rows
  it had before: a big drop is worth a look in git.
- Only an empty folder or one this tool made is written into. A damaged `manifest.json`, or a new account or Supabase project: move the old
  folder away (git keeps it) and run again. If a run was killed between two steps and `DIR` is gone, the old copy is in `.<name>.old-*/b` beside it.
- `compare` treats `25` and `25.0`, and another key order, as equal. `true` and `1`, `null` and `""` are different. `updated_at` is not compared
  (the server sets it on every write).
- Covered: the `docs` table and the account's folder in Storage. Not `feedback`, not the accounts themselves, not the shared space.

**The values:** `DAFTAR_SB_URL` and `DAFTAR_SB_KEY` are the project's URL and publishable key (Supabase > Project Settings > API).

**To restore:**

1. A device with unsent edits keeps them, even when the app is closed, and sends them on the next open, over what you restored. So first open
   the app on every device, online, wait until it says «اتحفظ», then close it.
2. Get the backup you want. The last one: `git pull` the private repo and use `backup`. An older night: `git log -- backup`, then
   `git worktree add ../old <commit>` and use `../old/backup`. (Do not `git checkout <commit> -- backup`: files added since stay, and the
   folder no longer matches its manifest.)
3. `restore DIR` (dry run) and read what it would do. Then one of:
   - `restore DIR --only-missing --apply` brings back lost rows and touches nothing else.
   - `restore DIR --apply` also puts changed rows back as they were in the backup. **Edits made since that backup are lost.**
   - `restore DIR --apply --delete-extra` also deletes rows and files made since that backup.
   - `--col tasks` limits any of these to one collection (`files`: the library; `config`: also the countdown pictures). The others do not need Storage, so they work while it is down.

   A file that is in the account but damaged or unreadable is deleted there and put back from the backup. A row whose file is in neither is named, and the command ends with an error.
4. `compare DIR` before opening the app again. Rows you chose to leave alone are listed as differences; that is expected.

`restore --apply` first saves what the account has in `DIR.before-<time>`, beside `DIR`, and writes nothing if it cannot. A wrong restore is undone
with `restore DIR.before-<time> --apply --delete-extra`. It holds real data: delete it when you no longer need it, and do not commit it.

**If the whole Supabase project is lost:** make a new project, run `supabase/beta/schema.sql` and `storage.sql`, turn sign-ups off, add the account (Authentication >
Users), set the four variables for it, then `restore DIR --apply` (it says the backup is of another account, and an empty one is allowed). Then put
the new URL and key in this repo's secrets and deploy.

It reads the account again after writing and says if a row is not as asked. A row the server refuses (over 256 KB) is named and the others are
written. Running it twice is safe. A rehearsal: sign in as a separate, empty test account and restore into it; an account that has rows and is
not the backup's own also needs `--other-account`.

**Copying the GitHub store into an account (the move, #45).** It never changes the data repo, so the old notebook stays as it is.
Step by step for the owner, with the rehearsal, the day and going back: [move-to-accounts.md](move-to-accounts.md).

```sh
python3 scripts/sb_backup.py import <data repo>/data                        # dry run: what would be copied, and what cannot be
python3 scripts/sb_backup.py import <data repo>/data --apply --rehearsal    # into a test account
python3 scripts/sb_backup.py import <data repo>/data --apply                # the real copy
```

0. Once: run `storage.sql` in Supabase (above). Without it `--apply` stops at the first file, before any row is written.
1. On the day, close the old notebook (next section), then open it on every device, online, and wait until the bar is there and nothing waits to be saved. Edits
   still waiting on a device are not in GitHub. Not for a rehearsal.
2. `git pull` the data repo, on `main`, and read what it answers. `--apply` asks GitHub if this is the newest copy, and refuses an old one, another
   branch or folder, and one with changed or missing files (in `files/` too, byte by byte). `--any-copy` skips that check.
3. Set the four variables for the account to fill, and do not open the app with that account before the copy. For a rehearsal use a test account and
   `--rehearsal`: it leaves out `settings/calendar` and `settings/sleepcal`, the links to the owner's own Google scripts. **Without it, a meeting
   changed or deleted in the test account changes the owner's real calendar.** Afterwards empty the test account's folder (Storage > `notebook`): its copy counts in the same 1 GB.
4. Dry run, then `--apply`. It must end with `PASS: no difference`. On `FAIL` the last line says what to do.
5. After the real copy, use only the new address. An edit that still reaches the old notebook (a device that was offline) is not in the new one. The old notebook names it on
   that device, and for all of them: `git pull`, `backup DIR`, then
   `compare DIR --github <data repo>/data` lists it (with everything written in the new one since), to be typed again by hand.

- Every collection is copied, with ids and values as they are. Not one row is written if any of them cannot be stored (over 256 KB, a name that is too
  long, not an object): they are named, to be fixed first.
- It writes down what is in no data file: `welcomed` and `introDone` in `config/app` (or the owner gets the new user's welcome), and the kinds and
  routine items the owner's page has in its code when they were never saved. Half an emoji and NUL are left out. Every such row is listed.
- An account that has other rows is refused. `--replace` makes it the same as GitHub: rows are overwritten **and deleted**, files are deleted (the dry run names them), after a copy is saved
  in `<data repo>.before-<time>`, beside the repo. Never use it once the account is the one in use. That copy holds real data: do not commit it.
- A run that stopped half way: run the same command again. If it had `--replace`, the error names the folder with the account as it was; keep it.
- GitHub is asked for its newest commit again at the end: an edit that arrived while the copy ran is an error, not a `PASS` (`git pull`, then copy again). `compare --github` asks too, and gives
  no `PASS` for an old copy of the data repo. Without `--rehearsal`, a `NOTE` says when the old notebook still takes edits (no `data/moved.json`).
- To undo a copy into an account that was empty: delete its folder in Supabase (Storage > `notebook` > the folder named with its user id), then the account
  (Authentication > Users), and add it again. An account deleted first leaves its files there.
- **Files** (`files/` in the data repo, beside `data/`) go first, then the rows, so a row never names a file that is not there. Each gets a new name with the hash of its
  contents, which is written in the row's `path`; nothing else in the row changes. At the end every file is downloaded again and its SHA-256 compared: no `PASS` while one is missing
  or different. A row or a countdown card whose file is not in the data repo, or is over 20 MB, stops everything before anything is written, and is named. Files that no row
  names are listed and left out.

### Closing the old notebook (`src/js/46_moved.js`, #45)

A file `data/moved.json` in the data repo, on `main`, makes the notebook with its data in GitHub to read only, on every device. What is in it does not matter.

```sh
cd <data repo> && git pull && echo '{}' > data/moved.json && git add data/moved.json && git commit -m "The notebook moved" && git push       # close
cd <data repo> && git pull && git rm data/moved.json && git commit -m "Open the old notebook again" && git push                               # open again
```

- The code has to be on every device before that day: publish it some days earlier, and open the notebook once on each device.
- It is seen when the page opens, every minute, and before a save when the last look is older than a minute (`look`, `mark` in `35_github_store.js`), from the list of files that is
  asked for anyway. A device remembers it (`gh-moved`), so it holds with no network. A device that is offline that day does not know, and still takes edits.
- What was typed before it was seen is still sent, and a file on its way up is waited for (`movedLastWords`). Edits that reach GitHub from then on, or in the minute
  before, are named in the bar until they are ticked off (`gh-late`, on that device only). A deletion is named too.
- After that nothing is written: `write()` rejects (`e.closed`), file uploads and the calendar are refused, and an action of the user says so. Boxes and the script editor take
  no words, and a form that was open stays open with its words. The journal's Obsidian file is left to the new notebook.
  Searching, the assistant and the shared clients go on. An account and the trial copy are not touched.
- A list of files that fails or does not answer holds a save back 5 seconds at most, once a minute. What is saved meanwhile, or in the minute before the mark is seen, is named only
  if the page is still open when it is seen. `compare --github` lists every such edit.
- `tests/t_moved_notebook.py`, `tests/t_moved_words.py`.

To compare again later: `backup DIR`, then `compare DIR --github <data repo>/data`. The rows that `import` completed count as equal. After a `--rehearsal`,
the two script links it left out are listed as «only in github».

**Tasks from the Mac (#45).** `scripts/daftar_tasks.py` adds and edits the tasks of one account, for an AI assistant or the terminal.

```sh
python3 scripts/daftar_tasks.py login                          # once: you type the email and password
python3 scripts/daftar_tasks.py list --search report
python3 scripts/daftar_tasks.py show <id>                      # with its notes
python3 scripts/daftar_tasks.py add "Call the client" --area work --pri red --day today
python3 scripts/daftar_tasks.py edit <id> --due 2026-12-31
python3 scripts/daftar_tasks.py done <id>                      # or: reopen <id>
python3 scripts/daftar_tasks.py export ~/some/folder           # tasks.json and focus.json, as in the data repo
python3 scripts/daftar_tasks.py logout
```

`export` replaces `tasks.json` and `focus.json` in the folder. They hold real data, so a folder inside this repo is refused, and only
your user can read them. When reading fails, or the account has no tasks, the old files stay.

Only the session is kept, in the Mac's Keychain (item `daftar-tasks`), never the password. It changes only the fields asked for, on
the row as it is now; the notes too: `--append-notes` adds to what is stored at that moment, and `--notes` is refused when another device
wrote some meanwhile. When no answer comes, it looks whether the save arrived before it says that it failed. When the second task of a command
fails (a main task, sub-tasks), it says what to run. It deletes nothing and writes no event log, so moving a task to a later day here is not counted as a
postponement: a day set or removed here starts the count again (`ppFrom`). Any program running as you can read the Keychain item, and the session in it can do everything the account can,
not only what this tool does. A task tied to a project, note, video, book or lesson is finished in
the app, which updates the other side too. The open page shows a change after its next check. Tests: `tests/t_sb_tasks.py`.

**Nightly backup.** `scripts/templates/supabase-backup.yml` is a workflow for the owner's **private** data repo (it does nothing in a public
one). It commits a `backup/` folder, so git keeps every night's version, and `backup-last-check.txt` every night. **Look at that date now and
then:** GitHub sends an email when a run fails, not when runs stop. To turn it on:

1. Copy the file to `.github/workflows/supabase-backup.yml` on the default branch of the private repo.
2. Replace `REPLACE_WITH_COMMIT_SHA` with the full commit id of `daftar-malek`'s `main` whose `scripts/sb_backup.py` you have read. That
   script receives the password, so a later change in this public repo does not reach the job until you change the id. To have the files in the backup
   too, move it to a commit that has them (after 24 Dec 2026) and copy the template again: its message for exit code 3 changed.
3. In the private repo, Settings → Secrets and variables → Actions, add `DAFTAR_SB_URL`, `DAFTAR_SB_KEY`, `DAFTAR_SB_EMAIL`, `DAFTAR_SB_PASSWORD`.
4. Actions → «supabase backup» → Run workflow. Check that the run is green and that `backup/manifest.json` counts the rows you expect. The next
   day, check that the scheduled run is there too.
5. GitHub emails whoever last changed the schedule in that file, so the owner should be the one who adds it. The email comes when a run fails (
   Settings of your GitHub account → Notifications → Actions). After a password change,
   update the secret.

Tests: `tests/t_sb_backup.py`, `tests/t_sb_import.py`, `tests/t_sb_files*.py` (all through `sb_server.py` and `sb_mock.py`) and `tests/t_beta_moved.py` (the page on a moved notebook).

## Shared space (`supabase/space/`, #115)

The database for shared projects. **Nothing here runs by itself:** the SQL is applied to the live Supabase project by hand, by Malek.

**In the app** (`src/js/44_shared.js`, «العمل» ← «العملاء» ← «المشتركون», `#/shared`): sign in, make a space, invite with a link, see every shared
client on one page and add one. A space is a project, a client is a project under it. Agreements are not on the page yet.
- **A client's page** (`src/js/45_shared_client.js`, `#/shared/<id>`): videos and tasks, open and done, rename, archive (the owner) and bring back. Only who a
  thing is on can change it, or anybody when it is on nobody; the server decides (`share_private.item`), the page only hides the buttons. An edit keeps the `rev` it was
  opened with, so it never writes over the partner's without saying so. A form with nothing changed is not sent: the server would raise the item's `rev`
  without raising the client's, and the page would refuse the next real edit. After «changed» the client is read again whatever its `rev` says.
- **Names:** the owner changes the space's name beside its title (`project_save` with a version), and everybody, in «الأعضاء والرابط», their own name in it (`project_member_name`: in the space and in every client under it at
  once; a name somebody there has is refused). `not_yet` is said when the page is newer than the database.
- **One change at a time** (`shSave`). While one runs, any press says to wait: nothing is queued and nothing is dropped in silence. What went wrong is said in the line or row it is about (`shS.at`, `shHere`), or at the top, and is brought into sight.
- It needs an account (email and password, made by Malek in Supabase; sign-up is closed), not a notebook. A browser with no notebook that opens an
  invite (`#/invite/<token>`), or is signed in, shows only this section (`shAlone`): no menu, and `goView` leads nowhere else. A member who opens his used link again gets to the space (`shMyLink`). The connect screen has a button to it.
- **Whose name a save goes out in:** when another account signs in from another tab, `shForget()` redraws the page at once, so no form of the last account is left to send, and no message made of its data to read. The late answer to a token renewal is used only while the same
  person is signed in (`sbToken`), and a save that the server refused for its token is not sent again with somebody else's (`sbRest`).
- **What is typed and not saved** is in `shS.typed` by the id of its box (which names the client or the item), and an open form in `shS.drafts` with
  the `rev` it was opened with. Looking elsewhere keeps both; saving, cancelling, or a partner who finished the item (it says so, with the words) removes them; until then the item's row says that there is an unsaved edit. When the session ends by itself they
  wait in `shS.kept` for the same person; signing out in that tab, or another account, drops them. Nothing of it is written to the browser, so a reload loses it (in the beta the other tabs of the account reload when a session ends).
- **A save sent again after a lost answer** may be refused (409, `gone`, `not_yours`) because the first one did arrive: `shS.checks` compares with the list before the page says that
  something failed. A save that fails after the person left the page is said in a message.
- **Undo after a delivery** is in its message, and in «المكتمل». It sends the stage from before (`shS.from`); after a reload it is not known, and the video goes back to in progress.
- **Deleting an account** in the beta leaves its shared clients (`account_gone`, below), and the downloaded copy does not have them: the account window says both when the account has any.
- Its session (`src/js/43_account.js`) is apart from the notebook on GitHub: signing in or out never touches the notebook. In the accounts page it is the notebook's own session. «افصل المتصفح ده» in `/old/`
  does **not** sign out of the account at `/`: that is done there, in «حسابي».
- The page asks `project_list` every 4 seconds while it is open (up to 30 when the server does not answer, a minute after a 429, never in a hidden tab), and `project_state` only for a space whose `rev` changed.
- **Which builds have it:** the accounts page (`/`) only; `/old/` is built without the project. `build.py` takes `DAFTAR_SB_URL` and `DAFTAR_SB_KEY`; without them the section is not there. The
  trial copy and the previews have no project on purpose: what is tried there must not reach the real shared clients.
- Tests: `t_shared_clients.py` (the list), `t_shared_work.py` (one client, with `shared_client_kit.py`) and `t_shared_review.py` (what the review of #130 found), two people in two browsers on the real schema (`tests/shared_world.py`, `tests/shared_mock.py`).
  `python3 t_shared_clients.py lost` runs one part.

- **To apply:** Supabase > SQL Editor, the beta's project: run `supabase/space/schema.sql` (after
  `supabase/beta/schema.sql`; safe to run again), then `supabase/space/rls_test.sql`. The second one ends with an error on purpose, which rolls it back; the text must start with `ALL PASSED`.
  `delete_my_account()` in the beta's file locks the shared projects first (`share_private.leaving`), so when that changes, run both files again, the beta's first.
  An account deleted in Supabase > Authentication does not go through it: at the same moment as a partner's save it can fail with «deadlock detected». Delete it again.
- **Two levels and no more:** `projects(id, parent_id)` and `project_members(project_id, user_id, role)`. A member of a parent sees
  the parent and every project under it, also ones added later. A member of a project under it sees that one only: nothing of the
  parent or the others, and no people who are not on it (`money: false`, and a person in the list who has no row in `project_members`, do tell them that something is above it, not what). A trigger refuses a third level. The price of an
  agreement, and changing or approving the agreement, are for the people of the top level (the parent, or a project with none).
- **Owner:** one per project; under a parent it is the parent's owner. Inviting, moving, archiving and removing are the owner's.
  Only the owner puts the first project under another; after that any member of that parent may add more, and rename any of them.
  Names are one per person among people who see each other (`name_taken`, also on a move).
- **Ten people at most** on any project, the inherited ones counted; an owner has at most 100 projects without a parent, a parent 200 under it,
  a project 3000 items. What is archived does not count, and may be refused (`full`, `too_many`) when it is brought back.
- **Moving** (`project_move`) is asked twice: without `p_confirm` it only answers who would start (`gains`) and who would stop (`loses`)
  seeing the project, who would start seeing its price (`sees_price`), how much open work would be on nobody (`unassigns`) and how many
  open invites would be cancelled (`cancels`: a move always cancels them), with `check`; sending `check` back does it. The page must
  say that the new people also see the old work and log, and show `sees_price` before asking.
- **Losing access** (moved out, removed, left, account deleted): what was on the person is on nobody; their name stays on old work.
  `project_member_remove` and `project_leave` answer `still_sees` (they still have it through the parent) and `also_on`
  (projects under it they were added to by themselves, archived ones too).
  Invites that would bring them back are cancelled, by email and by link, the parent's too.
- **A deleted account** that owned a parent hands it to the member of the parent who has been there longest. Someone on one project
  under it only is never made an owner: with nobody else on the parent, the parent is closed and such a project goes on without one. Its price and agreement are then closed
  to everyone, and nobody can invite or archive it. A project that was archived with its parent stays archived. The deleted owner's
  open invites are cancelled.
- **Reading** is decided by row level security. **Writing** goes only through the `project_*` functions; no table can be written
  directly, so nobody can write in another person's name, and the log cannot be changed. The helpers the rules use are
  `security definer` functions with an empty `search_path` in `share_private`, which the API does not expose.
- **Coming in:** a link for one person, or an email address, to a parent or to one project; it names only that one. The email invite waits
  inside the page for the account that has that (confirmed) address; **no message is sent**, and the answer never tells whether the
  address has an account. This is safe only while «Confirm email» is **on** in Supabase > Authentication.
- `project_archived()` lists what its owner archived, to bring it back with `project_archive(id, false)`.
- `project_list()` lists what I can reach; `project_state(project, rev)` answers with everything the page shows of one, or `null` when
  nothing changed since `rev`.
- Two people changing one thing: every save carries what the person was looking at (`rev`, a `version`, or the stage) and
  is refused with 409 when it is no longer so. A save whose answer got lost can therefore get 409 when
  sent again (an invite, 410): on 409, 410 or 403 the page reads again and compares before it says that something failed. Errors are an HTTP status plus one word (`not_member`, `not_owner`, `not_yours`, `changed`, `gone`, ...).
- Only a video at «اتسلم» (`delivered`) counts, from the agreement's start day (`done_on`, the day in Cairo). The first day of the current
  agreement splits them: delivered before it they stay with the closed agreement (`deal_id`), from that day on they count on the current
  one, whether the renewal is written late or before its first day (until then `project_deals` has the closed one, still running). Deleting is archiving. A private client is never stored here: it stays in its owner's notebook.
- **Tests:** `t_space_share` (the two levels, allowed and refused), `t_space_share_review` (what a review found) and `t_space_db` (invites,
  agreements, work, the log, conflicts) load the
  two real schema files into a real Postgres (PGlite, through `tests/space_db.mjs`). It has one connection, so they do not prove the
  locking under parallel writes. **`python3 tests/space_locks.py` does:** it needs Docker with `postgres:17`, so CI does not run it. Run it by hand after every
  change to `supabase/space/schema.sql` or to `delete_my_account()`. It starts its own Postgres without a network port, runs `rls_test.sql`, about 25 pairs of requests at the same moment,
  and 20 seconds of random writes from 8 connections, then checks what must always hold (two levels, ten people, one owner, one name each, no work on somebody who left).
- **Known limits, accepted (#130):** a person who was invited can still slow the others down on purpose with very many clients and items (200 clients in a space,
  3000 items in a client, no limit for the space as a whole). The owner removes them.

## Workflow (everything through branches + PRs)

1. Start from an issue in the **Ready** column of the [Daftar roadmap](https://github.com/users/mwarith/projects/1) board (or open one with the goal and a "Done when" list).
2. `git switch -c feat/short-name origin/main` (or `fix/…`, `docs/…`, `chore/…`). A `git worktree` keeps `main` clean.
3. Build test-first: a failing test, the smallest fix, then clean up. Run the relevant tests locally.
4. Before the PR: run the `full-review` skill and fix what it finds.
5. Open a PR into `main` with the template. CI runs the whole list; the PR gets a preview link to try it for real.
6. A human merges when `tests` is green. Merging deploys the whole site automatically.

Rules (full list in `CLAUDE.md` and `CONTRIBUTING.md`): never push directly to `main`; never commit tokens, keys, real names or
real user data; never commit a built page; update this guide in the same PR as any
change to a command, path, setting or behaviour.
