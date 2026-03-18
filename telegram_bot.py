#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════════
MORTAL AGENT - Telegram Bot Interface
═══════════════════════════════════════════════════════════════════════════════

A Telegram bot that serves as the remote control interface for Mortal Agent.

Features:
- Start/stop the agent system
- Send chat messages to the agent
- Request status updates
- Run direct commands
- Receive task completion notifications
- Get heartbeat alerts

This bot runs persistently and communicates with the mortal agent through:
- The inbox system (chat.json, status.json, command.json)
- The notification queue (notifications.json)
- Systemd service control

Commands:
  /start    - Initialize and show welcome message
  /status   - Get current system status
  /chat     - Send a message to the agent
  /run      - Execute a direct command
  /tasks    - List pending tasks
  /logs     - Show recent logs
  /restart  - Restart the agent brain
  /help     - Show help message

Setup:
  1. Create bot with @BotFather on Telegram
  2. Get API token
  3. Add token to config.yaml
  4. Run this script or install as systemd service
═══════════════════════════════════════════════════════════════════════════════
"""

import asyncio
import json
import logging
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import yaml

# Telegram bot library
try:
    from telegram import Update, BotCommand
    from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
    TELEGRAM_AVAILABLE = True
except ImportError:
    TELEGRAM_AVAILABLE = False
    print("ERROR: python-telegram-bot not installed. Run: pip install python-telegram-bot")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [TELEGRAM] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


class MortalAgentTelegramBot:
    """
    Telegram bot interface for Mortal Agent.
    
    Runs persistently and provides remote control capabilities.
    """
    
    def __init__(self, config_path: str = "/opt/mortal_agent/config/config.yaml"):
        # Load config
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Paths
        self.home_dir = Path(self.config['body']['home'])
        self.inbox_dir = self.home_dir / "inbox"
        self.logs_dir = self.home_dir / "logs"
        self.memory_dir = self.home_dir / "memory"
        self.schedule_dir = self.home_dir / "schedule"
        self.notifications_file = self.home_dir / "notifications.json"
        
        # Ensure directories exist
        self.inbox_dir.mkdir(parents=True, exist_ok=True)
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        
        # Bot token from config
        self.token = self.config.get('telegram', {}).get('bot_token')
        if not self.token:
            raise ValueError("Telegram bot token not found in config. Add it under telegram.bot_token")
        
        # Authorized users (optional security)
        self.authorized_users = self.config.get('telegram', {}).get('authorized_users', [])
        
        # Notification tracking
        self.last_notification_check = datetime.now()
        
        # Application
        self.application = None
    
    def _check_auth(self, user_id: int) -> bool:
        """Check if user is authorized."""
        if not self.authorized_users:
            return True  # No auth required if not configured
        return user_id in self.authorized_users
    
    def _inject_to_inbox(self, filename: str, data: dict):
        """Inject a message into the agent's inbox."""
        file_path = self.inbox_dir / filename
        data['source'] = 'telegram'
        data['timestamp'] = datetime.now().isoformat()
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        logger.info(f"Injected {filename} to inbox")
    
    def _get_system_status(self) -> dict:
        """Get current system status."""
        status = {
            "timestamp": datetime.now().isoformat(),
            "brain_running": False,
            "heartbeat_active": False,
            "pending_tasks": 0,
            "last_heartbeat": None,
            "memory_entries": 0,
            "system": {}
        }
        
        # Check if brain is running
        result = subprocess.run(
            ['systemctl', 'is-active', 'mortal-agent-brain.service'],
            capture_output=True, text=True
        )
        status["brain_running"] = result.stdout.strip() == "active"
        
        # Check heartbeat timer
        result = subprocess.run(
            ['systemctl', 'is-active', 'mortal-heartbeat.timer'],
            capture_output=True, text=True
        )
        status["heartbeat_active"] = result.stdout.strip() == "active"
        
        # Count pending tasks
        tasks_file = self.schedule_dir / "tasks.jsonl"
        if tasks_file.exists():
            with open(tasks_file, 'r') as f:
                for line in f:
                    if line.strip():
                        try:
                            task = json.loads(line)
                            if task.get('status') == 'pending':
                                status["pending_tasks"] += 1
                        except:
                            pass
        
        # Count memory entries
        memory_file = self.memory_dir / "memory.jsonl"
        if memory_file.exists():
            result = subprocess.run(['wc', '-l', str(memory_file)], capture_output=True, text=True)
            try:
                status["memory_entries"] = int(result.stdout.split()[0])
            except:
                pass
        
        # Get last heartbeat time from logs
        log_files = sorted(self.logs_dir.glob("heartbeat_*.log"), reverse=True)
        if log_files:
            try:
                result = subprocess.run(
                    ['tail', '-1', str(log_files[0])],
                    capture_output=True, text=True
                )
                if result.stdout:
                    status["last_heartbeat"] = result.stdout.strip()[:19]
            except:
                pass
        
        # System info
        try:
            import psutil
            status["system"] = {
                "cpu_percent": psutil.cpu_percent(interval=0.1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_percent": psutil.disk_usage('/').percent,
            }
        except:
            pass
        
        return status
    
    def _get_recent_logs(self, lines: int = 20) -> str:
        """Get recent log entries."""
        log_files = sorted(self.logs_dir.glob("heartbeat_*.log"), reverse=True)
        if not log_files:
            return "No logs found."
        
        result = subprocess.run(
            ['tail', '-n', str(lines), str(log_files[0])],
            capture_output=True, text=True
        )
        return result.stdout if result.stdout else "No recent logs."
    
    def _get_pending_tasks(self) -> list:
        """Get list of pending tasks."""
        tasks = []
        tasks_file = self.schedule_dir / "tasks.jsonl"
        
        if tasks_file.exists():
            with open(tasks_file, 'r') as f:
                for line in f:
                    if line.strip():
                        try:
                            task = json.loads(line)
                            if task.get('status') == 'pending':
                                tasks.append(task)
                        except:
                            pass
        
        return tasks
    
    def _trigger_heartbeat(self):
        """Trigger an immediate heartbeat."""
        subprocess.run(
            ['systemctl', 'start', 'mortal-heartbeat.service'],
            capture_output=True
        )
    
    def _get_notifications(self) -> list:
        """Get pending notifications to send."""
        if not self.notifications_file.exists():
            return []
        
        try:
            with open(self.notifications_file, 'r') as f:
                data = json.load(f)
            # Clear notifications after reading
            with open(self.notifications_file, 'w') as f:
                json.dump({"notifications": []}, f)
            return data.get("notifications", [])
        except:
            return []
    
    # === Command Handlers ===
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized. Your Telegram ID: {user_id}")
            return
        
        welcome = """
🪦🧠 *Mortal Agent Control Panel*

Welcome to the remote control interface for your Mortal Agent system.

*Quick Commands:*
/status - Get system status
/chat <message> - Send message to agent
/run <command> - Execute direct command
/tasks - List pending tasks
/logs - View recent logs
/restart - Restart the brain

*How it works:*
The agent wakes up on heartbeats, processes your messages, and dies.
Your messages will be handled on the next heartbeat cycle.

_Use /help for full command list._
"""
        await update.message.reply_text(welcome, parse_mode='Markdown')
    
    async def cmd_help(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /help command."""
        help_text = """
🪦 *Mortal Agent - Command Reference*

*System Control:*
/status - Get current system status
/restart - Restart the agent brain
/stop - Stop the heartbeat timer
/start_timer - Start the heartbeat timer

*Communication:*
/chat <message> - Send a chat message to the agent
/run <command> - Execute a direct command
/status_request - Request agent status report

*Information:*
/tasks - List pending scheduled tasks
/logs [n] - View last n log lines (default 20)
/memory - View recent memories

*Examples:*
`/chat What are you working on?`
`/run Check disk space and clean up if needed`
`/logs 50`

*Notifications:*
You'll receive notifications when:
- Tasks are completed
- Errors occur
- Important events happen
"""
        await update.message.reply_text(help_text, parse_mode='Markdown')
    
    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        status = self._get_system_status()
        
        brain_emoji = "🟢" if status["brain_running"] else "🔴"
        timer_emoji = "🟢" if status["heartbeat_active"] else "🔴"
        
        msg = f"""
🪦🧠 *Mortal Agent Status*

*Services:*
{brain_emoji} Brain (llama.cpp): {'Running' if status['brain_running'] else 'Stopped'}
{timer_emoji} Heartbeat Timer: {'Active' if status['heartbeat_active'] else 'Inactive'}

*Activity:*
📋 Pending Tasks: {status['pending_tasks']}
💾 Memory Entries: {status['memory_entries']}
⏰ Last Heartbeat: {status['last_heartbeat'] or 'Never'}

*System:*
"""
        
        if status["system"]:
            sys_info = status["system"]
            msg += f"""💻 CPU: {sys_info['cpu_percent']}%
🧠 RAM: {sys_info['memory_percent']}%
💾 Disk: {sys_info['disk_percent']}%"""
        
        await update.message.reply_text(msg, parse_mode='Markdown')
    
    async def cmd_chat(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /chat command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        if not context.args:
            await update.message.reply_text("Usage: /chat <your message>")
            return
        
        message = ' '.join(context.args)
        
        # Inject to inbox
        self._inject_to_inbox("chat.json", {
            "message": message,
            "from": update.effective_user.first_name,
            "telegram_id": user_id
        })
        
        await update.message.reply_text(
            f"✅ Message sent to agent:\n\n_{message}_\n\n"
            f"Will be processed on next heartbeat.",
            parse_mode='Markdown'
        )
        
        # Optionally trigger immediate heartbeat
        self._trigger_heartbeat()
    
    async def cmd_run(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /run command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        if not context.args:
            await update.message.reply_text("Usage: /run <command>")
            return
        
        command = ' '.join(context.args)
        
        # Inject to inbox
        self._inject_to_inbox("command.json", {
            "command": command,
            "from": update.effective_user.first_name,
            "telegram_id": user_id
        })
        
        await update.message.reply_text(
            f"⚡ Command queued:\n\n`{command}`\n\n"
            f"Will be executed on next heartbeat.",
            parse_mode='Markdown'
        )
        
        # Trigger heartbeat
        self._trigger_heartbeat()
    
    async def cmd_status_request(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /status_request command - request agent to report status."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        self._inject_to_inbox("status.json", {
            "type": "status_request",
            "telegram_id": user_id
        })
        
        await update.message.reply_text(
            "📊 Status request queued. Agent will report on next heartbeat."
        )
        
        self._trigger_heartbeat()
    
    async def cmd_tasks(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /tasks command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        tasks = self._get_pending_tasks()
        
        if not tasks:
            await update.message.reply_text("📋 No pending tasks.")
            return
        
        msg = "📋 *Pending Tasks:*\n\n"
        for i, task in enumerate(tasks[:10], 1):
            priority = task.get('priority', 'normal')
            desc = task.get('task', 'Unknown')[:50]
            scheduled = task.get('scheduled_for', 'unscheduled')[:19]
            priority_emoji = {"high": "🔴", "critical": "🚨", "normal": "🟢", "low": "⚪"}.get(priority, "🟢")
            msg += f"{i}. {priority_emoji} [{priority}] {desc}...\n   _{scheduled}_\n\n"
        
        if len(tasks) > 10:
            msg += f"_... and {len(tasks) - 10} more_"
        
        await update.message.reply_text(msg, parse_mode='Markdown')
    
    async def cmd_logs(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /logs command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        lines = 20
        if context.args and context.args[0].isdigit():
            lines = min(int(context.args[0]), 100)
        
        logs = self._get_recent_logs(lines)
        
        # Truncate if too long
        if len(logs) > 3000:
            logs = logs[-3000:] + "\n... (truncated)"
        
        await update.message.reply_text(f"📜 *Recent Logs:*\n\n```\n{logs}\n```", parse_mode='Markdown')
    
    async def cmd_memory(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /memory command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        memory_file = self.memory_dir / "memory.jsonl"
        if not memory_file.exists():
            await update.message.reply_text("💾 No memories yet.")
            return
        
        # Get last 10 entries
        result = subprocess.run(
            ['tail', '-n', '10', str(memory_file)],
            capture_output=True, text=True
        )
        
        if not result.stdout:
            await update.message.reply_text("💾 No memories yet.")
            return
        
        memories = []
        for line in result.stdout.strip().split('\n'):
            if line:
                try:
                    entry = json.loads(line)
                    ts = entry.get('timestamp', '')[:19]
                    typ = entry.get('type', 'unknown')
                    content = str(entry.get('content', {}))[:100]
                    memories.append(f"[{ts}] [{typ}] {content}")
                except:
                    pass
        
        msg = "💾 *Recent Memories:*\n\n" + "\n".join(memories[-10:])
        await update.message.reply_text(msg, parse_mode='Markdown')
    
    async def cmd_restart(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /restart command."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        await update.message.reply_text("🔄 Restarting the Brain (llama.cpp server)...")
        
        # Restart brain service
        subprocess.run(['systemctl', 'restart', 'mortal-agent-brain.service'], capture_output=True)
        
        await update.message.reply_text(
            "✅ Brain restart initiated.\n"
            "Model will reload (30-50 seconds).\n"
            "Use /status to check when it's ready."
        )
    
    async def cmd_stop_timer(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /stop command - stop heartbeat timer."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        subprocess.run(['systemctl', 'stop', 'mortal-heartbeat.timer'], capture_output=True)
        await update.message.reply_text("⏸️ Heartbeat timer stopped. Agent will not wake automatically.")
    
    async def cmd_start_timer(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle /start_timer command - start heartbeat timer."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            await update.message.reply_text("⛔ Unauthorized")
            return
        
        subprocess.run(['systemctl', 'start', 'mortal-heartbeat.timer'], capture_output=True)
        await update.message.reply_text("▶️ Heartbeat timer started. Agent will wake on schedule.")
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle non-command messages as chat."""
        user_id = update.effective_user.id
        if not self._check_auth(user_id):
            return
        
        message = update.message.text
        
        # Treat as chat message
        self._inject_to_inbox("chat.json", {
            "message": message,
            "from": update.effective_user.first_name,
            "telegram_id": user_id
        })
        
        await update.message.reply_text(
            "💬 Message queued for agent. Will be processed on next heartbeat."
        )
        
        self._trigger_heartbeat()
    
    async def check_notifications(self, context: ContextTypes.DEFAULT_TYPE):
        """Periodic check for notifications to send."""
        notifications = self._get_notifications()
        
        # Get chat ID from config
        chat_id = self.config.get('telegram', {}).get('notification_chat_id')
        
        if not chat_id:
            return
        
        for notification in notifications:
            try:
                await context.bot.send_message(
                    chat_id=chat_id,
                    text=f"🔔 *Notification*\n\n{notification}",
                    parse_mode='Markdown'
                )
            except Exception as e:
                logger.error(f"Failed to send notification: {e}")
    
    def run(self):
        """Start the bot."""
        if not TELEGRAM_AVAILABLE:
            logger.error("python-telegram-bot not installed")
            return
        
        logger.info("Starting Mortal Agent Telegram Bot...")
        
        # Create application
        self.application = Application.builder().token(self.token).build()
        
        # Register command handlers
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("help", self.cmd_help))
        self.application.add_handler(CommandHandler("status", self.cmd_status))
        self.application.add_handler(CommandHandler("chat", self.cmd_chat))
        self.application.add_handler(CommandHandler("run", self.cmd_run))
        self.application.add_handler(CommandHandler("status_request", self.cmd_status_request))
        self.application.add_handler(CommandHandler("tasks", self.cmd_tasks))
        self.application.add_handler(CommandHandler("logs", self.cmd_logs))
        self.application.add_handler(CommandHandler("memory", self.cmd_memory))
        self.application.add_handler(CommandHandler("restart", self.cmd_restart))
        self.application.add_handler(CommandHandler("stop", self.cmd_stop_timer))
        self.application.add_handler(CommandHandler("start_timer", self.cmd_start_timer))
        
        # Handle non-command messages as chat
        self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
        
        # Set up periodic notification check
        job_queue = self.application.job_queue
        job_queue.run_repeating(self.check_notifications, interval=30, first=10)
        
        # Set bot commands
        async def set_commands(app):
            commands = [
                BotCommand("start", "Show welcome message"),
                BotCommand("help", "Show command reference"),
                BotCommand("status", "Get system status"),
                BotCommand("chat", "Send message to agent"),
                BotCommand("run", "Execute direct command"),
                BotCommand("tasks", "List pending tasks"),
                BotCommand("logs", "View recent logs"),
                BotCommand("memory", "View recent memories"),
                BotCommand("restart", "Restart the brain"),
                BotCommand("stop", "Stop heartbeat timer"),
                BotCommand("start_timer", "Start heartbeat timer"),
            ]
            await app.bot.set_my_commands(commands)
        
        self.application.post_init = set_commands
        
        logger.info("Bot started. Press Ctrl+C to stop.")
        
        # Run the bot
        self.application.run_polling(allowed_updates=Update.ALL_TYPES)


def main():
    import argparse
    
    parser = argparse.ArgumentParser(description="Mortal Agent Telegram Bot")
    parser.add_argument(
        "--config", "-c",
        default="/opt/mortal_agent/config/config.yaml",
        help="Path to config file"
    )
    
    args = parser.parse_args()
    
    bot = MortalAgentTelegramBot(args.config)
    bot.run()


if __name__ == "__main__":
    main()
