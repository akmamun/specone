#!/usr/bin/env bash
# Tags the slim `dist` commit `dist-<tag>` and pushes the `dist` branch and
# that tag in one atomic push (SLIM-TAG-AC01). A pinned plugin install from
# `#dist-vX.Y.Z` then copies only what `dist` holds: no tests, docs or dev files.
#
# Usage: scripts/slim_tag.sh <tag> <source-commit-sha>
# Run from the release checkout with the `dist` branch built and `origin` set.
# Tags are never moved: a re-run of the same build pushes nothing and exits 0;
# a `dist-<tag>` of another build fails and pushes nothing.
set -euo pipefail

tag="${1:?usage: slim_tag.sh <tag> <sha>}"
sha="${2:?usage: slim_tag.sh <tag> <sha>}"
slim="dist-$tag"
export GIT_COMMITTER_NAME="github-actions[bot]"
export GIT_COMMITTER_EMAIL="41898282+github-actions[bot]@users.noreply.github.com"

status=0
git ls-remote --exit-code --tags origin "refs/tags/$slim" >/dev/null || status=$?
if [ "$status" -eq 0 ]; then
  # Read the published tag and dist, never local refs of the same name.
  git fetch --quiet --no-tags origin \
    "+refs/tags/$slim:refs/tags/$slim" "+refs/heads/dist:refs/remotes/origin/dist"
  # A re-run keeps only what this workflow made: an annotated tag by the bot,
  # naming this source commit, on a commit of the published dist branch.
  if [ "$(git cat-file -t "refs/tags/$slim")" = tag ] \
    && [ "$(git for-each-ref --format='%(taggername)' "refs/tags/$slim")" = "$GIT_COMMITTER_NAME" ] \
    && git for-each-ref --format='%(contents)' "refs/tags/$slim" | grep -qxF "Source-Commit: $sha" \
    && git merge-base --is-ancestor "refs/tags/$slim^{commit}" refs/remotes/origin/dist; then
    echo "$slim is already published for $sha; nothing pushed"
    exit 0
  fi
  echo "::error::$slim already exists and was not made by this release; release tags are never moved" >&2
  exit 1
elif [ "$status" -ne 2 ]; then
  echo "::error::could not read the remote tags (git ls-remote exit $status)" >&2
  exit 1
fi

git tag --annotate "$slim" dist \
  --message "specone $tag: slim install (the dist branch at this release)" \
  --message "Source-Tag: $tag" \
  --message "Source-Commit: $sha"
git push --atomic origin "refs/heads/dist:refs/heads/dist" "refs/tags/$slim:refs/tags/$slim"
echo "pushed dist and $slim"
