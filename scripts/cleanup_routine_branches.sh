#!/bin/bash
# Delete old claude/* branches of the scheduled routines once main holds everything on them.
#
# A branch is deleted only if all of this is true:
#   - its last commit is at least MIN_AGE_DAYS old, so a session that is still running keeps its branch
#   - its last commit, and every commit that main lacks, was written by a routine
#   - it removes no file, and every file version on it is already in main's history
#   - no open pull request from it has a comment or a review
#   - nobody has pushed to it since it was checked
# Deleting a branch closes its open pull request. If the pull requests cannot be read, nothing is deleted.
#
# Run it in a full clone with main checked out. DRY_RUN=1 lists the branches and deletes nothing.
set -euo pipefail

MIN_AGE_DAYS="${MIN_AGE_DAYS:-2}"
DRY_RUN="${DRY_RUN:-0}"
ROUTINES='^(ccs-news-routine|ccs-news-shadow)@co2crc\.com\.au$'

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

git fetch -q --prune origin '+refs/heads/main:refs/remotes/origin/main' '+refs/heads/claude/*:refs/remotes/origin/claude/*'
git rev-list --objects refs/remotes/origin/main | cut -d' ' -f1 | sort -u > "$WORK/in-main"

if ! gh pr list --state open --limit 1000 --json headRefName,comments,reviews \
     --jq '.[] | select((.comments | length) + (.reviews | length) > 0) | .headRefName' > "$WORK/discussed"; then
  echo "::warning::The pull requests could not be read. No branch was deleted."
  exit 0
fi

NOW="$(date +%s)"
DELETED=0
KEPT=0

keep() { KEPT=$((KEPT + 1)); echo "keep   $1: $2"; }

git for-each-ref --format='%(objectname) %(committerdate:unix) %(refname:lstrip=3)' 'refs/remotes/origin/claude/' > "$WORK/branches"

while read -r SHA WHEN BRANCH; do
  if [ $((NOW - WHEN)) -lt $((MIN_AGE_DAYS * 86400)) ]; then
    keep "$BRANCH" "recent"; continue
  fi
  { git log -1 --format='%ae' "$SHA"; git log --format='%ae' "refs/remotes/origin/main..$SHA"; } > "$WORK/authors"
  if grep -qvE "$ROUTINES" "$WORK/authors"; then
    keep "$BRANCH" "has a commit that no routine wrote"; continue
  fi
  if grep -qxF "$BRANCH" "$WORK/discussed"; then
    keep "$BRANCH" "its pull request has a comment or review"; continue
  fi
  if ! BASE="$(git merge-base refs/remotes/origin/main "$SHA")"; then
    keep "$BRANCH" "shares no history with main"; continue
  fi
  git diff-tree -r --no-renames "$BASE" "$SHA" > "$WORK/changes"
  if awk '$5 == "D" { found = 1 } END { exit !found }' "$WORK/changes"; then
    keep "$BRANCH" "removes a file"; continue
  fi
  awk '{ print $4 }' "$WORK/changes" | sort -u > "$WORK/versions"
  if [ -n "$(comm -23 "$WORK/versions" "$WORK/in-main")" ]; then
    keep "$BRANCH" "holds a file version that main lacks"; continue
  fi
  if [ "$DRY_RUN" = "1" ]; then
    DELETED=$((DELETED + 1)); echo "would delete $BRANCH $SHA"; continue
  fi
  # The lease refuses the deletion if the branch moved after the check.
  if git push -q "--force-with-lease=refs/heads/$BRANCH:$SHA" origin ":refs/heads/$BRANCH" < /dev/null; then
    DELETED=$((DELETED + 1)); echo "delete $BRANCH $SHA"
  else
    keep "$BRANCH" "changed during the check, or could not be deleted"
  fi
done < "$WORK/branches"

if [ "$DRY_RUN" = "1" ]; then
  echo "Dry run: $DELETED would be deleted, $KEPT kept."
else
  echo "$DELETED deleted, $KEPT kept."
fi
