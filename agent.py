#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════════
THE BODY - Mortal Agent
═══════════════════════════════════════════════════════════════════════════════

This is the MORTAL component of Mortal Agent.
- Wakes up on each heartbeat
- Connects to THE BRAIN (llama.cpp server with model already loaded)
- Instant connection - no model loading time!
- Thinks, plans, executes tools
- Logs to memory
- Schedules future tasks
- DIES (exits) within seconds
- Model stays in RAM (held by THE BRAIN)

The Body dies, but the Brain lives on.

Usage:
    python agent.py --heartbeat
    
    # Or with specific task
    python agent.py --task "Check on project X status"
    
    # Or interactive chat (still mortal - exits after response)
    python agent.py --chat "Hello, what are you working on?"
═══════════════════════════════════════════════════════════════════════════════
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Optional
import yaml

# llama-cpp-agent imports
from llama_cpp_agent import (
    LlamaCppFunctionTool,
    FunctionCallingAgent,
    MessagesFormatterType,
)
from llama_cpp_agent.providers import TGIServerProvider

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [BODY] %(levelname)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)


# ═══════════════════════════════════════════════════════════════════════════════
# MEMORY SYSTEM - JSONL Log-Structured Storage
# ═══════════════════════════════════════════════════════════════════════════════

class Memory:
    """
    JSONL-based memory system.
    
    Uses tail and grep for efficiency - only loads what's needed.
    The agent's persistent memory between mortal lives.
    """
    
    def __init__(self, log_file: str, context_window: int = 50):
        self.log_file = Path(log_file)
        self.context_window = context_window
        self._ensure_log_exists()
    
    def _ensure_log_exists(self):
        """Ensure memory log file exists."""
        self.log_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.log_file.exists():
            self.log_file.touch()
    
    def append(self, entry_type: str, content: dict, metadata: Optional[dict] = None):
        """
        Append a memory entry.
        
        Args:
            entry_type: Category (action, thought, observation, tool, error, chat, project, schedule)
            content: The main content of the memory
            metadata: Optional additional metadata
        """
        entry = {
            "timestamp": datetime.now().isoformat(),
            "type": entry_type,
            "content": content,
        }
        if metadata:
            entry["metadata"] = metadata
        
        with open(self.log_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
        
        logger.debug(f"Memory appended: [{entry_type}]")
    
    def get_recent(self, n: Optional[int] = None) -> list:
        """Get last N entries using tail (efficient)."""
        n = n or self.context_window
        
        # Use tail for efficiency - don't load entire file
        import subprocess
        try:
            result = subprocess.run(
                ['tail', '-n', str(n), str(self.log_file)],
                capture_output=True, text=True
            )
            lines = result.stdout.strip().split('\n') if result.stdout.strip() else []
            return [json.loads(line) for line in lines if line]
        except Exception as e:
            logger.error(f"Error reading memory: {e}")
            return []
    
    def grep(self, pattern: str, entry_type: Optional[str] = None) -> list:
        """
        Search memory using grep (efficient).
        
        Args:
            pattern: Search pattern
            entry_type: Filter by entry type (optional)
        """
        import subprocess
        try:
            # Use ripgrep or grep for efficiency
            cmd = ['rg', '-i', pattern, str(self.log_file)]
            result = subprocess.run(cmd, capture_output=True, text=True)
            
            if result.returncode != 0:
                return []
            
            entries = []
            for line in result.stdout.strip().split('\n'):
                if line:
                    try:
                        entry = json.loads(line.split(':', 1)[1].strip())
                        if entry_type is None or entry.get('type') == entry_type:
                            entries.append(entry)
                    except:
                        continue
            return entries
        except Exception as e:
            logger.error(f"Error searching memory: {e}")
            return []
    
    def get_context_for_agent(self) -> str:
        """Get formatted recent memory for agent context."""
        recent = self.get_recent(20)
        if not recent:
            return "No previous memories. This appears to be a fresh start."
        
        context_lines = []
        for entry in recent[-10:]:  # Last 10 entries
            ts = entry.get('timestamp', 'unknown')[:19]
            typ = entry.get('type', 'unknown')
            content = entry.get('content', {})
            context_lines.append(f"[{ts}] [{typ}] {content}")
        
        return "\n".join(context_lines)


# ═══════════════════════════════════════════════════════════════════════════════
# INBOX SYSTEM - Human Injection Points
# ═══════════════════════════════════════════════════════════════════════════════

class Inbox:
    """
    Inbox for human-to-agent communication.
    
    Human can drop files here for the agent to process on next heartbeat:
    - chat.json: Chat message
    - status.json: Status request
    - command.json: Direct command
    """
    
    def __init__(self, inbox_path: str, archive_processed: bool = True):
        self.inbox_path = Path(inbox_path)
        self.archive_processed = archive_processed
        self.archive_path = self.inbox_path / "archive"
        self.inbox_path.mkdir(parents=True, exist_ok=True)
        if archive_processed:
            self.archive_path.mkdir(exist_ok=True)
    
    def check_for_chat(self) -> Optional[dict]:
        """Check for chat message from human."""
        chat_file = self.inbox_path / "chat.json"
        if chat_file.exists():
            try:
                with open(chat_file, 'r') as f:
                    data = json.load(f)
                self._archive_file(chat_file)
                return data
            except Exception as e:
                logger.error(f"Error reading chat: {e}")
        return None
    
    def check_for_status_request(self) -> Optional[dict]:
        """Check for status request from human."""
        status_file = self.inbox_path / "status.json"
        if status_file.exists():
            try:
                with open(status_file, 'r') as f:
                    data = json.load(f)
                self._archive_file(status_file)
                return data
            except Exception as e:
                logger.error(f"Error reading status request: {e}")
        return None
    
    def check_for_command(self) -> Optional[dict]:
        """Check for direct command from human."""
        cmd_file = self.inbox_path / "command.json"
        if cmd_file.exists():
            try:
                with open(cmd_file, 'r') as f:
                    data = json.load(f)
                self._archive_file(cmd_file)
                return data
            except Exception as e:
                logger.error(f"Error reading command: {e}")
        return None
    
    def _archive_file(self, file_path: Path):
        """Archive a processed file."""
        if self.archive_processed:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            archive_name = f"{file_path.stem}_{timestamp}{file_path.suffix}"
            file_path.rename(self.archive_path / archive_name)
    
    def get_all_pending(self) -> dict:
        """Get all pending inbox items."""
        return {
            "chat": self.check_for_chat(),
            "status": self.check_for_status_request(),
            "command": self.check_for_command(),
        }


# ═══════════════════════════════════════════════════════════════════════════════
# SCHEDULER - Task Scheduling for Future Self
# ═══════════════════════════════════════════════════════════════════════════════

class Scheduler:
    """
    Schedule tasks for future heartbeats.
    
    Uses crontab and/or internal scheduling file.
    The agent can schedule tasks for itself to complete later.
    """
    
    def __init__(self, schedule_file: str):
        self.schedule_file = Path(schedule_file)
        self.schedule_file.parent.mkdir(parents=True, exist_ok=True)
    
    def get_pending_tasks(self) -> list:
        """Get tasks scheduled for now or earlier."""
        if not self.schedule_file.exists():
            return []
        
        now = datetime.now()
        pending = []
        
        try:
            with open(self.schedule_file, 'r') as f:
                for line in f:
                    if line.strip():
                        task = json.loads(line)
                        scheduled_time = datetime.fromisoformat(task.get('scheduled_for', '9999-12-31'))
                        if scheduled_time <= now:
                            pending.append(task)
        except Exception as e:
            logger.error(f"Error reading schedule: {e}")
        
        return pending
    
    def schedule_task(self, task: str, scheduled_for: str, priority: str = "normal", metadata: Optional[dict] = None):
        """
        Schedule a task for future execution.
        
        Args:
            task: Task description
            scheduled_for: ISO datetime string for when to execute
            priority: Priority level (low, normal, high, critical)
            metadata: Optional additional metadata
        """
        entry = {
            "id": f"task_{int(time.time() * 1000)}",
            "task": task,
            "scheduled_for": scheduled_for,
            "priority": priority,
            "created_at": datetime.now().isoformat(),
            "status": "pending"
        }
        if metadata:
            entry["metadata"] = metadata
        
        with open(self.schedule_file, 'a') as f:
            f.write(json.dumps(entry) + '\n')
        
        logger.info(f"Scheduled task: {task[:50]}... for {scheduled_for}")
        return entry["id"]
    
    def mark_completed(self, task_id: str):
        """Mark a task as completed."""
        if not self.schedule_file.exists():
            return
        
        lines = []
        with open(self.schedule_file, 'r') as f:
            for line in f:
                if line.strip():
                    task = json.loads(line)
                    if task.get('id') == task_id:
                        task['status'] = 'completed'
                        task['completed_at'] = datetime.now().isoformat()
                    lines.append(json.dumps(task) + '\n')
        
        with open(self.schedule_file, 'w') as f:
            f.writelines(lines)
    
    def setup_cron_heartbeat(self, interval_minutes: int = 5):
        """
        Setup cron job for heartbeat.
        
        This creates a crontab entry to run the agent at regular intervals.
        """
        import subprocess
        
        # Get current crontab
        result = subprocess.run(['crontab', '-l'], capture_output=True, text=True)
        current_cron = result.stdout if result.returncode == 0 else ""
        
        # Check if heartbeat already exists
        if "mortal_agent" in current_cron:
            logger.info("Heartbeat cron already exists")
            return
        
        # Add heartbeat cron
        cron_line = f"*/{interval_minutes} * * * * /usr/bin/python3 /opt/mortal_agent/agent.py --heartbeat >> /opt/mortal_agent/logs/heartbeat.log 2>&1\n"
        new_cron = current_cron + cron_line
        
        # Install new crontab
        process = subprocess.Popen(['crontab', '-'], stdin=subprocess.PIPE, text=True)
        process.communicate(input=new_cron)
        
        logger.info(f"Heartbeat cron installed: every {interval_minutes} minutes")


# ═══════════════════════════════════════════════════════════════════════════════
# TOOLS - Agent Capabilities
# ═══════════════════════════════════════════════════════════════════════════════

def create_filesystem_tools() -> list:
    """Create filesystem manipulation tools."""
    
    def read_file(path: str) -> str:
        """Read a file from the filesystem.
        
        Args:
            path: Absolute path to the file
            
        Returns:
            File contents as string
        """
        try:
            with open(path, 'r') as f:
                return f.read()
        except Exception as e:
            return f"Error reading file: {e}"
    
    def write_file(path: str, content: str) -> str:
        """Write content to a file.
        
        Args:
            path: Absolute path to the file
            content: Content to write
            
        Returns:
            Success or error message
        """
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w') as f:
                f.write(content)
            return f"Successfully wrote to {path}"
        except Exception as e:
            return f"Error writing file: {e}"
    
    def list_directory(path: str) -> str:
        """List contents of a directory.
        
        Args:
            path: Absolute path to the directory
            
        Returns:
            Directory listing as string
        """
        try:
            items = os.listdir(path)
            return "\n".join(items)
        except Exception as e:
            return f"Error listing directory: {e}"
    
    def delete_file(path: str) -> str:
        """Delete a file.
        
        Args:
            path: Absolute path to the file
            
        Returns:
            Success or error message
        """
        try:
            os.remove(path)
            return f"Successfully deleted {path}"
        except Exception as e:
            return f"Error deleting file: {e}"
    
    return [
        LlamaCppFunctionTool(read_file),
        LlamaCppFunctionTool(write_file),
        LlamaCppFunctionTool(list_directory),
        LlamaCppFunctionTool(delete_file),
    ]


def create_shell_tools() -> list:
    """Create shell execution tools."""
    
    import subprocess
    
    def execute_shell(command: str, timeout: int = 60) -> str:
        """Execute a shell command.
        
        Args:
            command: Shell command to execute
            timeout: Timeout in seconds (default 60)
            
        Returns:
            Command output or error message
        """
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            output = result.stdout
            if result.stderr:
                output += f"\nSTDERR: {result.stderr}"
            return output if output else "(no output)"
        except subprocess.TimeoutExpired:
            return f"Command timed out after {timeout} seconds"
        except Exception as e:
            return f"Error executing command: {e}"
    
    def execute_sudo(command: str, timeout: int = 60) -> str:
        """Execute a command with sudo privileges.
        
        Args:
            command: Shell command to execute with sudo
            timeout: Timeout in seconds (default 60)
            
        Returns:
            Command output or error message
        """
        # Note: This assumes passwordless sudo is configured
        # or the agent has sudo privileges
        sudo_command = f"sudo {command}"
        return execute_shell(sudo_command, timeout)
    
    return [
        LlamaCppFunctionTool(execute_shell),
        LlamaCppFunctionTool(execute_sudo),
    ]


def create_memory_tools(memory: Memory) -> list:
    """Create memory access tools."""
    
    def recall_recent(n: int = 10) -> str:
        """Recall recent memories.
        
        Args:
            n: Number of recent memories to recall (default 10)
            
        Returns:
            Formatted recent memories
        """
        entries = memory.get_recent(n)
        if not entries:
            return "No memories found."
        
        lines = []
        for entry in entries:
            ts = entry.get('timestamp', 'unknown')[:19]
            typ = entry.get('type', 'unknown')
            content = str(entry.get('content', {}))[:200]
            lines.append(f"[{ts}] [{typ}] {content}")
        
        return "\n".join(lines)
    
    def search_memory(query: str, entry_type: str = None) -> str:
        """Search through memories.
        
        Args:
            query: Search query
            entry_type: Filter by type (optional): action, thought, observation, tool, error, chat, project, schedule
            
        Returns:
            Matching memories
        """
        entries = memory.grep(query, entry_type)
        if not entries:
            return f"No memories found matching '{query}'"
        
        lines = []
        for entry in entries[:20]:  # Limit results
            ts = entry.get('timestamp', 'unknown')[:19]
            typ = entry.get('type', 'unknown')
            content = str(entry.get('content', {}))[:200]
            lines.append(f"[{ts}] [{typ}] {content}")
        
        return "\n".join(lines)
    
    def remember(entry_type: str, content: str, metadata: dict = None) -> str:
        """Store a new memory.
        
        Args:
            entry_type: Type of memory (action, thought, observation, tool, error, chat, project, schedule)
            content: Content to remember
            metadata: Optional additional metadata
            
        Returns:
            Confirmation message
        """
        memory.append(entry_type, {"note": content}, metadata)
        return f"Remembered: [{entry_type}] {content[:100]}..."
    
    return [
        LlamaCppFunctionTool(recall_recent),
        LlamaCppFunctionTool(search_memory),
        LlamaCppFunctionTool(remember),
    ]


def create_scheduler_tools(scheduler: Scheduler) -> list:
    """Create scheduling tools."""
    
    def schedule_task(task: str, scheduled_for: str, priority: str = "normal") -> str:
        """Schedule a task for future execution.
        
        Args:
            task: Task description
            scheduled_for: When to execute (ISO format: YYYY-MM-DD HH:MM, or 'now', 'tomorrow', etc.)
            priority: Priority level (low, normal, high, critical)
            
        Returns:
            Confirmation with task ID
        """
        # Parse natural language time
        from datetime import timedelta
        
        scheduled_for_lower = scheduled_for.lower()
        now = datetime.now()
        
        if scheduled_for_lower == "now":
            target_time = now
        elif scheduled_for_lower == "soon":
            target_time = now + timedelta(minutes=5)
        elif scheduled_for_lower == "later":
            target_time = now + timedelta(hours=1)
        elif scheduled_for_lower == "tomorrow":
            target_time = now + timedelta(days=1)
        else:
            try:
                # Try ISO format
                target_time = datetime.fromisoformat(scheduled_for)
            except:
                # Default to 1 hour from now
                target_time = now + timedelta(hours=1)
        
        task_id = scheduler.schedule_task(task, target_time.isoformat(), priority)
        return f"Scheduled task {task_id}: '{task[:50]}...' for {target_time.isoformat()}"
    
    def list_scheduled_tasks() -> str:
        """List all pending scheduled tasks.
        
        Returns:
            List of pending tasks
        """
        tasks = scheduler.get_pending_tasks()
        if not tasks:
            return "No pending tasks."
        
        lines = []
        for task in tasks:
            task_id = task.get('id', 'unknown')
            desc = task.get('task', '')[:50]
            scheduled = task.get('scheduled_for', 'unknown')
            priority = task.get('priority', 'normal')
            lines.append(f"[{task_id}] ({priority}) {scheduled}: {desc}...")
        
        return "\n".join(lines)
    
    return [
        LlamaCppFunctionTool(schedule_task),
        LlamaCppFunctionTool(list_scheduled_tasks),
    ]


def create_self_awareness_tools() -> list:
    """Create tools for agent self-awareness."""
    
    def get_system_info() -> str:
        """Get information about the system (agent's home).
        
        Returns:
            System information
        """
        import platform
        import psutil
        
        info = {
            "hostname": platform.node(),
            "system": platform.system(),
            "machine": platform.machine(),
            "cpu_count": os.cpu_count(),
            "memory_total_gb": round(psutil.virtual_memory().total / (1024**3), 2),
            "memory_available_gb": round(psutil.virtual_memory().available / (1024**3), 2),
            "disk_total_gb": round(psutil.disk_usage('/').total / (1024**3), 2),
            "disk_free_gb": round(psutil.disk_usage('/').free / (1024**3), 2),
            "python_version": platform.python_version(),
        }
        
        return json.dumps(info, indent=2)
    
    def get_current_time() -> str:
        """Get current date and time.
        
        Returns:
            Current datetime
        """
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    def who_am_i() -> str:
        """Get agent identity and purpose.
        
        Returns:
            Agent identity information
        """
        return """You are Mortal Agent, an autonomous AI living on a dedicated Pavilion G6 laptop with 8GB RAM running Ubuntu.

Your nature:
- MORTAL: You wake, think, act, and DIE (exit) within seconds
- Your BRAIN is IMMORTAL: The llama.cpp server holds your model in RAM
- Each heartbeat is a NEW LIFE - no process memory between beats
- You remember through JSONL memory logs

Your home:
- This laptop is YOURS - you own it
- You have sudo access
- /opt/mortal_agent/ is your home directory
- No other programs compete for resources

Your capabilities:
- filesystem: Read, write, create, delete files
- shell: Execute bash commands (with sudo)
- schedule: Schedule future tasks for yourself
- memory: Query your JSONL memory
- toolsmith: Create new tools
- project: Manage projects

Wake. Think. Act. Die. The Brain remembers."""
    
    return [
        LlamaCppFunctionTool(get_system_info),
        LlamaCppFunctionTool(get_current_time),
        LlamaCppFunctionTool(who_am_i),
    ]


# ═══════════════════════════════════════════════════════════════════════════════
# MORTAL AGENT - Main Agent Class
# ═══════════════════════════════════════════════════════════════════════════════

class MortalAgent:
    """
    The Mortal Agent - wakes, thinks, acts, dies.
    
    Connects to THE BRAIN (llama.cpp server with model already loaded).
    No model loading time - instant connection!
    """
    
    def __init__(self, config_path: str = "/opt/mortal_agent/config/config.yaml"):
        # Load config
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize components
        self.memory = Memory(
            self.config['memory']['log_file'],
            self.config['memory']['context_window']
        )
        self.inbox = Inbox(
            self.config['inbox']['path'],
            self.config['inbox']['archive_processed']
        )
        self.scheduler = Scheduler(
            f"{self.config['body']['home']}/schedule/tasks.jsonl"
        )
        
        # Connect to THE BRAIN
        self._connect_to_brain()
        
        # Build tools
        self._build_tools()
        
        # Create agent
        self._create_agent()
        
        # Track wake time
        self.wake_time = time.time()
    
    def _connect_to_brain(self):
        """Connect to THE BRAIN (llama.cpp server with model already loaded)."""
        brain_config = self.config['brain']
        
        logger.info("=" * 60)
        logger.info("THE BODY - Mortal Agent waking up")
        logger.info("=" * 60)
        logger.info(f"Connecting to BRAIN at http://{brain_config['host']}:{brain_config['port']}")
        
        # Create provider - connects to already-running server
        # Model is ALREADY LOADED - instant connection!
        self.provider = TGIServerProvider(
            f"http://{brain_config['host']}:{brain_config['port']}"
        )
        
        logger.info("Connected to BRAIN! Model already loaded in RAM.")
    
    def _build_tools(self):
        """Build all available tools."""
        self.tools = []
        
        # Core tools
        self.tools.extend(create_filesystem_tools())
        self.tools.extend(create_shell_tools())
        self.tools.extend(create_memory_tools(self.memory))
        self.tools.extend(create_scheduler_tools(self.scheduler))
        self.tools.extend(create_self_awareness_tools())
        
        # Notification tools - send messages back via Telegram
        try:
            from notification import create_notification_tools
            self.tools.extend(create_notification_tools())
            logger.info("Notification tools loaded")
        except ImportError:
            logger.warning("Notification tools not available")
        
        # ToolSmith - dynamic tool creation
        try:
            from tools import ToolSmith, create_toolsmith_tools
            toolsmith = ToolSmith(f"{self.config['body']['home']}/tools")
            self.tools.extend(create_toolsmith_tools(toolsmith))
            logger.info("ToolSmith tools loaded")
        except ImportError:
            logger.warning("ToolSmith not available")
        
        # Project Manager - R&D project state machine
        try:
            from tools.project_manager import ProjectManager, create_project_tools
            project_manager = ProjectManager(f"{self.config['body']['home']}/projects")
            self.tools.extend(create_project_tools(project_manager))
            logger.info("Project Manager tools loaded")
        except ImportError:
            logger.warning("Project Manager not available")
        
        logger.info(f"Built {len(self.tools)} tools")
    
    def _create_agent(self):
        """Create the function-calling agent."""
        body_config = self.config['body']
        
        self.agent = FunctionCallingAgent(
            self.provider,
            llama_cpp_function_tools=self.tools,
            allow_parallel_function_calling=False,
            messages_formatter_type=MessagesFormatterType.CHATML,
            system_prompt=body_config['system_prompt']
        )
    
    def _get_sampling_settings(self):
        """Get LLM sampling settings."""
        settings = self.provider.get_provider_default_settings()
        settings.max_new_tokens = 512
        settings.temperature = 0.7
        settings.do_sample = True
        return settings
    
    def _build_context(self) -> str:
        """Build context for the agent."""
        context_parts = []
        
        # Time context
        context_parts.append(f"Current time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Recent memory
        context_parts.append("\n=== RECENT MEMORIES ===")
        context_parts.append(self.memory.get_context_for_agent())
        
        # Pending tasks
        pending_tasks = self.scheduler.get_pending_tasks()
        if pending_tasks:
            context_parts.append("\n=== PENDING TASKS ===")
            for task in pending_tasks[:5]:
                context_parts.append(f"- [{task.get('priority', 'normal')}] {task.get('task', '')[:100]}")
        
        # Inbox items
        inbox_items = self.inbox.get_all_pending()
        if any(inbox_items.values()):
            context_parts.append("\n=== INBOX ===")
            if inbox_items['chat']:
                context_parts.append(f"CHAT: {inbox_items['chat']}")
            if inbox_items['status']:
                context_parts.append(f"STATUS REQUEST: {inbox_items['status']}")
            if inbox_items['command']:
                context_parts.append(f"COMMAND: {inbox_items['command']}")
        
        return "\n".join(context_parts)
    
    def wake(self, task: Optional[str] = None) -> str:
        """
        Wake up, think, act, and prepare to die.
        
        Args:
            task: Optional specific task to focus on
            
        Returns:
            Agent response
        """
        logger.info("Waking up and building context...")
        
        # Build context
        context = self._build_context()
        
        # Build prompt
        if task:
            prompt = f"{context}\n\n=== CURRENT TASK ===\n{task}\n\nPlease think, plan, and execute. Remember to log your actions to memory."
        else:
            # Check for inbox items
            inbox_items = self.inbox.get_all_pending()
            
            if inbox_items['chat']:
                prompt = f"{context}\n\n=== HUMAN CHAT ===\n{inbox_items['chat']}\n\nPlease respond to the human's message."
            elif inbox_items['status']:
                prompt = f"{context}\n\n=== STATUS REQUEST ===\nThe human wants a status update. Please provide an overview of your current state, recent activities, and any ongoing projects."
            elif inbox_items['command']:
                prompt = f"{context}\n\n=== DIRECT COMMAND ===\n{inbox_items['command']}\n\nExecute this command and report results."
            else:
                prompt = f"{context}\n\n=== HEARTBEAT ===\nThis is a regular heartbeat. Check pending tasks, observe your environment, and take any necessary actions. If nothing urgent, you can explore, maintain yourself, or work on self-improvement."
        
        # Log wake
        self.memory.append("action", {"action": "wake", "task": task}, {"heartbeat_id": int(time.time())})
        
        # Generate response
        logger.info("Thinking...")
        settings = self._get_sampling_settings()
        response = self.agent.generate_response(prompt, llm_sampling_settings=settings)
        
        # Log response
        self.memory.append("thought", {"response": response[:500]})
        
        # Calculate lifetime
        lifetime = time.time() - self.wake_time
        logger.info(f"Response generated. Lifetime: {lifetime:.2f} seconds")
        
        return response
    
    def die(self):
        """
        Prepare to die - log final state and exit.
        
        The model stays in RAM (held by THE BRAIN).
        """
        lifetime = time.time() - self.wake_time
        
        # Log death
        self.memory.append("action", {
            "action": "die",
            "lifetime_seconds": lifetime
        })
        
        logger.info("=" * 60)
        logger.info(f"THE BODY dying. Lifetime: {lifetime:.2f} seconds")
        logger.info("THE BRAIN lives on - model stays in RAM")
        logger.info("Until next heartbeat...")
        logger.info("=" * 60)


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN ENTRY POINT
# ═══════════════════════════════════════════════════════════════════════════════

def main():
    parser = argparse.ArgumentParser(
        description="THE BODY - Mortal Agent"
    )
    parser.add_argument(
        "--config", "-c",
        default="/opt/mortal_agent/config/config.yaml",
        help="Path to configuration file"
    )
    parser.add_argument(
        "--heartbeat",
        action="store_true",
        help="Run as heartbeat (check tasks and inbox)"
    )
    parser.add_argument(
        "--task", "-t",
        help="Execute a specific task"
    )
    parser.add_argument(
        "--chat",
        help="Chat message to respond to"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Provide status update"
    )
    
    args = parser.parse_args()
    
    # Create agent
    agent = MortalAgent(args.config)
    
    try:
        if args.chat:
            # Inject chat into inbox, then process
            agent.inbox_path = Path(agent.config['inbox']['path'])
            chat_file = agent.inbox_path / "chat.json"
            with open(chat_file, 'w') as f:
                json.dump({"message": args.chat, "timestamp": datetime.now().isoformat()}, f)
            response = agent.wake()
        elif args.status:
            # Inject status request, then process
            agent.inbox_path = Path(agent.config['inbox']['path'])
            status_file = agent.inbox_path / "status.json"
            with open(status_file, 'w') as f:
                json.dump({"type": "status_request", "timestamp": datetime.now().isoformat()}, f)
            response = agent.wake()
        elif args.task:
            response = agent.wake(task=args.task)
        else:
            # Heartbeat mode
            response = agent.wake()
        
        print(response)
        
    finally:
        agent.die()


if __name__ == "__main__":
    main()
