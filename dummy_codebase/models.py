"""Domain models for the TaskFlow project management system."""

from __future__ import annotations
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class Priority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class TaskStatus(Enum):
    BACKLOG = "backlog"
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class UserRole(Enum):
    VIEWER = "viewer"
    MEMBER = "member"
    ADMIN = "admin"
    OWNER = "owner"


@dataclass
class User:
    id: int
    username: str
    email: str
    full_name: str
    role: UserRole = UserRole.MEMBER
    is_active: bool = True
    created_at: datetime = field(default_factory=datetime.utcnow)
    avatar_url: Optional[str] = None

    def is_admin(self) -> bool:
        return self.role in (UserRole.ADMIN, UserRole.OWNER)

    def display_name(self) -> str:
        return self.full_name or self.username


@dataclass
class Tag:
    id: int
    name: str
    color: str = "#6b7280"  # hex color for UI display


@dataclass
class Comment:
    id: int
    task_id: int
    author: User
    body: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: Optional[datetime] = None

    def is_edited(self) -> bool:
        return self.updated_at is not None


@dataclass
class Task:
    id: int
    title: str
    project_id: int
    created_by: User
    description: str = ""
    status: TaskStatus = TaskStatus.TODO
    priority: Priority = Priority.MEDIUM
    assignee: Optional[User] = None
    due_date: Optional[datetime] = None
    tags: List[Tag] = field(default_factory=list)
    comments: List[Comment] = field(default_factory=list)
    estimated_hours: Optional[float] = None
    logged_hours: float = 0.0
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    parent_task_id: Optional[int] = None  # for sub-tasks

    def is_overdue(self) -> bool:
        if self.due_date is None or self.status == TaskStatus.DONE:
            return False
        return datetime.utcnow() > self.due_date

    def progress_percent(self) -> float:
        if not self.estimated_hours:
            return 0.0
        return min(100.0, (self.logged_hours / self.estimated_hours) * 100)


@dataclass
class Project:
    id: int
    name: str
    slug: str
    owner: User
    description: str = ""
    is_private: bool = False
    members: List[User] = field(default_factory=list)
    tasks: List[Task] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.utcnow)

    def task_count(self) -> int:
        return len(self.tasks)

    def open_task_count(self) -> int:
        return sum(
            1 for t in self.tasks
            if t.status not in (TaskStatus.DONE, TaskStatus.CANCELLED)
        )

    def completion_rate(self) -> float:
        if not self.tasks:
            return 0.0
        done = sum(1 for t in self.tasks if t.status == TaskStatus.DONE)
        return round(done / len(self.tasks) * 100, 1)
