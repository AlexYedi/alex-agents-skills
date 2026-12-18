#!/usr/bin/env bash
# Install local git hooks for alex-agents-skills development.
# Issue: YED-35
#
# This script is opt-in. Run once per clone (re-run to upgrade the hooks):
#   bash scripts/install-git-hooks.sh
#
# What it installs — the same hook body under three names, so the user-scope
# plugin tracks this repo however HEAD moves:
#   post-commit   — after you commit locally
#   post-merge    — after `git pull` / `git merge` (e.g. a PR merged on GitHub)
#   post-rewrite  — after `git pull --rebase` / `git commit --amend`
#
# Only `main` ships: the marketplace reads a release clone
# (~/Documents/GitHub/alex-agents-skills-release) that the hook fast-forwards to
# the dev clone's main. If the dev clone is on another branch, or the commit is
# in a worktree, the hook logs a skip and changes nothing.
#
# Why reinstall instead of `claude plugin update`: update is a no-op unless the
# version in .claude-plugin/plugin.json changes, so ordinary skill edits never
# propagated. The hook uninstalls and reinstalls (keeping plugin data), which
# copies the repo's current state regardless of version. It skips the work when
# the last successful install (stamped in .git/) is already HEAD.
#
# Git hooks live in .git/hooks/ which is local (not tracked). That's why this
# is a one-time setup script rather than a tracked hook file.

set -euo pipefail

REPO_ROOT=$(git rev-parse --show-toplevel 2>/dev/null) || {
  echo "ERROR: not inside a git repository" >&2
  exit 1
}

HOOKS=(post-commit post-merge post-rewrite)
MARKER="alex-agents-skills auto-update"

for h in "${HOOKS[@]}"; do
  p="$REPO_ROOT/.git/hooks/$h"
  if [ -f "$p" ] && ! grep -q "$MARKER" "$p" 2>/dev/null; then
    echo "ERROR: a $h hook already exists and is not ours:" >&2
    echo "  $p" >&2
    echo "Refusing to overwrite. Move/inspect the existing hook, then re-run." >&2
    exit 1
  fi
done

for h in "${HOOKS[@]}"; do
  p="$REPO_ROOT/.git/hooks/$h"
  cat > "$p" <<'HOOK_EOF'
#!/usr/bin/env bash
# alex-agents-skills auto-update hook (YED-35)
# Reinstalls the user-scope plugin so this repo's current state reaches every
# new session. Runs in the background, fully detached, never blocks git.

command -v claude >/dev/null 2>&1 || exit 0

# Core plugin is on everywhere. Domain plugins are installed but off at user
# scope; a project turns one on with `claude plugin enable <name> --scope project`.
CORE="alex"
DOMAINS="alex-ai alex-eng alex-arch alex-data alex-product alex-gtm alex-consulting alex-research"
MK="alex-agents-skills"
HOOK_NAME="$(basename "$0")"
HEAD_SHA="$(git rev-parse HEAD 2>/dev/null)"
LOG_FILE="${TMPDIR:-/tmp}/alex-agents-skills-plugin-update.log"
LOCK_DIR="${TMPDIR:-/tmp}/alex-agents-skills-plugin-update.lock"
# Our own record of the last commit successfully installed. The gitCommitSha
# in installed_plugins.json is not reliably updated for directory sources.
STAMP="$(git rev-parse --absolute-git-dir)/alex-plugin-installed-sha"
# In a worktree, git exports GIT_DIR/GIT_INDEX_FILE to hooks, and they override
# `git -C` below. Drop them so DEV and RELEASE resolve to their own repos.
unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE
# The marketplace reads RELEASE, a clone that only fast-forwards to the dev
# clone's main. Branch checkouts and worktree commits never reach it.
DEV="$(git worktree list --porcelain | head -1 | sed 's/^worktree //')"   # the dev clone, not a worktree
RELEASE="$HOME/Documents/GitHub/alex-agents-skills-release"

(
  {
    # One refresh at a time. `git commit --amend` fires post-commit AND
    # post-rewrite together; the second waits here, then sees the stamp and skips.
    got=0
    for _ in $(seq 1 60); do mkdir "$LOCK_DIR" 2>/dev/null && { got=1; break; }; sleep 2; done
    echo "----"
    echo "$HOOK_NAME $* @ $(date -u +%Y-%m-%dT%H:%M:%SZ) — HEAD ${HEAD_SHA:0:7}"
    [ "$got" = 1 ] || { echo "lock busy for 2 min — skipping"; exit 0; }
    trap 'rmdir "$LOCK_DIR" 2>/dev/null' EXIT

    [ "$(git -C "$DEV" branch --show-current)" = "main" ] || { echo "skip: dev clone not on main"; exit 0; }
    [ "$HEAD_SHA" = "$(git -C "$DEV" rev-parse HEAD)" ]   || { echo "skip: commit is in a worktree, not main"; exit 0; }
    [ -d "$RELEASE/.git" ] || { echo "!! release clone missing at $RELEASE"; exit 1; }
    git -C "$RELEASE" fetch -q "$DEV" main && git -C "$RELEASE" merge --ff-only -q FETCH_HEAD || { echo "!! release ff failed"; exit 1; }
    echo "release clone at $(git -C "$RELEASE" rev-parse --short HEAD)"

    installed="$(cat "$STAMP" 2>/dev/null)"

    if [ -n "$installed" ] && [ "$installed" = "$HEAD_SHA" ]; then
      echo "already at HEAD — nothing to do"
      exit 0
    fi

    echo "installed ${installed:0:7} != HEAD — reinstalling"
    failed=""
    for name in $CORE $DOMAINS; do
      P="$name@$MK"
      claude plugin uninstall "$P" --scope user --keep-data >/dev/null 2>&1
      claude plugin install "$P" --scope user 2>&1 \
        || { echo "install $P failed — retrying once"; sleep 3; claude plugin install "$P" --scope user 2>&1; } \
        || failed="$failed $P"
    done
    for name in $DOMAINS; do claude plugin disable "$name@$MK" --scope user >/dev/null 2>&1; done
    if [ -z "$failed" ]; then
      echo "$HEAD_SHA" > "$STAMP"
    else
      rm -f "$STAMP"
      echo "!! INSTALL FAILED for:$failed — run: claude plugin install <name>@$MK --scope user"
      exit 1
    fi
    echo "done — restart Claude Code sessions to pick it up"
  } >> "$LOG_FILE" 2>&1
) &
disown 2>/dev/null || true

exit 0
HOOK_EOF
  chmod +x "$p"
  echo "Installed: $p"
done

echo ""
echo "Test it:"
echo "  - Commit, pull, or rebase, then check the log: tail \"\${TMPDIR:-/tmp}/alex-agents-skills-plugin-update.log\""
echo ""
echo "Remove them:"
echo "  rm \"$REPO_ROOT/.git/hooks/\"{post-commit,post-merge,post-rewrite}"
