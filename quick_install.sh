#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - Quick Install from GitHub
# ═══════════════════════════════════════════════════════════════════════════════
#
# Run this on your Pavilion G6 laptop to install Mortal Agent
#
# Usage:
#   curl -sSL https://raw.githubusercontent.com/YOUR_USERNAME/mortal-agent/main/quick_install.sh | bash
#
#   OR
#
#   git clone https://github.com/YOUR_USERNAME/mortal-agent.git
#   cd mortal-agent
#   sudo ./install.sh
#
# ═══════════════════════════════════════════════════════════════════════════════

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration - UPDATE THIS WITH YOUR GITHUB USERNAME
GITHUB_USER="bxck75"
REPO_NAME="mortal-agent"
INSTALL_DIR="/opt/mortal_agent"

echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║              MORTAL AGENT - Quick Install                                    ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Please run as root: sudo ./quick_install.sh${NC}"
    exit 1
fi

# Check for GitHub user
if [ "$GITHUB_USER" = "YOUR_USERNAME" ]; then
    echo -e "${YELLOW}Please edit this script and set your GITHUB_USER variable.${NC}"
    echo -e "${YELLOW}Or provide it as an argument:${NC}"
    echo -e "  sudo ./quick_install.sh your_username"
    
    if [ -n "$1" ]; then
        GITHUB_USER="$1"
        echo -e "${GREEN}Using GitHub user: $GITHUB_USER${NC}"
    else
        exit 1
    fi
fi

# ═══════════════════════════════════════════════════════════════════════════════
# Install Dependencies
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[1/4] Installing system dependencies...${NC}"
apt update
apt install -y python3 python3-pip python3-venv git curl ripgrep jq openssh-server

# ═══════════════════════════════════════════════════════════════════════════════
# Clone Repository
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[2/4] Cloning repository...${NC}"

REPO_URL="https://github.com/$GITHUB_USER/$REPO_NAME.git"
TEMP_DIR="/tmp/mortal-agent-install"

rm -rf "$TEMP_DIR"
git clone "$REPO_URL" "$TEMP_DIR"
cd "$TEMP_DIR"

# ═══════════════════════════════════════════════════════════════════════════════
# Create Directory Structure
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[3/4] Creating directory structure...${NC}"

mkdir -p "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR/tools"
mkdir -p "$INSTALL_DIR/memory"
mkdir -p "$INSTALL_DIR/inbox/archive"
mkdir -p "$INSTALL_DIR/logs"
mkdir -p "$INSTALL_DIR/scripts"
mkdir -p "$INSTALL_DIR/config"
mkdir -p "$INSTALL_DIR/schedule"
mkdir -p "$INSTALL_DIR/projects"

# Copy files
cp -r "$TEMP_DIR"/* "$INSTALL_DIR/"

# Create venv and install dependencies
python3 -m venv "$INSTALL_DIR/venv"
source "$INSTALL_DIR/venv/bin/activate"
pip install --upgrade pip
pip install -r "$INSTALL_DIR/requirements.txt"

# ═══════════════════════════════════════════════════════════════════════════════
# Run Main Installer
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[4/4] Running main installer...${NC}"

# Make install script executable
chmod +x "$INSTALL_DIR/install.sh"

# Run the main installer (it will handle the rest)
cd "$INSTALL_DIR"
exec ./install.sh
