#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - Heartbeat Script
# ═══════════════════════════════════════════════════════════════════════════════
# 
# This script is called by cron or systemd timer to wake the mortal agent.
# The agent connects to The Brain (llama.cpp server), thinks, acts, and dies.
#
# Usage:
#   ./heartbeat.sh               # Regular heartbeat
#   ./heartbeat.sh --task "..."  # Specific task
#   ./heartbeat.sh --chat        # Check for chat messages
#   ./heartbeat.sh --status      # Provide status update
#
# ═══════════════════════════════════════════════════════════════════════════════

# Configuration
INSTALL_DIR="/opt/mortal_agent"
VENV_DIR="$INSTALL_DIR/venv"
AGENT_SCRIPT="$INSTALL_DIR/agent.py"
LOG_DIR="$INSTALL_DIR/logs"
LOG_FILE="$LOG_DIR/heartbeat_$(date +%Y%m%d).log"

# Ensure log directory exists
mkdir -p "$LOG_DIR"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Check if The Brain is running
check_brain() {
    if ! pgrep -f "llama_server.py" > /dev/null; then
        log "WARNING: The Brain (llama.cpp server) is not running!"
        log "Attempting to start The Brain..."
        systemctl start mortal-agent-brain.service
        sleep 30  # Wait for model to load
    fi
}

# Activate virtual environment
activate_venv() {
    source "$VENV_DIR/bin/activate"
}

# Main
log "═══════════════════════════════════════════════════════════════"
log "MORTAL AGENT - Heartbeat Started"
log "═══════════════════════════════════════════════════════════════"

# Check The Brain
check_brain

# Activate venv
activate_venv

# Run the agent
log "Waking up The Body..."
python3 "$AGENT_SCRIPT" "$@" 2>&1 | tee -a "$LOG_FILE"

EXIT_CODE=$?

log "═══════════════════════════════════════════════════════════════"
log "MORTAL AGENT - Heartbeat Complete (exit code: $EXIT_CODE)"
log "The Body has died. The Brain lives on."
log "═══════════════════════════════════════════════════════════════"

exit $EXIT_CODE
