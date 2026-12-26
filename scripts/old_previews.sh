#!/bin/sh
# Takes off the site (the gh-pages branch) every /pr-preview/pr-<N>/ whose pull request is not open any more. The deploy runs it (deploy.yml).
#   sh scripts/old_previews.sh "12 34"     the numbers of the open pull requests: only their previews stay. "" = none is open
# preview.yml removes a preview when its pull request closes, but that job is dropped when a newer one waits for gh-pages, and does not run at all for a pull
# request closed with conflicts. Nothing is checked out: the new tree is made in an index of its own, and pushed without force.
set -e
die() { echo "old_previews.sh: $1" >&2; exit 1; }
[ $# = 1 ] || die 'usage: sh scripts/old_previews.sh "12 34"'
open=" $(printf '%s' "$1" | tr '\n' ' ') "
case "$open" in *[!0-9\ ]*) die "not a list of pull request numbers: $1" ;; esac
git fetch -q origin gh-pages
site=$(git rev-parse FETCH_HEAD)
GIT_INDEX_FILE=$(mktemp -u); export GIT_INDEX_FILE; trap 'rm -f "$GIT_INDEX_FILE"' EXIT
git read-tree "$site"
gone=""
for d in $(git ls-tree --name-only "$site" pr-preview/ | grep -E '^pr-preview/pr-[0-9]+$' || true); do
  n=${d#pr-preview/pr-}
  case "$open" in *" $n "*) ;; *) git rm -r -q -f --cached "$d"; gone="$gone $n" ;; esac
done
[ -n "$gone" ] || { echo "no old previews"; exit 0; }
bot="github-actions[bot]"; mail="41898282+github-actions[bot]@users.noreply.github.com"
new=$(GIT_AUTHOR_NAME="$bot" GIT_AUTHOR_EMAIL="$mail" GIT_COMMITTER_NAME="$bot" GIT_COMMITTER_EMAIL="$mail" \
  git commit-tree "$(git write-tree)" -p "$site" -m "Remove previews of closed pull requests:$gone")
git diff --quiet "$site" "$new" -- . ':(exclude)pr-preview' || die "the new site lacks more than previews: nothing is pushed"
git push -q origin "$new:refs/heads/gh-pages"
echo "removed the previews of:$gone"
