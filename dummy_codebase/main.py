"""
TaskFlow — sample usage demonstrating the full service layer.
Run this file directly to see a demo run.
"""

from datetime import datetime, timedelta

from dummy_codebase.models import Priority, TaskStatus, UserRole
from dummy_codebase.services import UserService, ProjectService, TaskService
from dummy_codebase.utils import humanize_date, paginate


def main():
    # ── Bootstrap services ────────────────────────────────────────────
    user_svc = UserService()
    project_svc = ProjectService(user_svc)
    task_svc = TaskService(project_svc)

    # ── Create users ──────────────────────────────────────────────────
    alice = user_svc.create_user("alice", "alice@example.com", "Alice Johnson", UserRole.OWNER)
    bob = user_svc.create_user("bob", "bob@example.com", "Bob Smith")
    carol = user_svc.create_user("carol", "carol@example.com", "Carol White", UserRole.ADMIN)

    print(f"Users created: {[u.username for u in user_svc.list_users()]}")

    # ── Create a project ──────────────────────────────────────────────
    project = project_svc.create_project(
        name="Website Redesign",
        owner=alice,
        description="Full overhaul of the marketing website.",
    )
    project_svc.add_member(project, bob)
    project_svc.add_member(project, carol)

    print(f"\nProject: {project.name} (slug: {project.slug})")
    print(f"Members: {[m.username for m in project.members]}")

    # ── Create tasks ──────────────────────────────────────────────────
    t1 = task_svc.create_task(
        title="Design new homepage mockup",
        project=project,
        created_by=alice,
        priority=Priority.HIGH,
        assignee=bob,
        due_date=datetime.utcnow() + timedelta(days=7),
        estimated_hours=8.0,
    )
    t2 = task_svc.create_task(
        title="Write copy for About page",
        project=project,
        created_by=carol,
        priority=Priority.MEDIUM,
        assignee=carol,
        estimated_hours=3.0,
    )
    t3 = task_svc.create_task(
        title="Set up CI/CD pipeline",
        project=project,
        created_by=alice,
        priority=Priority.CRITICAL,
        assignee=alice,
        due_date=datetime.utcnow() - timedelta(days=1),  # overdue!
    )

    # ── Update task states ────────────────────────────────────────────
    task_svc.update_status(t1, TaskStatus.IN_PROGRESS, bob)
    task_svc.log_hours(t1, 3.5)
    task_svc.add_comment(t1, bob, "Mockup is 50% done, sharing a draft tomorrow.")
    task_svc.update_status(t2, TaskStatus.DONE, carol)

    # ── Print summary ─────────────────────────────────────────────────
    print(f"\n--- Project Summary ---")
    print(f"Total tasks:      {project.task_count()}")
    print(f"Open tasks:       {project.open_task_count()}")
    print(f"Completion rate:  {project.completion_rate()}%")

    print("\n--- Task Details ---")
    for task in project.tasks:
        overdue = " ⚠ OVERDUE" if task.is_overdue() else ""
        print(
            f"[{task.status.value:<12}] [{task.priority.value:<8}] "
            f"{task.title}{overdue}"
        )
        if task.estimated_hours:
            print(f"  Progress: {task.progress_percent():.0f}%  "
                  f"({task.logged_hours}h / {task.estimated_hours}h)")

    # ── Pagination demo ───────────────────────────────────────────────
    all_tasks = project.tasks
    page_result = paginate(all_tasks, page=1, page_size=2)
    print(f"\nPaginated tasks (page 1 of {page_result['total_pages']}): "
          f"{[t.title for t in page_result['items']]}")


if __name__ == "__main__":
    main()
