no news: fixes of the statuses, the inbox and the undo that come in the same release

- A tick right after typing in a task's window no longer opens the task again: the words are saved before it. «رجوع» after closing the window takes back the project and the day chosen in it too, and a step written in since it was added goes to the bin.
- A client's task reopened on a later day is in today, not lost; its delivery day follows the finish day; work finished before a first agreement starts is left to be delivered by hand; a double tap in the inbox answers for one task. (`14_layout_routes.js`, `33_tasks_editor.js`, `59_client_status.js`, `60_client_inbox.js`, `daftar_tasks.py`)
