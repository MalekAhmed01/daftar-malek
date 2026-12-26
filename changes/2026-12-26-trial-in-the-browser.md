- **The trial copy and the previews no longer use the data repo.** `/test/` and `/pr-preview/pr-<N>/` are now the page people use at `/` (accounts), with invented
  rows kept in the browser under the copy's own address: no GitHub key, no Supabase project, no request to either (`scripts/patch_trial.py`). The browser tab of an account that gave its notebook no name says «دفتري», not the owner's name. (#45)

no news: the trial copy, the previews, and one name in the browser tab.
