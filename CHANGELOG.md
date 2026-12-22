# Changelog

Changes up to 22 Dec 2026, newest first. Newer ones are in [`changes/`](changes/), one file per pull request: do not add lines here.

## 2026-12-22

- **New calm colours, two looks:** «ميرمية» (sage) is the default and «رمل» (sand) is a choice in Settings under «الدفتر», each in light and
  dark, kept on the device. Dark is clearer and has no paper dots. One font (IBM Plex Sans Arabic) and six text sizes on every page of the notebook,
  notes and content included, and the browser's bar takes the paper colour. (#124)
- **Red is no longer a colour alone:** the box of a «مهم جداً» task has a «!» in it. (#124)
- **A picture of your own behind a countdown** (Malek's notebook and the trial copy): pick one under «اللون». It is made smaller on the device, without
  the place and time it was taken, and kept in the private data repo. A shared link carries only its colours, blurred, never the picture.
- **The quick box understands «غداً», «بعد غد» and «اليوم»** next to «بكره» and «النهارده», for tasks and meetings. «اليوم» stays in the title
  when it is part of a name or phrase («اليوم الوطني»، «طول اليوم»، «خطة اليوم»), «اجتماع على الغداء» is no longer read as tomorrow,
  and a day typed right before «!» now shows while typing. (#101)
- **Beta, safer accounts and saving:** logging out ends the session on the server and in the other open tabs; a new password signs the
  other devices out within an hour; «رجّع داتا من ملف» brings back projects, daily sheets and money months too and names what it leaves out; a failed
  read never overwrites a newer edit from another device; the once-a-minute check downloads only what changed. An item too big to save is named and no longer blocks the rest, and a crafted
  file cannot run code in the page. (#11)
- **A shared countdown updates itself:** a page left open on someone's screen opens the new version by itself, so links sent before stay current.
- **Date and time picker in the notebook's own look** (on a computer): every date and time field shows its value in Arabic and opens an
  Arabic calendar (week from Saturday, quick month and year) or three columns to turn (hour, minute, ص/م), in light and dark. Phones keep their own picker.
- **Calendar arrows point the right way:** the arrows that turn the months pointed inwards, at the month's name. They now point outwards,
  sit in clear round buttons, and the new month slides in from the side you pressed.
- **Countdown, clearer numbers:** days, hours, minutes and seconds each sit in their own box, left to right like a digital clock, and a
  unit that has run out goes away instead of showing «00 يوم», so what is left gets bigger. In the notebook and on the shared page.
- **The countdown in «النهارده» counts,** with one big number beside the name. A week or more away: days. Closer: days and hours. On the last
  day: hours and minutes. In the last hour it runs by the second. A long name gets two lines on a phone.
- **The main column is for the tasks:** on a wide screen the countdown and the reminder to fill the daily sheet sit in «ملخص النهارده» at the
  side. On a phone, or with that panel hidden, the countdown is under the tasks and the reminder stays on top.
- **The arrows between days** in «اللي خلص» point outwards too.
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
- **Sleep comes from the calendar by itself** (Malek's copies only): any of the last 60 finished days with no sleep stored is filled from the
  Google Calendar script, even when that day's sheet was never opened. Settings shows how many of the last 14 days have data. (#74, #76)
- A task finished after midnight now counts for the evening before in the daily sheet, so that day is not called a low day by mistake. (#76)
- **Postponement counter starts when the task was created.** A task added today with an old date no longer shows «اتأجل» for days before it existed. (#7)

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
