"""Utility helpers for TaskFlow."""

import re
import hashlib
from datetime import datetime, timedelta
from typing import Optional


# ── Slug generation ────────────────────────────────────────────────────────────

def slugify(text: str) -> str:
    """Convert a human-readable string to a URL-safe slug."""
    text = text.lower().strip()
    text = re.sub(r"[^\w\s-]", "", text)          # remove special chars
    text = re.sub(r"[\s_-]+", "-", text)           # spaces → dashes
    text = re.sub(r"^-+|-+$", "", text)            # strip leading/trailing dashes
    return text


# ── Date helpers ───────────────────────────────────────────────────────────────

def humanize_date(dt: datetime) -> str:
    """Return a human-readable relative date string."""
    now = datetime.utcnow()
    diff = now - dt

    if diff < timedelta(minutes=1):
        return "just now"
    if diff < timedelta(hours=1):
        minutes = int(diff.total_seconds() / 60)
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    if diff < timedelta(days=1):
        hours = int(diff.total_seconds() / 3600)
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    if diff < timedelta(days=30):
        days = diff.days
        return f"{days} day{'s' if days != 1 else ''} ago"
    return dt.strftime("%b %d, %Y")


def days_until(dt: datetime) -> Optional[int]:
    """Return days until a future datetime, or None if already passed."""
    diff = dt - datetime.utcnow()
    return diff.days if diff.days >= 0 else None


# ── Validation ─────────────────────────────────────────────────────────────────

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def validate_email(email: str) -> bool:
    """Return True if the email address looks syntactically valid."""
    return bool(EMAIL_RE.match(email.strip()))


def validate_username(username: str) -> tuple[bool, str]:
    """
    Validate a username.
    Returns (is_valid, error_message).
    """
    if len(username) < 3:
        return False, "Username must be at least 3 characters."
    if len(username) > 32:
        return False, "Username must be 32 characters or fewer."
    if not re.match(r"^[a-zA-Z0-9_-]+$", username):
        return False, "Username may only contain letters, digits, underscores, and hyphens."
    return True, ""


# ── Security helpers ───────────────────────────────────────────────────────────

def gravatar_url(email: str, size: int = 80) -> str:
    """Generate a Gravatar URL for a given email address."""
    digest = hashlib.md5(email.strip().lower().encode()).hexdigest()
    return f"https://www.gravatar.com/avatar/{digest}?s={size}&d=identicon"


# ── Pagination ─────────────────────────────────────────────────────────────────

def paginate(items: list, page: int, page_size: int) -> dict:
    """Slice a list for pagination and return metadata."""
    total = len(items)
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": items[start:end],
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": max(1, -(-total // page_size)),  # ceiling division
    }
