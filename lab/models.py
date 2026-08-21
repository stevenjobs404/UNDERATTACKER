"""Constants and small helpers shared across lab."""

import re
from datetime import datetime, timezone

TYPES = ["engagement", "ctf", "bugbounty", "tooling", "research"]

STATUSES = ["planning", "active", "reporting", "done"]

SEVERITIES = ["critical", "high", "medium", "low", "info"]

FINDING_STATUSES = ["open", "in_progress", "fixed", "accepted", "wont_fix"]


def now() -> str:
    """ISO-8601 UTC timestamp without microseconds."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def slugify(name: str) -> str:
    """Turn a project name into a filesystem-safe slug."""
    s = re.sub(r"[^a-z0-9]+", "-", name.lower().strip())
    s = s.strip("-")
    return s or "project"


def sev_rank(severity: str) -> int:
    """Ordering key for severities; unknown values sort last."""
    try:
        return SEVERITIES.index(severity)
    except ValueError:
        return len(SEVERITIES)
