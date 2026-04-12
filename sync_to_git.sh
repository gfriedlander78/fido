#!/bin/bash
# ============================================================================
# sync_to_git.sh
# Copies changed files from the Windows project folder into the WSL2 git repo
# and commits them.
#
# Usage (from WSL2):
#   chmod +x sync_to_git.sh
#   ./sync_to_git.sh
#
# This script copies from the Windows-mounted project folder into your
# WSL2 git clone at ~/office-dog-bot, then commits to dev/wip.
# ============================================================================

set -e

# --- Paths ---
WIN_PROJECT="/mnt/c/Users/Greg/Documents/Claude/Projects/robot dog"
GIT_REPO="$HOME/office-dog-bot"
BRANCH="dev/wip"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

info()  { echo -e "${GREEN}[OK]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!!]${NC} $1"; }

# --- Preflight ---
echo ""
echo "========================================="
echo "  Sync Windows project -> WSL2 git repo"
echo "========================================="
echo ""

if [ ! -d "$GIT_REPO/.git" ]; then
    echo "Git repo not found at $GIT_REPO"
    echo "Clone it first: git clone https://github.com/gfriedlander78/fido.git $GIT_REPO"
    exit 1
fi

cd "$GIT_REPO"

# Make sure we're on dev/wip
CURRENT_BRANCH=$(git branch --show-current)
if [ "$CURRENT_BRANCH" != "$BRANCH" ]; then
    echo "Switching to $BRANCH..."
    git checkout "$BRANCH" || git checkout -b "$BRANCH"
fi

# --- Sync files (rsync mirrors the Windows folder into the git repo) ---
echo ""
echo "Syncing files from Windows project folder..."

rsync -av --delete \
    --exclude='.git/' \
    --exclude='__pycache__/' \
    --exclude='*.pyc' \
    --exclude='venv/' \
    --exclude='.venv/' \
    --exclude='dogbot/' \
    --exclude='.DS_Store' \
    --exclude='Thumbs.db' \
    --exclude='~$*' \
    "$WIN_PROJECT/" "$GIT_REPO/"

info "Files synced"

# --- Show what changed ---
echo ""
echo "--- Changes to commit ---"
git status --short
echo ""

# --- Confirm before committing ---
read -p "Commit these changes to $BRANCH? (y/n) " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    git add -A
    git commit -m "Home companion PWA: full family control app + backend wiring

- PWA with family profiles (Greg, Kelly, Hannah, Ari, Guest)
- 32 tricks organized by category, virtual dual joysticks
- Shows tab: YMCA, Yakko's World, Hamilton choreography
- Settings: volume, LED color, obstacle avoidance, modes
- Kids' personalized tabs (geography quiz, art prompts)
- Backend wired to Go2 WebRTC SDK (simulation fallback)
- Deploy script updated for home-companion
- Media files organized in media/ directory
- Assessment doc updated with purchase status"

    info "Committed to $BRANCH"

    read -p "Push to GitHub? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        git push origin "$BRANCH"
        info "Pushed to origin/$BRANCH"
    else
        warn "Not pushed. Run 'git push origin $BRANCH' when ready."
    fi
else
    warn "Not committed. Review changes and commit manually."
fi

echo ""
echo "Done."
