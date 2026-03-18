#!/usr/bin/env python3
"""
═══════════════════════════════════════════════════════════════════════════════
MORTAL AGENT - Chat CLI
═══════════════════════════════════════════════════════════════════════════════

Simple CLI for chatting with the Mortal Agent.

Usage:
    python chat.py                     # Start interactive session
    python chat.py "Hello!"            # Send single message
    python chat.py --status            # Request status
    python chat.py --task "Do X"       # Give a task
═══════════════════════════════════════════════════════════════════════════════
"""

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

# Default paths
DEFAULT_INBOX = "/opt/mortal_agent/inbox"
DEFAULT_CONFIG = "/opt/mortal_agent/config/config.yaml"


def inject_chat(message: str, inbox_path: str = DEFAULT_INBOX):
    """Inject a chat message into the agent's inbox."""
    inbox = Path(inbox_path)
    inbox.mkdir(parents=True, exist_ok=True)
    
    chat_file = inbox / "chat.json"
    with open(chat_file, 'w') as f:
        json.dump({
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "source": "chat_cli"
        }, f, indent=2)
    
    print(f"✓ Chat message injected to {chat_file}")
    print(f"  Message: {message}")
    print(f"  The agent will process this on its next heartbeat.")
    print(f"  Or run: python agent.py --heartbeat")


def inject_status_request(inbox_path: str = DEFAULT_INBOX):
    """Inject a status request into the agent's inbox."""
    inbox = Path(inbox_path)
    inbox.mkdir(parents=True, exist_ok=True)
    
    status_file = inbox / "status.json"
    with open(status_file, 'w') as f:
        json.dump({
            "type": "status_request",
            "timestamp": datetime.now().isoformat(),
            "source": "chat_cli"
        }, f, indent=2)
    
    print(f"✓ Status request injected to {status_file}")
    print(f"  The agent will provide a status update on its next heartbeat.")


def inject_command(command: str, inbox_path: str = DEFAULT_INBOX):
    """Inject a direct command into the agent's inbox."""
    inbox = Path(inbox_path)
    inbox.mkdir(parents=True, exist_ok=True)
    
    cmd_file = inbox / "command.json"
    with open(cmd_file, 'w') as f:
        json.dump({
            "command": command,
            "timestamp": datetime.now().isoformat(),
            "source": "chat_cli"
        }, f, indent=2)
    
    print(f"✓ Command injected to {cmd_file}")
    print(f"  Command: {command}")


def interactive_session(inbox_path: str = DEFAULT_INBOX, config_path: str = DEFAULT_CONFIG):
    """Start an interactive chat session."""
    print("=" * 60)
    print("MORTAL AGENT - Interactive Chat")
    print("=" * 60)
    print("Commands:")
    print("  /status  - Request status update")
    print("  /task X  - Give a task")
    print("  /clear   - Clear inbox")
    print("  /quit    - Exit")
    print("=" * 60)
    print()
    
    while True:
        try:
            user_input = input("You: ").strip()
            
            if not user_input:
                continue
            
            if user_input == "/quit":
                print("Goodbye!")
                break
            
            elif user_input == "/status":
                inject_status_request(inbox_path)
            
            elif user_input.startswith("/task "):
                task = user_input[6:].strip()
                inject_command(task, inbox_path)
            
            elif user_input == "/clear":
                inbox = Path(inbox_path)
                for f in inbox.glob("*.json"):
                    f.unlink()
                print("✓ Inbox cleared")
            
            else:
                inject_chat(user_input, inbox_path)
        
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except EOFError:
            break


def main():
    parser = argparse.ArgumentParser(
        description="Chat with Mortal Agent"
    )
    parser.add_argument(
        "message",
        nargs="?",
        help="Message to send (if not provided, starts interactive session)"
    )
    parser.add_argument(
        "--status",
        action="store_true",
        help="Request status update"
    )
    parser.add_argument(
        "--task",
        help="Give a task to the agent"
    )
    parser.add_argument(
        "--inbox",
        default=DEFAULT_INBOX,
        help=f"Inbox path (default: {DEFAULT_INBOX})"
    )
    
    args = parser.parse_args()
    
    if args.status:
        inject_status_request(args.inbox)
    elif args.task:
        inject_command(args.task, args.inbox)
    elif args.message:
        inject_chat(args.message, args.inbox)
    else:
        interactive_session(args.inbox)


if __name__ == "__main__":
    main()
