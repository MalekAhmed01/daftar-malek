- **The player keeps the volume and mute that were set.** Every new player started at full sound and unmuted, so a reload or the next video lost the level. It is now kept in this browser (`wvSound`) and told to the player with its first answer, whether it was set in the app's controls, by the keyboard or on YouTube's own speaker. (`00_watch_state.js`, `52_player.js`, `53_watch_pages.js`; `t_watch_sound.py`)

## news
- مستوى الصوت وكتمه يبقيان كما اخترتهما، حتى بعد تحديث الصفحة.
