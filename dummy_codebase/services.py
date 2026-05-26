"""Service layer for TaskFlow — business logic lives here."""

from __future__ import annotations
from datetime import datetime
from typing import List, Optional

from dummy_codebase.models import (
    Project, Task, User, Comment, Tag,
    TaskStatus, Priority, UserRole,
)
from dummy_codebase.utils import slugify, validate_email, validate_username
from dummy_codebase.config import config


class UserService:
    """Handles user creation, lookup, and role management."""

    def __init__(self):
        self._store: dict[int, User] = {}
        self._next_id: int = 1

    def create_user(
        self,
        username: str,
        email: str,
        full_name: str,
        role: UserRole = UserRole.MEMBER,
    ) -> User:
        valid, err = validate_username(username)
        if not valid:
            raise ValueError(err)
        if not validate_email(email):
            raise ValueError(f"Invalid email address: {email}")
        if any(u.username == username for u in self._store.values()):
            raise ValueError(f"Username '{username}' is already taken.")

        user = User(
            id=self._next_id,
            username=username,
            email=email,
            full_name=full_name,
            role=role,
        )
        self._store[self._next_id] = user
        self._next_id += 1
        return user

    def get_user(self, user_id: int) -> Optional[User]:
        return self._store.get(user_id)

    def list_users(self, active_only: bool = True) -> List[User]:
        users = list(self._store.values())
        if active_only:
            users = [u for u in users if u.is_active]
        return users

    def deactivate_user(self, user_id: int) -> None:
        user = self._store.get(user_id)
        if user is None:
            raise KeyError(f"User {user_id} not found.")
        user.is_active = False


class ProjectService:
    """Handles project creation, membership, and retrieval."""

    def __init__(self, user_service: UserService):
        self._store: dict[int, Project] = {}
        self._next_id: int = 1
        self._user_service = user_service

    def create_project(
        self,
        name: str,
        owner: User,
        description: str = "",
        is_private: bool = False,
    ) -> Project:
        if not name.strip():
            raise ValueError("Project name cannot be empty.")
        slug = slugify(name)
        if any(p.slug == slug for p in self._store.values()):
            slug = f"{slug}-{self._next_id}"

        project = Project(
            id=self._next_id,
            name=name.strip(),
            slug=slug,
            owner=owner,
            description=description,
            is_private=is_private,
            members=[owner],
        )
        self._store[self._next_id] = project
        self._next_id += 1
        return project

    def add_member(self, project: Project, user: User) -> None:
        if user in project.members:
            return  # already a member — idempotent
        project.members.append(user)

    def remove_member(self, project: Project, user: User, requester: User) -> None:
        if not requester.is_admin() and requester != project.owner:
            raise PermissionError("Only admins or the project owner can remove members.")
        if user == project.owner:
            raise ValueError("Cannot remove the project owner.")
        project.members = [m for m in project.members if m.id != user.id]

    def get_project(self, project_id: int) -> Optional[Project]:
        return self._store.get(project_id)

    def list_projects(self, user: User) -> List[Project]:
        """Return projects visible to the given user."""
        return [
            p for p in self._store.values()
            if not p.is_private or user in p.members
        ]


class TaskService:
    """Handles task creation, updates, assignment, and comments."""

    def __init__(self, project_service: ProjectService):
        self._store: dict[int, Task] = {}
        self._next_id: int = 1
        self._comment_id: int = 1
        self._project_service = project_service

    def create_task(
        self,
        title: str,
        project: Project,
        created_by: User,
        description: str = "",
        priority: Priority = Priority.MEDIUM,
        assignee: Optional[User] = None,
        due_date: Optional[datetime] = None,
        estimated_hours: Optional[float] = None,
        parent_task_id: Optional[int] = None,
    ) -> Task:
        if not title.strip():
            raise ValueError("Task title cannot be empty.")
        if project.task_count() >= config.max_tasks_per_project:
            raise RuntimeError(
                f"Project has reached the maximum of {config.max_tasks_per_project} tasks."
            )

        task = Task(
            id=self._next_id,
            title=title.strip(),
            project_id=project.id,
            created_by=created_by,
            description=description,
            priority=priority,
            assignee=assignee,
            due_date=due_date,
            estimated_hours=estimated_hours,
            parent_task_id=parent_task_id,
        )
        project.tasks.append(task)
        self._store[self._next_id] = task
        self._next_id += 1
        return task

    def update_status(self, task: Task, new_status: TaskStatus, actor: User) -> None:
        if task.status == TaskStatus.DONE and not actor.is_admin():
            raise PermissionError("Only admins can re-open completed tasks.")
        task.status = new_status
        task.updated_at = datetime.utcnow()

    def assign_task(self, task: Task, assignee: Optional[User]) -> None:
        task.assignee = assignee
        task.updated_at = datetime.utcnow()

    def log_hours(self, task: Task, hours: float) -> None:
        if hours <= 0:
            raise ValueError("Logged hours must be positive.")
        task.logged_hours += hours
        task.updated_at = datetime.utcnow()

    def add_comment(self, task: Task, author: User, body: str) -> Comment:
        if not body.strip():
            raise ValueError("Comment body cannot be empty.")
        comment = Comment(
            id=self._comment_id,
            task_id=task.id,
            author=author,
            body=body.strip(),
        )
        task.comments.append(comment)
        self._comment_id += 1
        return comment

    def add_tag(self, task: Task, tag: Tag) -> None:
        if tag not in task.tags:
            task.tags.append(tag)

    def get_task(self, task_id: int) -> Optional[Task]:
        return self._store.get(task_id)

    def filter_tasks(
        self,
        project: Project,
        status: Optional[TaskStatus] = None,
        assignee: Optional[User] = None,
        priority: Optional[Priority] = None,
    ) -> List[Task]:
        tasks = project.tasks
        if status:
            tasks = [t for t in tasks if t.status == status]
        if assignee:
            tasks = [t for t in tasks if t.assignee and t.assignee.id == assignee.id]
        if priority:
            tasks = [t for t in tasks if t.priority == priority]
        return tasks
