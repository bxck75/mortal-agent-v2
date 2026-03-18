"""
═══════════════════════════════════════════════════════════════════════════════
MORTAL AGENT - Notification System
═══════════════════════════════════════════════════════════════════════════════

Simple notification system for the mortal agent to send messages back.

The agent can queue notifications during its heartbeat, and the Telegram bot
will pick them up and send them to the configured chat.

Usage in agent tools:
    from notification import notify

    notify("Task completed successfully!")
    notify("Error occurred", level="error")
    notify("Project X moved to testing", level="info", project="project_x")
═══════════════════════════════════════════════════════════════════════════════
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional
import threading
import fcntl


DEFAULT_NOTIFICATIONS_FILE = "/opt/mortal_agent/notifications.json"


def notify(
    message: str,
    level: str = "info",
    category: Optional[str] = None,
    metadata: Optional[dict] = None,
    notifications_file: str = DEFAULT_NOTIFICATIONS_FILE
) -> bool:
    """
    Queue a notification to be sent via Telegram.
    
    Args:
        message: The notification message
        level: Notification level (info, success, warning, error)
        category: Optional category (task, project, system, error)
        metadata: Optional additional metadata
        notifications_file: Path to notifications file
        
    Returns:
        True if notification was queued successfully
    """
    try:
        file_path = Path(notifications_file)
        file_path.parent.mkdir(parents=True, exist_ok=True)
        
        notification = {
            "message": message,
            "level": level,
            "category": category,
            "metadata": metadata or {},
            "timestamp": datetime.now().isoformat()
        }
        
        # Use file locking for thread safety
        with open(file_path, 'a+') as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            try:
                # Read existing data
                f.seek(0)
                try:
                    data = json.load(f)
                except:
                    data = {"notifications": []}
                
                # Add new notification
                data["notifications"].append(notification)
                
                # Write back
                f.seek(0)
                f.truncate()
                json.dump(data, f, indent=2)
            finally:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        
        return True
    
    except Exception as e:
        print(f"Error queuing notification: {e}")
        return False


def notify_task_completed(task: str, result: str = None):
    """Notify that a task was completed."""
    msg = f"✅ *Task Completed*\n\n{task[:200]}"
    if result:
        msg += f"\n\n_Result: {result[:200]}_"
    return notify(msg, level="success", category="task")


def notify_task_failed(task: str, error: str = None):
    """Notify that a task failed."""
    msg = f"❌ *Task Failed*\n\n{task[:200]}"
    if error:
        msg += f"\n\n_Error: {error[:200]}_"
    return notify(msg, level="error", category="task")


def notify_project_update(project: str, status: str, note: str = None):
    """Notify about a project status change."""
    msg = f"📋 *Project Update*\n\n*{project}*\nStatus: {status}"
    if note:
        msg += f"\n\n_{note[:200]}_"
    return notify(msg, level="info", category="project")


def notify_heartbeat_summary(actions: int, errors: int, tasks_completed: int):
    """Send a heartbeat summary notification."""
    if errors > 0:
        level = "warning"
        emoji = "⚠️"
    else:
        level = "info"
        emoji = "🟢"
    
    msg = f"{emoji} *Heartbeat Summary*\n\n"
    msg += f"Actions: {actions}\n"
    msg += f"Tasks Completed: {tasks_completed}\n"
    if errors > 0:
        msg += f"Errors: {errors}\n"
    
    return notify(msg, level=level, category="system")


def notify_error(context: str, error: str):
    """Notify about an error."""
    msg = f"🚨 *Error*\n\n*Context:* {context[:100]}\n*Error:* {error[:200]}"
    return notify(msg, level="error", category="error")


def notify_chat_response(original_message: str, response: str):
    """Notify with a chat response."""
    msg = f"💬 *Response*\n\n"
    msg += f"*You:* {original_message[:100]}...\n\n"
    msg += f"*Agent:* {response[:500]}"
    return notify(msg, level="info", category="chat")


# Create notification tools for the agent
def create_notification_tools() -> list:
    """Create notification tools for the agent."""
    from llama_cpp_agent import LlamaCppFunctionTool
    
    def send_notification(message: str, level: str = "info") -> str:
        """Send a notification to the user via Telegram.
        
        Args:
            message: The message to send
            level: Notification level (info, success, warning, error)
            
        Returns:
            Confirmation message
        """
        success = notify(message, level)
        if success:
            return f"Notification queued: {message[:50]}..."
        return "Failed to queue notification"
    
    def notify_task_status(task: str, completed: bool, result: str = None) -> str:
        """Notify about task completion or failure.
        
        Args:
            task: Task description
            completed: Whether task completed successfully
            result: Optional result or error message
            
        Returns:
            Confirmation message
        """
        if completed:
            notify_task_completed(task, result)
            return f"Task completion notification sent"
        else:
            notify_task_failed(task, result)
            return f"Task failure notification sent"
    
    return [
        LlamaCppFunctionTool(send_notification),
        LlamaCppFunctionTool(notify_task_status),
    ]
