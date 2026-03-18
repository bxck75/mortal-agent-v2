#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - Installation Script
# ═══════════════════════════════════════════════════════════════════════════════
# 
# This script installs Mortal Agent on a dedicated Ubuntu system.
# 
# Prerequisites:
#   - Ubuntu Desktop (default installation)
#   - Pavilion G6 laptop with 8GB RAM (or similar)
#   - No other programs running (agent owns the system)
#   - Sudo access
#   - Internet connection for package installation
#
# Usage:
#   chmod +x install.sh
#   sudo ./install.sh
#
# ═══════════════════════════════════════════════════════════════════════════════

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
NC='\033[0m' # No Color

# Configuration
INSTALL_DIR="/opt/mortal_agent"
USER_NAME="${SUDO_USER:-$USER}"
CONFIG_FILE="$INSTALL_DIR/config/config.yaml"

echo -e "${PURPLE}"
echo "╔══════════════════════════════════════════════════════════════════════════════╗"
echo "║                     MORTAL AGENT - Installation                              ║"
echo "║                                                                              ║"
echo "║              \"The Body dies, but the Brain lives on.\"                       ║"
echo "╚══════════════════════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}Please run as root: sudo ./install.sh${NC}"
    exit 1
fi

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 1: Install System Dependencies
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[1/8] Installing system dependencies...${NC}"
apt update
apt install -y \
    python3 \
    python3-pip \
    python3-venv \
    git \
    curl \
    ripgrep \
    htop \
    tmux \
    jq \
    openssh-server

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 2: Create Directory Structure
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[2/8] Creating directory structure...${NC}"
mkdir -p "$INSTALL_DIR"
mkdir -p "$INSTALL_DIR/tools"
mkdir -p "$INSTALL_DIR/memory"
mkdir -p "$INSTALL_DIR/inbox/archive"
mkdir -p "$INSTALL_DIR/logs"
mkdir -p "$INSTALL_DIR/scripts"
mkdir -p "$INSTALL_DIR/config"
mkdir -p "$INSTALL_DIR/schedule"
mkdir -p "$INSTALL_DIR/models"
mkdir -p "$INSTALL_DIR/projects"

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 3: Create Python Virtual Environment
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[3/8] Creating Python virtual environment...${NC}"
python3 -m venv "$INSTALL_DIR/venv"
source "$INSTALL_DIR/venv/bin/activate"

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 4: Install Python Dependencies
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[4/8] Installing Python dependencies...${NC}"
pip install --upgrade pip

# Core dependencies
pip install \
    llama-cpp-python \
    llama-cpp-agent \
    pyyaml \
    psutil \
    requests \
    python-telegram-bot

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 5: Copy Agent Files
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[5/8] Copying agent files...${NC}"

# Copy main agent files
[ -f "agent.py" ] && cp agent.py "$INSTALL_DIR/"
[ -f "chat.py" ] && cp chat.py "$INSTALL_DIR/"
[ -f "notification.py" ] && cp notification.py "$INSTALL_DIR/"
[ -f "telegram_bot.py" ] && cp telegram_bot.py "$INSTALL_DIR/"
[ -f "requirements.txt" ] && cp requirements.txt "$INSTALL_DIR/"
[ -f "README.md" ] && cp README.md "$INSTALL_DIR/"
[ -f "SETUP_GUIDE.md" ] && cp SETUP_GUIDE.md "$INSTALL_DIR/"

# Copy scripts
[ -f "scripts/llama_server.py" ] && cp scripts/llama_server.py "$INSTALL_DIR/scripts/"
[ -f "scripts/heartbeat.sh" ] && cp scripts/heartbeat.sh "$INSTALL_DIR/scripts/"
[ -f "scripts/brain.service" ] && cp scripts/brain.service "$INSTALL_DIR/scripts/"
[ -f "scripts/mortal-heartbeat.service" ] && cp scripts/mortal-heartbeat.service "$INSTALL_DIR/scripts/"
[ -f "scripts/mortal-heartbeat.timer" ] && cp scripts/mortal-heartbeat.timer "$INSTALL_DIR/scripts/"
[ -f "scripts/telegram-bot.service" ] && cp scripts/telegram-bot.service "$INSTALL_DIR/scripts/"

# Copy config
[ -f "config/config.yaml" ] && cp config/config.yaml "$INSTALL_DIR/config/"

# Copy tools
[ -f "tools/__init__.py" ] && cp tools/__init__.py "$INSTALL_DIR/tools/"
[ -f "tools/project_manager.py" ] && cp tools/project_manager.py "$INSTALL_DIR/tools/"

# Make scripts executable
chmod +x "$INSTALL_DIR/agent.py" 2>/dev/null || true
chmod +x "$INSTALL_DIR/chat.py" 2>/dev/null || true
chmod +x "$INSTALL_DIR/telegram_bot.py" 2>/dev/null || true
chmod +x "$INSTALL_DIR/scripts/llama_server.py" 2>/dev/null || true
chmod +x "$INSTALL_DIR/scripts/heartbeat.sh" 2>/dev/null || true

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 6: Configure Model Path
# ═══════════════════════════════════════════════════════════════════════════════

echo -e "${YELLOW}[6/8] Configuring model path...${NC}"
echo ""
echo -e "${BLUE}Please provide the path to your GGUF model file.${NC}"
echo -e "${BLUE}Example: /home/$USER_NAME/.mortal_agent/models/DarkIdol-Llama-3.1-8B-Instruct-1.2-Uncensored-IQ3_XS.gguf${NC}"
echo ""
read -p "Model path: " MODEL_PATH

# Validate model path
if [ ! -f "$MODEL_PATH" ]; then
    echo -e "${RED}Model file not found: $MODEL_PATH${NC}"
    echo -e "${YELLOW}You can update the path later in $CONFIG_FILE${NC}"
else
    # Update config with model path
    sed -i "s|model_path:.*|model_path: \"$MODEL_PATH\"|" "$CONFIG_FILE" 2>/dev/null || true
fi

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 7: Telegram Bot Configuration (Optional)
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${YELLOW}[7/8] Telegram Bot Configuration (optional)...${NC}"
echo ""
echo -e "${BLUE}Would you like to set up the Telegram bot for remote control?${NC}"
echo -e "${BLUE}This allows you to chat with the agent from your phone/desktop.${NC}"
echo ""
read -p "Set up Telegram bot? (y/n): " SETUP_TELEGRAM

if [ "$SETUP_TELEGRAM" = "y" ] || [ "$SETUP_TELEGRAM" = "Y" ]; then
    echo ""
    echo -e "${PURPLE}To get your bot token:${NC}"
    echo "1. Open Telegram and search for @BotFather"
    echo "2. Send /newbot and follow the prompts"
    echo "3. Copy the API token you receive"
    echo ""
    read -p "Enter your bot token: " BOT_TOKEN
    
    echo ""
    echo -e "${PURPLE}To get your chat ID:${NC}"
    echo "1. Search for @userinfobot on Telegram"
    echo "2. It will show your chat ID"
    echo ""
    read -p "Enter your chat ID: " CHAT_ID
    
    # Update config
    sed -i "s/bot_token: .*/bot_token: \"$BOT_TOKEN\"/" "$CONFIG_FILE"
    sed -i "s/notification_chat_id: .*/notification_chat_id: \"$CHAT_ID\"/" "$CONFIG_FILE"
    sed -i "s/authorized_users: \[\]/authorized_users: [$CHAT_ID]/" "$CONFIG_FILE"
    
    echo -e "${GREEN}Telegram bot configured!${NC}"
    SETUP_TELEGRAM_FLAG=true
else
    echo -e "${YELLOW}Skipping Telegram setup. You can configure it later in $CONFIG_FILE${NC}"
    SETUP_TELEGRAM_FLAG=false
fi

# ═══════════════════════════════════════════════════════════════════════════════
# STEP 8: Install Systemd Services
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${YELLOW}[8/8] Installing systemd services...${NC}"

# Update user in service files
sed -i "s/User=codemonkeyxl/User=$USER_NAME/g" "$INSTALL_DIR/scripts/brain.service" 2>/dev/null || true
sed -i "s/User=codemonkeyxl/User=$USER_NAME/g" "$INSTALL_DIR/scripts/mortal-heartbeat.service" 2>/dev/null || true
sed -i "s/User=codemonkeyxl/User=$USER_NAME/g" "$INSTALL_DIR/scripts/telegram-bot.service" 2>/dev/null || true

# Copy service files
cp "$INSTALL_DIR/scripts/brain.service" /etc/systemd/system/mortal-agent-brain.service
cp "$INSTALL_DIR/scripts/mortal-heartbeat.service" /etc/systemd/system/
cp "$INSTALL_DIR/scripts/mortal-heartbeat.timer" /etc/systemd/system/
cp "$INSTALL_DIR/scripts/telegram-bot.service" /etc/systemd/system/mortal-agent-telegram.service

# Reload systemd
systemctl daemon-reload

# Enable The Brain to start on boot
systemctl enable mortal-agent-brain.service

# Enable the heartbeat timer
systemctl enable mortal-heartbeat.timer

# Enable Telegram bot if configured
if [ "$SETUP_TELEGRAM_FLAG" = true ]; then
    systemctl enable mortal-agent-telegram.service
fi

# ═══════════════════════════════════════════════════════════════════════════════
# Set Permissions
# ═══════════════════════════════════════════════════════════════════════════════

chown -R "$USER_NAME:$USER_NAME" "$INSTALL_DIR"

# ═══════════════════════════════════════════════════════════════════════════════
# Enable SSH (for remote access)
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${YELLOW}Enabling SSH for remote access...${NC}"
systemctl enable ssh
systemctl start ssh

# Get IP address
IP_ADDR=$(hostname -I | awk '{print $1}')

# ═══════════════════════════════════════════════════════════════════════════════
# DONE!
# ═══════════════════════════════════════════════════════════════════════════════

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}                    MORTAL AGENT INSTALLED!                                   ${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${PURPLE}                    QUICK START                                               ${NC}"
echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${YELLOW}1. Start The Brain (loads model into RAM - takes 30-50 seconds):${NC}"
echo -e "   sudo systemctl start mortal-agent-brain.service"
echo ""
echo -e "${YELLOW}2. Check if The Brain is ready:${NC}"
echo -e "   sudo systemctl status mortal-agent-brain.service"
echo ""
echo -e "${YELLOW}3. Start the heartbeat timer:${NC}"
echo -e "   sudo systemctl start mortal-heartbeat.timer"
echo ""

if [ "$SETUP_TELEGRAM_FLAG" = true ]; then
    echo -e "${YELLOW}4. Start the Telegram bot:${NC}"
    echo -e "   sudo systemctl start mortal-agent-telegram.service"
    echo ""
    echo -e "${BLUE}   Then open Telegram and message your bot!${NC}"
    echo ""
fi

echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${PURPLE}                    REMOTE ACCESS                                             ${NC}"
echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "${BLUE}SSH Access:${NC}"
echo -e "   ssh $USER_NAME@$IP_ADDR"
echo ""
echo -e "${BLUE}Telegram Bot:${NC}"
if [ "$SETUP_TELEGRAM_FLAG" = true ]; then
    echo -e "   Message your bot on Telegram"
else
    echo -e "   Not configured. Run setup again or edit $CONFIG_FILE"
fi
echo ""

echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo -e "${PURPLE}                    USEFUL COMMANDS                                           ${NC}"
echo -e "${PURPLE}═══════════════════════════════════════════════════════════════════════════════${NC}"
echo ""
echo -e "   ${BLUE}Manual heartbeat:${NC}"
echo -e "   python3 $INSTALL_DIR/agent.py --heartbeat"
echo ""
echo -e "   ${BLUE}Chat with agent:${NC}"
echo -e "   python3 $INSTALL_DIR/agent.py --chat \"Hello!\""
echo ""
echo -e "   ${BLUE}View logs:${NC}"
echo -e "   journalctl -u mortal-agent-brain -f"
echo -e "   journalctl -u mortal-agent-body -f"
echo ""
echo -e "   ${BLUE}Configuration:${NC}"
echo -e "   nano $CONFIG_FILE"
echo ""
echo -e "${GREEN}The Body dies, but the Brain lives on.${NC}"
echo ""
