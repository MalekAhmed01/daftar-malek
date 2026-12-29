# Code rules

Each rule is here because its mistake came back several times in reviews (numbers are pull requests). Read this before changing anything in
`src/js/` or `scripts/patch_*.py`. How things work is in `development.md`; screens and wording are in `design-rules.md`. Some old code
does not follow these yet; new and changed lines do.

## Saving

1. **Never write a stored document whole.** `update()` for fields, `patch()` for maps, lists and long text (`38_doc_merge.js`), `create()` for a
   new row. `.set()` from an old copy erases what another device added. Know what they skip in silence: `update()` does nothing when the row is
   not there (only `config` rows are made by it), and `create()` does nothing when it is. Good example: `mnySave` in `24_money.js`.
   (#149, #166, #174, #175)
2. **"Not loaded" is not "does not exist".** Before the page writes by itself (defaults, a first row, closing a day), ask
   `await db.current([...])` and stop if it is false. `fresh` only means "read once since the page opened": enough to show "nothing yet", not
   enough to write. (#119, #166, #174, #190)
3. **Replace in this order:** save the new thing, point the row to it, then delete the old one. If a step fails, the old one stays. (#216)
4. **Any request can arrive and lose its answer.** Give every `fetch` a time limit: `ghFetch` for GitHub, `sbFetch` inside `patch_beta.py`,
   `inTime(ms)` (`01_core.js`) elsewhere: `AbortSignal.timeout` is not in older browsers and stops the page there. The same change sent twice must do no harm. (#159, #175, #216)
5. **Say "saved" only when it is true.** Add `capHeld()` (`36_capture.js`) to the message, so it says when the words are only on this device.
   If something was refused or left out, the same message says so.
6. **Undo puts back only what this action changed,** to the values from before. It deletes a row only if this same action made it. For tasks, in
   `01_core.js`: `undoMove` for its day, `undoOf` for any other fields (also of its project), `undoAdd` for a task just added. An undo that fails must
   throw (`undone(await write(…))`): the message then says so and can be pressed again. (#216, #94)
7. **New data has to be known everywhere.** A new collection goes in `BT_COLS` (`patch_beta.py`), or restoring a file drops it, and gets a check in
   `BT_ROW`, or a bad file is taken as it is. What is kept on the device has an owner (`vOwner()`) and is removed at sign-out, in both places:
   `btWipeLocal` (accounts) and `gh-forget` (`35_github_store.js`). The one exception is a file with no other copy (books). Keys never go in a
   file the user downloads.
8. **Every change to saving, files or signing out works in both stores,** GitHub and Supabase, and its test runs on both
   (`page(build=SB_BUILD)` in `tests/harness.py`). Something new asked of Supabase also needs its answer in `scripts/patch_trial.py`, or previews break. The demo's store has only `set`, `update`, `patch` and `delete`: write
   `(r.create||r.set)(row)`, and check that `current()` or `held()` exists before calling it.

## Waiting and typing

9. **After an `await`, check that you are still where you started:** `const f=fOpen; await …; if(fOpen!==f)return`. The user may have opened
   something else. Take a text and its version (`sha`, `path`, `updated_at`) from the same answer. What must happen anyway (clearing a flag like
   `fSaving`, noting that the save worked) goes before that check or in `finally`. (#159, #174, #216)
10. **Keep what is typed in a variable on every `input`,** and draw the box from it. `render()` can come at any moment and keeps a box's text only
    if it has an `id` and the focus. "Cancel" shows what is stored, so keep the typed text apart from it (`draft` and `text` in `fSave`). (#211, #216)
11. **A save that waits for a pause must be flushed when the user leaves:** another section (`goView`), page hidden (`lwLeave` in
    `42_last_words.js`), sign-out (`btPut`). Add an upload on its way to `btSendingFile` and to the `beforeunload` check. (#174, #211, #216)

## Values

12. **Days:** count with `plusDays`, `evAdd`, `prevDay`, `nextDay` or `dayGap`, never by adding milliseconds to `Date.now()`: a day can have 23 or 25
    hours. The time zone is `devTz()`. The device's clock can be wrong: do not use it alone to delete for good. (#207, #216)
13. **Typed numbers:** in a text box read them with `dsNum()` (Arabic digits, separators; made for amounts). It gives `null` for an empty box too, so
    look for empty first. In a `type="number"` box check `validity.badInput`. A number that cannot be read keeps the old value and says so; it never
    becomes 0. (#173, #194)
14. **HTML:** every value goes through `esc()` and sits inside double quotes. When you put HTML in with `.replace()`, pass a function
    (`()=>html`), because `$&` in a title is read as a command.

## Files and style

15. **A new feature has its own file,** named for what the user sees, with a number that is free on `main` and in the open pull requests.
    `14_layout_routes.js`, `28_render.js` and `19_menu_worktabs.js` do not take new features.
16. **Do not wrap a function of the app again** (`{const _g=goView;goView=function…}`). Put your line inside the function itself. If it runs
    while the page is drawn and calls a file numbered after 35, what it calls must be a `function` and what it reads a `var`: the first draw can come
    before that file has run (see the top of `40_book_reader.js`).
17. **Look for a helper before writing one:** `01_core.js` first, then search `src/js/`. `evAdd` is in `20_eventlog.js`, `dayGap` in
    `19_menu_worktabs.js`; `devTz`, `fmtTime` and `okScriptUrl` are in `03_meetings.js`.
    For each task in a list, ask with `parentOf`, `subsOf`, `hasSubs` and `focusOf`, not with `tasks.find` or `tasks.some`: while a page is drawn they
    read from maps (`drawing`, #12). `t_draw_speed.py` counts the looks through the lists.
18. **New lines stay under about 160 characters,** one statement a line, with the comment on its own line above. Leave the lines you do not change as
    they are: a reformatted file cannot be reviewed.
19. **Nothing new only for the owner's copy** unless the issue asks for it: a setting in the account does the same job.
