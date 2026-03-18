# Mortal Agent 🪦🧠

> *"The Body dies, but the Brain lives on."*

A self-evolving AI agent with ephemeral execution - designed for minimal hardware.

## The Philosophy

Standard AI agents run as continuous daemons, consuming RAM and CPU indefinitely. On an 8GB laptop, this is unsustainable.

**Mortal Agent** uses a different architecture:

| Component | Type | Behavior |
|-----------|------|----------|
| **The Body** (agent.py) | Mortal | Ephemeral. Wakes up, thinks, acts, and dies in seconds. |
| **The Brain** (llama.cpp server) | Immortal | Runs in background, holding the AI model in RAM. |

**Key Optimization**: The model is loaded ONCE (30-50 seconds) when The Brain starts. Every heartbeat connects instantly to the already-loaded model.

```
┌────────────────────────────────────────────────────────────────────┐
│                    BOOT SEQUENCE (First Time)                      │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  [Boot] → systemd starts llama-server.service                      │
│              ↓                                                     │
│         Load GGUF model (30-50 sec) ← ONE TIME COST               │
│              ↓                                                     │
│         Model now lives in RAM                                     │
│              ↓                                                     │
│         Server listening on port 8080                              │
│                                                                    │
├────────────────────────────────────────────────────────────────────┤
│                    HEARTBEAT CYCLES (Every N min)                  │
├────────────────────────────────────────────────────────────────────┤
│                                                                    │
│  [Heartbeat] → agent.py wakes up                                   │
│        ↓                                                           │
│  Connect to localhost:8080 (INSTANT - model already loaded!)       │
│        ↓                                                           │
│  Reason → Plan → Execute tools                                     │
│        ↓                                                           │
│  Log to memory, schedule next tasks                                │
│        ↓                                                           │
│  agent.py DIES (exits, frees process RAM)                         │
│        ↓                                                           │
│  Model STAYS loaded in server RAM! ✓                               │
│                                                                    │
└────────────────────────────────────────────────────────────────────┘
```

## Features

- 🪦 **Mortal Architecture** - Ephemeral execution frees resources between cycles
- 🧠 **Immortal Brain** - Persistent llama.cpp server for instant inference
- 💾 **Log-Structured Memory** - JSONL-based memory with tail and grep for efficiency
- 🔧 **ToolSmith** - Agent can create and register new tools
- 📋 **Project Management** - State machine for R&D initiatives
- ⚡ **NOP Optimization** - Only records meaningful actions
- 🤖 **Self-Evolving** - Agent grows its capabilities over time
- 🏠 **System Ownership** - Agent owns the filesystem, has sudo access

## Requirements

- Ubuntu Desktop (default installation)
- 8GB RAM (tested on Pavilion G6 laptop)
- GGUF model (recommended: DarkIdol-Llama-3.1-8B-Instruct or similar)
- Python 3.10+

## Installation

```bash
# Clone or copy the project
git clone <repo> /tmp/mortal_agent
cd /tmp/mortal_agent

# Run installer
sudo ./install.sh
```

The installer will:
1. Install system dependencies (Python, ripgrep, etc.)
2. Create directory structure at `/opt/mortal_agent/`
3. Set up Python virtual environment
4. Install llama-cpp-python and llama-cpp-agent
5. Configure systemd services
6. Prompt for your GGUF model path

## Directory Structure

```
/opt/mortal_agent/
├── agent.py              # The Body - mortal execution
├── config/
│   └── config.yaml       # Main configuration
├── scripts/
│   ├── llama_server.py   # The Brain - immortal server
│   └── heartbeat.sh      # Cron/systemd heartbeat trigger
├── tools/
│   ├── __init__.py       # ToolSmith module
│   ├── project_manager.py
│   └── tool_registry.json
├── memory/
│   └── memory.jsonl      # Persistent memory log
├── inbox/
│   ├── chat.json         # Drop chat messages here
│   ├── status.json       # Request status update
│   └── command.json      # Direct commands
├── logs/
│   └── heartbeat_*.log
├── projects/
│   └── *.json            # Project state files
└── schedule/
    └── tasks.jsonl       # Scheduled tasks
```

## Usage

### Starting the Agent

```bash
# Start The Brain (loads model into RAM)
sudo systemctl start mortal-agent-brain.service

# Start the heartbeat timer (every 5 minutes)
sudo systemctl start mortal-heartbeat.timer

# Or trigger a manual heartbeat
sudo systemctl start mortal-heartbeat.service
```

### Chatting with the Agent

```bash
# Drop a chat message (will be processed on next heartbeat)
echo '{"message": "Hello! What are you working on?"}' > /opt/mortal_agent/inbox/chat.json

# Or run immediately
python3 /opt/mortal_agent/agent.py --chat "Hello!"
```

### Requesting Status

```bash
# Request a status update
echo '{}' > /opt/mortal_agent/inbox/status.json

# Or run immediately
python3 /opt/mortal_agent/agent.py --status
```

### Giving a Direct Task

```bash
# Schedule a task
python3 /opt/mortal_agent/agent.py --task "Check disk space and clean up logs if needed"
```

### Viewing Logs

```bash
# View Brain logs
journalctl -u mortal-agent-brain -f

# View Body logs
journalctl -u mortal-agent-body -f

# View heartbeat logs
tail -f /opt/mortal_agent/logs/heartbeat_*.log
```

## Available Tools

The agent has access to these tools:

### Filesystem
- `read_file(path)` - Read a file
- `write_file(path, content)` - Write to a file
- `list_directory(path)` - List directory contents
- `delete_file(path)` - Delete a file

### Shell
- `execute_shell(command, timeout)` - Execute shell command
- `execute_sudo(command, timeout)` - Execute with sudo

### Memory
- `recall_recent(n)` - Recall last N memories
- `search_memory(query, type)` - Search memories
- `remember(type, content)` - Store a new memory

### Scheduling
- `schedule_task(task, when, priority)` - Schedule future task
- `list_scheduled_tasks()` - List pending tasks

### Self-Awareness
- `get_system_info()` - Get system information
- `get_current_time()` - Get current time
- `who_am_i()` - Get agent identity

### ToolSmith
- `create_new_tool(name, description, code)` - Create a new tool
- `list_my_tools()` - List custom tools
- `delete_my_tool(name)` - Delete a tool

### Project Management
- `create_project(name, description)` - Start a new project
- `list_projects(state)` - List projects
- `update_project_status(name, status, note)` - Update project state
- `add_project_task(project, task)` - Add a task
- `complete_project_task(project, task_id)` - Complete a task
- `add_project_note(project, note)` - Add a note
- `report_blocker(project, blocker)` - Report a blocker
- `resolve_blocker(project, blocker_id, resolution)` - Resolve a blocker

## Project States

```
IDEA → PLANNING → IN_PROGRESS → TESTING → COMPLETED
                ↘ BLOCKED → IN_PROGRESS
                           ↘ ABANDONED
```

## Memory Categories

- `action` - Actions taken
- `observation` - Observations made
- `thought` - Internal reasoning
- `tool` - Tool executions
- `error` - Errors encountered
- `chat` - Human conversations
- `project` - Project updates
- `schedule` - Scheduled tasks

## Configuration

Edit `/opt/mortal_agent/config/config.yaml`:

```yaml
brain:
  model_path: "/path/to/model.gguf"
  port: 8080
  n_ctx: 4096
  n_gpu_layers: 0  # CPU only
  n_threads: 4

heartbeat:
  interval_minutes: 5
  max_execution_seconds: 120

memory:
  context_window: 50
```

## Architecture Details

### The Brain (Immortal)

- Runs as a systemd service
- Loads GGUF model once at boot
- Keeps model in RAM permanently
- Serves inference requests on port 8080
- Uses llama-cpp-python HTTP server

### The Body (Mortal)

- Triggered by systemd timer or cron
- Connects to The Brain (instant - model already loaded)
- Builds context from memory, tasks, inbox
- Uses llama-cpp-agent for function calling
- Executes tools, logs results
- Schedules next actions
- Exits (dies) within seconds

### Heartbeat Flow

1. Timer triggers agent.py
2. Agent connects to localhost:8080
3. Load recent memories
4. Check inbox (chat/status/commands)
5. Check scheduled tasks
6. Agent reasons and acts
7. Log actions to memory
8. Schedule future tasks if needed
9. Agent exits (dies)
10. Model stays in RAM

## Self-Evolution

The agent can create new tools for itself:

```python
# Agent calls this during a heartbeat:
create_new_tool(
    name="check_weather",
    description="Check current weather",
    code='''
def check_weather(location: str = "local") -> str:
    """Check weather for a location."""
    import subprocess
    result = subprocess.run(
        ["curl", f"wttr.in/{location}?format=3"],
        capture_output=True, text=True
    )
    return result.stdout.strip()
'''
)
```

The new tool is saved and will be available in future heartbeats.

## Troubleshooting

### The Brain won't start

```bash
# Check logs
journalctl -u mortal-agent-brain -n 50

# Verify model path in config
cat /opt/mortal_agent/config/config.yaml | grep model_path

# Test manually
python3 /opt/mortal_agent/scripts/llama_server.py --config /opt/mortal_agent/config/config.yaml
```

### Agent can't connect to Brain

```bash
# Check if server is running
curl http://127.0.0.1:8080/health

# Check port
netstat -tlnp | grep 8080
```

### Memory issues

```bash
# Check memory usage
free -h

# The Brain should use ~4-6GB (model dependent)
# The Body should use <500MB per heartbeat
```

## Remote Access

### SSH Access

```bash
# From your desktop, connect to the laptop
ssh user@192.168.1.100  # Replace with your laptop's IP

# Enable SSH on the laptop
sudo systemctl enable ssh
sudo systemctl start ssh
```

### Telegram Bot

Control your agent remotely via Telegram!

#### Setup

1. **Create a bot**: Message @BotFather on Telegram, send `/newbot`
2. **Get your chat ID**: Message @userinfobot on Telegram
3. **Configure**:

```bash
# Edit config
nano /opt/mortal_agent/config/config.yaml

# Update telegram section:
telegram:
  bot_token: "1234567890:ABCdef..."  # Your bot token
  notification_chat_id: "123456789"   # Your chat ID
  authorized_users: [123456789]       # Your user ID
```

4. **Start the bot**:

```bash
sudo systemctl start mortal-agent-telegram.service
sudo systemctl enable mortal-agent-telegram.service
```

#### Telegram Commands

| Command | Description |
|---------|-------------|
| `/start` | Show welcome message |
| `/status` | Get system status |
| `/chat <msg>` | Send message to agent |
| `/run <cmd>` | Execute direct command |
| `/tasks` | List pending tasks |
| `/logs [n]` | View recent logs |
| `/restart` | Restart the brain |
| `/stop` | Stop heartbeat timer |
| `/start_timer` | Start heartbeat timer |

#### Example Session

```
You: /chat What are you working on?
Bot: ✅ Message sent to agent. Will be processed on next heartbeat.

... (agent processes on heartbeat) ...

Bot: 💬 Response
     You: What are you working on?
     Agent: I'm organizing my memory logs and have scheduled
     a disk cleanup for tomorrow...
```

#### Notifications

The agent can send you notifications:

- Task completion
- Errors
- Project updates
- Status reports

In agent code:
```python
# Agent sends notification
send_notification("Task completed successfully!", level="success")
```

## License

MIT

---

*"The Body dies, but the Brain lives on."*
