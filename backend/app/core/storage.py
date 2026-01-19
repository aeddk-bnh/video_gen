"""In-memory project storage (will be replaced with database in production)."""
from typing import Dict, Optional
from uuid import UUID

from app.core.exceptions import ProjectNotFoundError
from app.models.project import Project


class ProjectStore:
    """Simple in-memory storage for projects."""
    
    def __init__(self):
        self._projects: Dict[UUID, Project] = {}
    
    def create(self, project: Project) -> Project:
        """Store a new project."""
        self._projects[project.id] = project
        return project
    
    def get(self, project_id: UUID) -> Project:
        """Retrieve a project by ID."""
        project = self._projects.get(project_id)
        if not project:
            raise ProjectNotFoundError(f"Project {project_id} not found")
        return project
    
    def update(self, project: Project) -> Project:
        """Update an existing project."""
        if project.id not in self._projects:
            raise ProjectNotFoundError(f"Project {project.id} not found")
        self._projects[project.id] = project
        return project
    
    def list_all(self) -> list[Project]:
        """List all projects."""
        return list(self._projects.values())
    
    def delete(self, project_id: UUID) -> None:
        """Delete a project."""
        if project_id in self._projects:
            del self._projects[project_id]


# Global singleton instance
project_store = ProjectStore()
