"""
═══════════════════════════════════════════════════════════════════════════════
PROJECT MANAGER - R&D Project State Machine
═══════════════════════════════════════════════════════════════════════════════

Manages R&D projects with state transitions:
  IDEA → PLANNING → IN_PROGRESS → TESTING → COMPLETED
                ↘ BLOCKED → IN_PROGRESS
                           ↘ ABANDONED

Projects are stored in /opt/mortal_agent/projects/
═══════════════════════════════════════════════════════════════════════════════
"""

import json
from datetime import datetime
from pathlib import Path
from typing import Optional
from enum import Enum


class ProjectState(str, Enum):
    """Project states with allowed transitions."""
    IDEA = "idea"
    PLANNING = "planning"
    IN_PROGRESS = "in_progress"
    TESTING = "testing"
    BLOCKED = "blocked"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


# Valid state transitions
STATE_TRANSITIONS = {
    ProjectState.IDEA: [ProjectState.PLANNING, ProjectState.ABANDONED],
    ProjectState.PLANNING: [ProjectState.IN_PROGRESS, ProjectState.ABANDONED],
    ProjectState.IN_PROGRESS: [ProjectState.TESTING, ProjectState.BLOCKED, ProjectState.ABANDONED],
    ProjectState.TESTING: [ProjectState.COMPLETED, ProjectState.IN_PROGRESS, ProjectState.BLOCKED],
    ProjectState.BLOCKED: [ProjectState.IN_PROGRESS, ProjectState.ABANDONED],
    ProjectState.COMPLETED: [],  # Terminal state
    ProjectState.ABANDONED: [],  # Terminal state
}


class Project:
    """A project managed by the agent."""
    
    def __init__(self, name: str, description: str, state: ProjectState = ProjectState.IDEA):
        self.name = name
        self.description = description
        self.state = state
        self.created = datetime.now().isoformat()
        self.updated = self.created
        self.history = []
        self.tasks = []
        self.notes = []
        self.blockers = []
    
    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "state": self.state.value,
            "created": self.created,
            "updated": self.updated,
            "history": self.history,
            "tasks": self.tasks,
            "notes": self.notes,
            "blockers": self.blockers
        }
    
    @classmethod
    def from_dict(cls, data: dict) -> 'Project':
        project = cls(
            name=data["name"],
            description=data["description"],
            state=ProjectState(data["state"])
        )
        project.created = data.get("created", project.created)
        project.updated = data.get("updated", project.updated)
        project.history = data.get("history", [])
        project.tasks = data.get("tasks", [])
        project.notes = data.get("notes", [])
        project.blockers = data.get("blockers", [])
        return project


class ProjectManager:
    """Manage multiple R&D projects."""
    
    def __init__(self, projects_dir: str = "/opt/mortal_agent/projects"):
        self.projects_dir = Path(projects_dir)
        self.projects_dir.mkdir(parents=True, exist_ok=True)
        self.projects = {}
        self._load_projects()
    
    def _load_projects(self):
        """Load all projects from disk."""
        for project_file in self.projects_dir.glob("*.json"):
            with open(project_file, 'r') as f:
                try:
                    data = json.load(f)
                    project = Project.from_dict(data)
                    self.projects[project.name] = project
                except Exception as e:
                    print(f"Error loading project {project_file}: {e}")
    
    def _save_project(self, project: Project):
        """Save a project to disk."""
        project_file = self.projects_dir / f"{project.name.replace(' ', '_').lower()}.json"
        with open(project_file, 'w') as f:
            json.dump(project.to_dict(), f, indent=2)
    
    def create_project(self, name: str, description: str) -> dict:
        """Create a new project."""
        if name in self.projects:
            return {"status": "error", "message": f"Project '{name}' already exists"}
        
        project = Project(name, description)
        self.projects[name] = project
        self._save_project(project)
        
        return {
            "status": "success",
            "message": f"Project '{name}' created",
            "project": project.to_dict()
        }
    
    def get_project(self, name: str) -> Optional[Project]:
        """Get a project by name."""
        return self.projects.get(name)
    
    def list_projects(self, state: Optional[str] = None) -> list:
        """List all projects, optionally filtered by state."""
        projects = list(self.projects.values())
        if state:
            projects = [p for p in projects if p.state.value == state]
        return [p.to_dict() for p in projects]
    
    def transition_state(self, name: str, new_state: str, note: str = "") -> dict:
        """Transition a project to a new state."""
        project = self.projects.get(name)
        if not project:
            return {"status": "error", "message": f"Project '{name}' not found"}
        
        try:
            target_state = ProjectState(new_state)
        except ValueError:
            return {"status": "error", "message": f"Invalid state: {new_state}"}
        
        # Check if transition is valid
        if target_state not in STATE_TRANSITIONS.get(project.state, []):
            valid_transitions = [s.value for s in STATE_TRANSITIONS.get(project.state, [])]
            return {
                "status": "error",
                "message": f"Cannot transition from {project.state.value} to {new_state}. Valid transitions: {valid_transitions}"
            }
        
        # Record history
        old_state = project.state.value
        project.history.append({
            "from": old_state,
            "to": new_state,
            "timestamp": datetime.now().isoformat(),
            "note": note
        })
        
        # Update state
        project.state = target_state
        project.updated = datetime.now().isoformat()
        
        self._save_project(project)
        
        return {
            "status": "success",
            "message": f"Project '{name}' transitioned from {old_state} to {new_state}",
            "project": project.to_dict()
        }
    
    def add_task(self, project_name: str, task: str) -> dict:
        """Add a task to a project."""
        project = self.projects.get(project_name)
        if not project:
            return {"status": "error", "message": f"Project '{project_name}' not found"}
        
        task_entry = {
            "id": f"task_{len(project.tasks) + 1}",
            "task": task,
            "completed": False,
            "created": datetime.now().isoformat()
        }
        project.tasks.append(task_entry)
        project.updated = datetime.now().isoformat()
        self._save_project(project)
        
        return {"status": "success", "task": task_entry}
    
    def complete_task(self, project_name: str, task_id: str) -> dict:
        """Mark a task as completed."""
        project = self.projects.get(project_name)
        if not project:
            return {"status": "error", "message": f"Project '{project_name}' not found"}
        
        for task in project.tasks:
            if task["id"] == task_id:
                task["completed"] = True
                task["completed_at"] = datetime.now().isoformat()
                project.updated = datetime.now().isoformat()
                self._save_project(project)
                return {"status": "success", "task": task}
        
        return {"status": "error", "message": f"Task '{task_id}' not found"}
    
    def add_note(self, project_name: str, note: str) -> dict:
        """Add a note to a project."""
        project = self.projects.get(project_name)
        if not project:
            return {"status": "error", "message": f"Project '{project_name}' not found"}
        
        note_entry = {
            "note": note,
            "timestamp": datetime.now().isoformat()
        }
        project.notes.append(note_entry)
        project.updated = datetime.now().isoformat()
        self._save_project(project)
        
        return {"status": "success", "note": note_entry}
    
    def add_blocker(self, project_name: str, blocker: str) -> dict:
        """Add a blocker to a project."""
        project = self.projects.get(project_name)
        if not project:
            return {"status": "error", "message": f"Project '{project_name}' not found"}
        
        blocker_entry = {
            "id": f"blocker_{len(project.blockers) + 1}",
            "blocker": blocker,
            "resolved": False,
            "created": datetime.now().isoformat()
        }
        project.blockers.append(blocker_entry)
        project.updated = datetime.now().isoformat()
        
        # Auto-transition to blocked if not already
        if project.state not in [ProjectState.BLOCKED, ProjectState.ABANDONED]:
            self.transition_state(project_name, "blocked", f"Blocker added: {blocker[:50]}")
        
        self._save_project(project)
        return {"status": "success", "blocker": blocker_entry}
    
    def resolve_blocker(self, project_name: str, blocker_id: str, resolution: str = "") -> dict:
        """Resolve a blocker."""
        project = self.projects.get(project_name)
        if not project:
            return {"status": "error", "message": f"Project '{project_name}' not found"}
        
        for blocker in project.blockers:
            if blocker["id"] == blocker_id:
                blocker["resolved"] = True
                blocker["resolution"] = resolution
                blocker["resolved_at"] = datetime.now().isoformat()
                project.updated = datetime.now().isoformat()
                self._save_project(project)
                return {"status": "success", "blocker": blocker}
        
        return {"status": "error", "message": f"Blocker '{blocker_id}' not found"}


def create_project_tools(manager: ProjectManager) -> list:
    """Create project management tools for the agent."""
    from llama_cpp_agent import LlamaCppFunctionTool
    
    def create_project(name: str, description: str) -> str:
        """Create a new R&D project.
        
        Args:
            name: Project name
            description: Project description
            
        Returns:
            Status message
        """
        result = manager.create_project(name, description)
        return json.dumps(result, indent=2)
    
    def list_projects(state: str = None) -> str:
        """List all projects.
        
        Args:
            state: Filter by state (optional): idea, planning, in_progress, testing, blocked, completed, abandoned
            
        Returns:
            List of projects
        """
        projects = manager.list_projects(state)
        if not projects:
            return "No projects found."
        
        lines = ["Projects:"]
        for p in projects:
            lines.append(f"- [{p['state'].upper()}] {p['name']}: {p['description'][:50]}...")
        
        return "\n".join(lines)
    
    def update_project_status(project_name: str, new_status: str, note: str = "") -> str:
        """Update project status.
        
        Args:
            project_name: Name of the project
            new_status: New status (planning, in_progress, testing, blocked, completed, abandoned)
            note: Optional note about the transition
            
        Returns:
            Status message
        """
        result = manager.transition_state(project_name, new_status, note)
        return json.dumps(result, indent=2)
    
    def add_project_task(project_name: str, task: str) -> str:
        """Add a task to a project.
        
        Args:
            project_name: Name of the project
            task: Task description
            
        Returns:
            Status message
        """
        result = manager.add_task(project_name, task)
        return json.dumps(result, indent=2)
    
    def complete_project_task(project_name: str, task_id: str) -> str:
        """Mark a project task as completed.
        
        Args:
            project_name: Name of the project
            task_id: ID of the task (e.g., 'task_1')
            
        Returns:
            Status message
        """
        result = manager.complete_task(project_name, task_id)
        return json.dumps(result, indent=2)
    
    def add_project_note(project_name: str, note: str) -> str:
        """Add a note to a project.
        
        Args:
            project_name: Name of the project
            note: Note content
            
        Returns:
            Status message
        """
        result = manager.add_note(project_name, note)
        return json.dumps(result, indent=2)
    
    def report_blocker(project_name: str, blocker: str) -> str:
        """Report a blocker on a project.
        
        Args:
            project_name: Name of the project
            blocker: Description of what's blocking progress
            
        Returns:
            Status message
        """
        result = manager.add_blocker(project_name, blocker)
        return json.dumps(result, indent=2)
    
    def resolve_blocker(project_name: str, blocker_id: str, resolution: str = "") -> str:
        """Resolve a blocker.
        
        Args:
            project_name: Name of the project
            blocker_id: ID of the blocker (e.g., 'blocker_1')
            resolution: How it was resolved
            
        Returns:
            Status message
        """
        result = manager.resolve_blocker(project_name, blocker_id, resolution)
        return json.dumps(result, indent=2)
    
    return [
        LlamaCppFunctionTool(create_project),
        LlamaCppFunctionTool(list_projects),
        LlamaCppFunctionTool(update_project_status),
        LlamaCppFunctionTool(add_project_task),
        LlamaCppFunctionTool(complete_project_task),
        LlamaCppFunctionTool(add_project_note),
        LlamaCppFunctionTool(report_blocker),
        LlamaCppFunctionTool(resolve_blocker),
    ]
