- **The trial copy and the previews no longer use the data repo.** `/test/` and `/pr-preview/pr-<N>/` are now the page people use at `/` (accounts), with invented
  rows kept in the browser under the copy's own address: no GitHub key, no Supabase project, no request to either (`scripts/patch_trial.py`). (#45)

no news: only the trial copy and the previews change.
