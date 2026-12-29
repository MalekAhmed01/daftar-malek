# Design rules

For every new screen, button, message, form, list or window. The colours, sizes and looks themselves are described in `development.md` ("Layout of
this repo", the css part). Where old screens do not follow a rule yet, new ones still do.

## Look

1. **Colours only as variables** from the top of `base.css`, with no colour code as a fallback, and a colour is never the only sign. Text is readable
   (4.5:1) in both looks, each in light, black and graphite.
2. **Text sizes:** 12, 13, 15, 17, 20 and 26px. **Corners:** the `--ct-r-*` variables in `app.css`, not a new number.
3. **One filled button in a page.** A form or bar that opens with its own main button turns the other one plain.
4. **A new page is added to the page lists of the shared tests:** `VIEWS` in `t_colors.py` and `t_widths.py` and,
   if it has a main button, `STATES` in `t_main_action.py`.

## Phone

5. **Controls are at least 44 by 44px on a touch screen** (`@media (pointer:coarse)`, `--ct-ctl-touch`), and no text there talks about Enter or
   shortcuts. Test with a real touch context (`touch(w)` in `t_phone_pages.py`): a narrow computer window is not a phone.
6. **Nothing covers a button.** What is fixed at the bottom sits above the phone's bottom bar and the running timer: copy the `.toast` rules in
   `app.css` (`--pomo-h`, `safe-area-inset-bottom`). Look at 390, 800 and 1280px with the timer on.
7. **The phone's Back closes the top window.** Every new window is in `OVS` (`14_layout_routes.js`), opens and closes with its `hidden`
   attribute, and listens for Escape on `document`: Back sends an Escape.

## Right to left, names and numbers

8. **What the user typed gets `dir="auto"` and `text-align:right`** (the writing box of notes and the journal is the exception: there each line follows its own words)**,** and at 600px and under it has room to wrap to two lines before it is cut. Try one
   long Arabic name and one English name. Copy `.hb-nm` (`dir` in `23_habits.js`, the look in `app.css`).
9. **Arrows are drawn (SVG), not typed.** Back is on the right and points right (`pkArr` in `31_date_picker.js`). Spacing uses `margin-inline`,
   `padding-inline` and `inset-inline`.
10. **Digits are 0-9, dates are in Arabic,** through the helpers: `fmtDay`, `fmtShort`, `fmtTime`, `mnyFmt`.

## States and messages

11. **Every list has its own text for four cases:** loading, failed (with a retry button), nothing yet (with the first step), and nothing left or no
    match. "Empty" is never shown before the data has arrived. Good example: `contentView` in `17_content_templates.js`.
12. **An error stays under its field until the user changes that field** (`cdnBad` in `29_countdown.js`), not only in a message that closes by itself. It says what
    happened and what to do now, with no code or status number. A form that could not be saved stays open with everything in it.
13. **Do it, then offer undo** (`toast(text, undo)`). Ask first only for what cannot be undone, in a separate step; deleting an account also needs a
    typed word. Do not add more "press again to confirm" buttons: a double tap goes straight through.
14. **One word for one thing on every screen,** from the table in issue #101. Look for the same action in `src/js` before naming a button. The
    `## news` lines follow the same wording.

## Windows and redraws

15. **A window takes the focus, keeps Tab inside, closes with Escape, and gives the focus back** to the button that opened it. Copy `capOpen`,
    `capClose` and the `keydown` listener in `36_capture.js`.
    A window with no `Tab` of its own is added to `kbWin` (`62_keyboard.js`), which keeps the cursor in it. `t_keyboard.py` walks through them.
16. **A redraw changes nothing for the user:** typed text, cursor, focus and scroll place stay, and no animation plays again.
