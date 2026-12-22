# Changelog

Notable changes, newest first. Add a line in the same PR as any change a user would notice.

## 2026-12-22

- **A shared countdown updates itself:** a page left open on someone's screen opens the new version by itself, so links sent before stay current.
- **Date and time picker in the notebook's own look** (on a computer): every date and time field shows its value in Arabic and opens an
  Arabic calendar (week from Saturday, quick month and year) or three columns to turn (hour, minute, ص/م), in light and dark. Phones keep their own picker.
- **Countdown, clearer numbers:** days, hours, minutes and seconds each sit in their own box, left to right like a digital clock, and a
  unit that has run out goes away instead of showing «00 يوم», so what is left gets bigger. In the notebook and on the shared page.
- **The countdown in «النهارده» counts:** with a time, it shows the hours, minutes and seconds left (days and hours when it is further away)
  and when it is, instead of only the word «النهارده».
- **The news card stays put** while other settings are saved (it no longer flashes or loses the keyboard), and «كل الجديد» and
  «عدّل الأهداف» take you straight to their group in Settings. Index buttons are 44px on touch screens.
- **Saving to GitHub is safer.** A missing repo or a dead key no longer empties the notebook; an edit to a task deleted on another
  device no longer brings back a half-empty task; the status pill says why saving failed and stops retrying after a while; two open
  tabs no longer overwrite each other's unsent edits; no «اتحفظ ✓» while offline. (#9)
- **Settings page, laid out again:** ten named groups, each in one card with one row per setting (name and explanation on one side, the
  control on the other), and an index that stays beside them on a computer. The crowded «الدفتر» group is split up, everything that
  shows or hides a page is a switch in one place, and the assistant, calendar and GitHub sit together under «الربط بخدمات تانية».
- **«جديد في دفترك» for every notebook:** after an update each account gets one small notification with what is new, on the page without
  blocking it, once per account. It used to exist only in the beta. The whole list is in Settings under «الجديد في الدفتر».
- **Postponement counter starts when the task was created.** A task added today with an old date no longer shows «اتأجل» for days before it existed. (#7)
- **Shared space, first part** (at `/space/`; opens once its database is applied, for invited accounts only): a page of its own where two
  partners see the same clients, what was agreed with each, how much is left, who has what, and «اللي عليّا» from every client.
  A partner is invited by link or by email; the email invite waits for them in the page. (#115)
- **Beta: no needless sign-in.** When the server refused a session before its time (a phone whose clock is behind), the beta asked for the
  password although it could renew the session by itself. Now it renews it, for a password change too, and a sign-in that is never answered
  gives up after 15 seconds instead of waiting for ever.

## 2026-12-21

- **New page «العد التنازلي»** (optional, turn it on in Settings): cards that count the days to a date or since it, in days or weeks,
  with weekly or yearly repeats, on paper or in one of the notebook's pen colours. Each one has its own
  look (big number, clock, calendar leaf, a dot for each day) and colour, with a preview while you make it, and opens as a full page.
  «افتحهم كلهم» shows them all on one page that can be sent as a link.
  One card can sit on top of «النهارده». (#110)
- **Share a countdown:** «ابعت لينك» on a card gives a link that opens a live, full-screen countdown for anyone, without the
  notebook. The link is a fixed copy and cannot be withdrawn. (#110)

## 2026-12-15

- **Beta: deleting your account needs a real confirmation.** A double tap used to delete the account and all its data. Now the first tap opens a box where you type «امسح» and press a separate button. (#90)

## 2026-12-12

- **Deploys are automatic.** Merging into `main` builds and publishes the live notebook, the trial copy and the beta through
  GitHub Actions; every pull request gets a preview. (#4, #5)
- **Security fixes:** stored values can no longer inject code into the page; the Gemini key is sent in a header, not in the
  address; safer markdown links and Word preview; Apps Script links from data are checked; stricter beta import that names
  skipped rows. (#2)
- «أجّله وشيل الديدلاين» in the postpone decision; the daily sheet reads prayers and routine from the notebook. (#3)
- The «نسخة جديدة» bar appears only when the page really changed (the build id is now a hash of the page). (#4)
- Tests run on synthetic data and report failures honestly. (#1)
