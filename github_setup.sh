#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - GitHub Repository Setup Script
# ═══════════════════════════════════════════════════════════════════════════════
#
# This script:
#   1. Checks if GitHub repo "mortal-agent" exists
#   2. Creates it if it doesn't exist
#   3. Pushes the project to GitHub
#
# Prerequisites:
#   - GitHub CLI (gh) installed: https://cli.github.com/
#   - Authenticated with GitHub: gh auth login
#   - Git installed and configured
#
# Usage:
#   chmod +x github_setup.sh
#   ./github_setup.sh [REPO_NAME]
#
# ═══════════════════════════════════════════════════════════════════════════════

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
REPO_NAME="${1:-mortal-agent}"
DESCRIPTION="Self-evolving AI agent with ephemeral execution - designed for minimal hardware"

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║              MORTAL AGENT - GitHub Repository Setup                          ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# ═══════════════════════════════════════════════════════════════════════════════
# Check Prerequisites
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}Checking prerequisites...${NC}"

# Check if gh is installed
if ! command -v gh &> /dev/null; then
    echo -e "${RED}GitHub CLI (gh) is not installed!${NC}"
    echo ""
    echo "Install it with:"
    echo "  macOS:   brew install gh"
    echo "  Linux:   sudo apt install gh  OR  sudo dnf install gh"
    echo "  Windows: winget install GitHub.cli"
    echo ""
    echo "Then authenticate: gh auth login"
    exit 1
fi

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo -e "${RED}Git is not installed!${NC}"
    exit 1
fi

# Check if authenticated with GitHub
if ! gh auth status &> /dev/null; then
    echo -e "${RED}Not authenticated with GitHub!${NC}"
    echo "Run: gh auth login"
    exit 1
fi

# Get GitHub username
GH_USER=$(gh api user --jq '.login')
echo -e "${GREEN}✓ Authenticated as: $GH_USER${NC}"

# ═══════════════════════════════════════════════════════════════════════════════
# Check if Repository Exists
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${YELLOW}Checking if repository '$REPO_NAME' exists...${NC}"

REPO_EXISTS=$(gh repo list "$GH_USER" --json name --jq ".[] | select(.name == \"$REPO_NAME\") | .name")

if [ "$REPO_EXISTS" = "$REPO_NAME" ]; then
    echo -e "${YELLOW}Repository '$REPO_NAME' already exists.${NC}"
    read -p "Do you want to push to the existing repo? (y/n): " PUSH_EXISTING
    
    if [ "$PUSH_EXISTING" != "y" ] && [ "$PUSH_EXISTING" != "Y" ]; then
        echo "Aborted."
        exit 0
    fi
    
    REPO_URL="git@github.com:$GH_USER/$REPO_NAME.git"
else
    echo -e "${YELLOW}Repository doesn't exist. Creating...${NC}"
    
    # Create the repository
    gh repo create "$REPO_NAME" \
        --public \
        --description "$DESCRIPTION" \
        --source=. \
        --remote=origin
    
    REPO_URL="git@github.com:$GH_USER/$REPO_NAME.git"
    echo -e "${GREEN}✓ Repository created: https://github.com/$GH_USER/$REPO_NAME${NC}"
fi

# ═══════════════════════════════════════════════════════════════════════════════
# Prepare for Commit
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${YELLOW}Preparing files for commit...${NC}"

# Check if we're in a git repo
if [ ! -d ".git" ]; then
    echo -e "${YELLOW}Initializing git repository...${NC}"
    git init
fi

# Create config example if config exists
if [ -f "config/config.yaml" ]; then
    echo -e "${YELLOW}Creating config example file...${NC}"
    cp config/config.yaml config/config.yaml.example
    # Remove sensitive data from example
    sed -i 's/bot_token: ".*"/bot_token: "YOUR_BOT_TOKEN_HERE"/' config/config.yaml.example
    sed -i 's/notification_chat_id: ".*"/notification_chat_id: "YOUR_CHAT_ID_HERE"/' config/config.yaml.example
    sed -i 's/authorized_users: \[.*\]/authorized_users: []/' config/config.yaml.example
fi

# Update setup.py with correct URL
sed -i "s|url=\"https://github.com/YOUR_USERNAME/mortal-agent\"|url=\"https://github.com/$GH_USER/$REPO_NAME\"|" setup.py 2>/dev/null || true

# Add all files
echo -e "${YELLOW}Staging files...${NC}"
git add -A

# Show status
echo ""
echo -e "${BLUE}Files to be committed:${NC}"
git status --short
echo ""

# ═══════════════════════════════════════════════════════════════════════════════
# Commit and Push
# ═══════════════════════════════════════════════════════════════════════════════

read -p "Commit and push? (y/n): " CONFIRM

if [ "$CONFIRM" != "y" ] && [ "$CONFIRM" != "Y" ]; then
    echo "Aborted. Files are staged but not committed."
    exit 0
fi

# Commit
echo -e "${YELLOW}Committing...${NC}"
git commit -m "Initial commit: Mortal Agent - self-evolving AI agent

Features:
- Mortal architecture (ephemeral execution)
- Immortal Brain (llama.cpp server keeps model in RAM)
- JSONL log-structured memory
- ToolSmith (create new tools dynamically)
- Project management state machine
- Telegram bot for remote control
- SSH remote access support
- Heartbeat scheduling with cron/systemd"

# Set remote if not set
if ! git remote | grep -q "origin"; then
    git remote add origin "$REPO_URL"
fi

# Push
echo -e "${YELLOW}Pushing to GitHub...${NC}"
git branch -M main
git push -u origin main

# ═══════════════════════════════════════════════════════════════════════════════
# Done!
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}                    SUCCESS!                                                  ${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${BLUE}Repository URL:${NC}"
echo -e "  https://github.com/$GH_USER/$REPO_NAME"
echo ""
echo -e "${BLUE}Clone on your Pavilion G6 laptop:${NC}"
echo -e "  git clone https://github.com/$GH_USER/$REPO_NAME.git"
echo -e "  cd $REPO_NAME"
echo -e "  sudo ./install.sh"
echo ""
echo -e "${BLUE}Or install via pip:${NC}"
echo -e "  pip install git+https://github.com/$GH_USER/$REPO_NAME.git"
echo ""
echo -e "${GREEN}The Body dies, but the Brain lives on.${NC}"
echo ""
