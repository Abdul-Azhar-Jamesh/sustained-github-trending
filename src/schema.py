"""Normalized event schema and sample parser.

Input is the kept records stream_filter returns, so there is no second
download and no raw payload is stored. Each record becomes one event with
a `kind` (star, fork, issue_opened or pr_opened) instead of a raw
type/action pair, so later days do not re-check those pairs.

Joins use actor_id and repo_id only. Logins and repo names can be renamed,
so they are kept for display and never used as keys. actor_id is an int
everywhere, including the actor-activity counts, whose keys arrive as
strings from JSON.

Records that cannot be parsed are rejected with a counted reason, never
kept silently and never crashing the run. Events with no repo are kept and
flagged with missing_repo, so cleaning can count or drop them openly
instead of the parser hiding them.
"""

from collections import Counter
from datetime import datetime, timezone

# (raw type, payload action) -> kind. Forks carry no action.
KINDS = {
    ("WatchEvent", "started"): "star",
    ("ForkEvent", None): "fork",
    ("IssuesEvent", "opened"): "issue_opened",
    ("PullRequestEvent", "opened"): "pr_opened",
}


def parse_record(record):
    """Return (event, None), or (None, rejection reason)."""
    kind = KINDS.get((record.get("type"), record.get("action")))
    if kind is None:
        return None, "unknown_type_action"
    if not record.get("id") or record.get("actor_id") is None:
        return None, "missing_id_or_actor"
    try:
        created_at = datetime.strptime(
            record["created_at"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
    except (KeyError, TypeError, ValueError):
        return None, "bad_created_at"
    try:
        actor_id = int(record["actor_id"])
        repo_id = record.get("repo_id")
        repo_id = int(repo_id) if repo_id is not None else None
    except (TypeError, ValueError):
        return None, "missing_id_or_actor"
    return {
        "event_id": str(record["id"]),
        "kind": kind,
        "created_at": created_at,
        "actor_id": actor_id,
        "actor_login": record.get("actor_login"),
        "repo_id": repo_id,
        "repo_name": record.get("repo_name"),
        "missing_repo": repo_id is None,
    }, None


def parse_records(records):
    """Return (events, Counter of rejection reasons) for kept records."""
    events, rejected = [], Counter()
    for record in records:
        event, reason = parse_record(record)
        if event is None:
            rejected[reason] += 1
        else:
            events.append(event)
    return events, rejected


def parse_actor_activity(activity):
    """Return actor-activity counts keyed by int actor_id.

    stream_filter counts every event type per actor; those counts are
    keyed by string after a JSON round trip. Converting here keeps the
    low-activity and star-only joins from silently missing.
    """
    return {int(actor_id): int(total) for actor_id, total in activity.items()}
