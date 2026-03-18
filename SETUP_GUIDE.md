# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - Quick Setup Guide
# ═══════════════════════════════════════════════════════════════════════════════

This guide covers setting up remote access to your Mortal Agent system
via SSH and Telegram bot.

## Part 1: SSH Setup (Desktop → Laptop)

### On the Pavilion G6 Laptop (Agent's Home)

```bash
# 1. Ensure SSH server is installed
sudo apt install openssh-server

# 2. Enable and start SSH
sudo systemctl enable ssh
sudo systemctl start ssh

# 3. Check SSH status
sudo systemctl status ssh

# 4. Find your laptop's IP address
ip addr show | grep inet
# Note the IP (e.g., 192.168.1.100)

# 5. (Optional) Set up SSH key authentication for security
# Generate key on your DESKTOP, then copy to laptop:
# On desktop: ssh-keygen -t ed25519 -C "desktop@mortal"
# On desktop: ssh-copy-id user@192.168.1.100
```

### On Your Desktop

```bash
# Connect to the laptop
ssh user@192.168.1.100

# Or with key:
ssh -i ~/.ssh/mortal_agent user@192.168.1.100

# Quick alias - add to ~/.bashrc or ~/.zshrc:
alias mortal="ssh user@192.168.1.100"
```

### SSH Tips

```bash
# Keep connection alive (add to ~/.ssh/config on desktop):
Host mortal
    HostName 192.168.1.100
    User your_username
    ServerAliveInterval 60
    ServerAliveCountMax 3

# Then just: ssh mortal
```

---

## Part 2: Telegram Bot Setup

### Step 1: Create Your Bot

1. Open Telegram and search for **@BotFather**
2. Start a chat with BotFather
3. Send: `/newbot`
4. Follow the prompts:
   - Name your bot (e.g., "Mortal Agent Control")
   - Give it a username (e.g., "mortal_agent_bot")
5. **Save the API token** - it looks like: `1234567890:ABCdefGHIjklMNOpqrsTUVwxyz`

### Step 2: Get Your Chat ID

1. Search for **@userinfobot** on Telegram
2. Start a chat with it
3. It will reply with your chat ID (e.g., `123456789`)
4. **Save this number** - you'll need it for notifications

### Step 3: Configure Mortal Agent

```bash
# Edit the config file
nano /opt/mortal_agent/config/config.yaml

# Find the telegram section and update:
telegram:
  bot_token: "1234567890:ABCdefGHIjklMNOpqrsTUVwxyz"  # Your token
  notification_chat_id: "123456789"                    # Your chat ID
  authorized_users: [123456789]                        # Your user ID
  enabled: true
```

### Step 4: Start the Telegram Bot

```bash
# Start the bot service
sudo systemctl start mortal-agent-telegram.service

# Enable it to start on boot
sudo systemctl enable mortal-agent-telegram.service

# Check status
sudo systemctl status mortal-agent-telegram.service

# View logs
journalctl -u mortal-agent-telegram -f
```

### Step 5: Test Your Bot

1. Open Telegram and find your bot
2. Send `/start`
3. You should see the welcome message!

---

## Telegram Bot Commands

| Command | Description |
|---------|-------------|
| `/start` | Show welcome message |
| `/status` | Get system status |
| `/chat <message>` | Send message to agent |
| `/run <command>` | Execute direct command |
| `/tasks` | List pending tasks |
| `/logs [n]` | View last n log lines |
| `/memory` | View recent memories |
| `/restart` | Restart the brain |
| `/stop` | Stop heartbeat timer |
| `/start_timer` | Start heartbeat timer |
| `/help` | Show command reference |

### Example Usage

```
You: /chat What are you working on?
Bot: ✅ Message sent to agent. Will be processed on next heartbeat.

... (wait for heartbeat) ...

Bot: 💬 Response
     You: What are you working on?
     Agent: I'm currently organizing my memory logs and have scheduled 
     a disk cleanup task for tomorrow morning...
```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                    YOUR DESKTOP                                     │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   Terminal ─────SSH────► Pavilion G6 Laptop                        │
│                                                                     │
│   Telegram ─────────────► @mortal_agent_bot                        │
│         ▲                          │                                │
│         │                          ▼                                │
│         └──────────── Notifications from Agent                     │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────┐
│                    PAVILION G6 LAPTOP                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│   ┌─────────────────┐     ┌─────────────────────────────────┐      │
│   │   THE BRAIN     │     │        THE BODY                 │      │
│   │  (Immortal)     │     │       (Mortal)                  │      │
│   │                 │     │                                 │      │
│   │ llama.cpp       │◄────│ agent.py wakes up              │      │
│   │ server          │     │   ↓                             │      │
│   │ (Port: 8080)    │────►│ thinks, acts, dies             │      │
│   │                 │     │                                 │      │
│   └─────────────────┘     └─────────────────────────────────┘      │
│                                                                     │
│   ┌─────────────────────────────────────────────────────────┐      │
│   │              TELEGRAM BOT SERVICE                       │      │
│   │                                                          │      │
│   │  - Receives commands from your Telegram                 │      │
│   │  - Injects messages to agent inbox                      │      │
│   │  - Sends notifications back to you                      │      │
│   └─────────────────────────────────────────────────────────┘      │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Troubleshooting

### SSH Issues

```bash
# Check if SSH is running
sudo systemctl status ssh

# Check firewall
sudo ufw status
sudo ufw allow ssh

# Check if port 22 is open
sudo netstat -tlnp | grep 22
```

### Telegram Bot Issues

```bash
# Check if bot is running
sudo systemctl status mortal-agent-telegram

# View bot logs
journalctl -u mortal-agent-telegram -n 50

# Test bot token
curl "https://api.telegram.org/bot<YOUR_TOKEN>/getMe"

# Check for errors
python3 /opt/mortal_agent/telegram_bot.py --config /opt/mortal_agent/config/config.yaml
```

### Agent Not Responding to Telegram Messages

1. Check if heartbeat timer is active: `/status`
2. Trigger manual heartbeat: `sudo systemctl start mortal-heartbeat.service`
3. Check agent logs: `journalctl -u mortal-agent-body -n 20`

---

## Security Recommendations

1. **SSH:**
   - Use SSH keys instead of passwords
   - Change default SSH port (optional)
   - Disable root login: `sudo nano /etc/ssh/sshd_config`

2. **Telegram:**
   - Add your user ID to `authorized_users` in config
   - Keep bot token secret
   - Don't share your bot publicly

3. **Agent:**
   - Review scheduled tasks regularly
   - Monitor logs for unusual activity
   - The agent has sudo access - be mindful

---

## Quick Reference

```bash
# Services
sudo systemctl start mortal-agent-brain.service     # Start the brain
sudo systemctl start mortal-heartbeat.timer         # Start heartbeats
sudo systemctl start mortal-agent-telegram.service  # Start Telegram bot

# Status
sudo systemctl status mortal-agent-brain            # Brain status
sudo systemctl status mortal-heartbeat.timer        # Timer status
sudo systemctl status mortal-agent-telegram         # Bot status

# Logs
journalctl -u mortal-agent-brain -f                 # Brain logs
journalctl -u mortal-agent-body -f                  # Body logs
journalctl -u mortal-agent-telegram -f              # Bot logs

# Manual control
python3 /opt/mortal_agent/agent.py --heartbeat      # Trigger heartbeat
python3 /opt/mortal_agent/agent.py --chat "Hello"   # Chat with agent
python3 /opt/mortal_agent/agent.py --status         # Get status
```
