"""Application configuration for TaskFlow."""

from dataclasses import dataclass


@dataclass
class DatabaseConfig:
    host: str = "localhost"
    port: int = 5432
    name: str = "taskflow_db"
    user: str = "admin"
    password: str = ""  # loaded from env in production
    pool_size: int = 10
    max_overflow: int = 20


@dataclass
class AppConfig:
    debug: bool = False
    secret_key: str = "changeme-in-production"
    max_tasks_per_project: int = 500
    default_page_size: int = 20
    allow_guest_access: bool = False
    db: DatabaseConfig = None

    def __post_init__(self):
        if self.db is None:
            self.db = DatabaseConfig()


# Singleton config used across the app
config = AppConfig()
