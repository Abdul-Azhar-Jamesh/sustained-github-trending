import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from schema import parse_actor_activity, parse_records

RECORDS = [
    {"id": "1", "type": "WatchEvent", "action": "started",
     "created_at": "2026-10-14T12:10:00Z", "actor_id": 10,
     "actor_login": "a", "repo_id": 1, "repo_name": "x/y"},
    # forks carry no action
    {"id": "2", "type": "ForkEvent", "action": None,
     "created_at": "2026-10-14T09:00:00Z", "actor_id": 11,
     "actor_login": "b", "repo_id": 1, "repo_name": "x/y"},
    {"id": "3", "type": "IssuesEvent", "action": "opened",
     "created_at": "2026-10-14T12:20:00Z", "actor_id": 10,
     "actor_login": "a", "repo_id": 1, "repo_name": "x/y"},
    # missing repo: kept and flagged, not dropped
    {"id": "4", "type": "PullRequestEvent", "action": "opened",
     "created_at": "2026-10-14T13:05:00Z", "actor_id": 12,
     "actor_login": "c", "repo_id": None, "repo_name": None},
    # rejected, counted: not a target action
    {"id": "5", "type": "IssuesEvent", "action": "labeled",
     "created_at": "2026-10-14T12:20:00Z", "actor_id": 10,
     "actor_login": "a", "repo_id": 1, "repo_name": "x/y"},
    # rejected, counted: unparseable timestamp
    {"id": "6", "type": "WatchEvent", "action": "started",
     "created_at": "not-a-time", "actor_id": 10,
     "actor_login": "a", "repo_id": 1, "repo_name": "x/y"},
    # rejected, counted: no actor
    {"id": "7", "type": "WatchEvent", "action": "started",
     "created_at": "2026-10-14T12:10:00Z", "actor_id": None,
     "actor_login": None, "repo_id": 1, "repo_name": "x/y"},
]


def test_schema():
    events, rejected = parse_records(RECORDS)
    assert [e["kind"] for e in events] == [
        "star", "fork", "issue_opened", "pr_opened"]
    assert events[0] == {
        "event_id": "1", "kind": "star",
        "created_at": datetime(2026, 10, 14, 12, 10, tzinfo=timezone.utc),
        "actor_id": 10, "actor_login": "a",
        "repo_id": 1, "repo_name": "x/y", "missing_repo": False}
    assert events[3]["repo_id"] is None and events[3]["missing_repo"] is True
    assert all(isinstance(e["actor_id"], int) for e in events)
    assert rejected == {
        "unknown_type_action": 1, "bad_created_at": 1,
        "missing_id_or_actor": 1}
    # activity keys arrive as strings from JSON; joins need int keys
    activity = parse_actor_activity({"10": 3, "11": 1, "12": 1})
    assert activity == {10: 3, 11: 1, 12: 1}
    assert [activity[e["actor_id"]] for e in events] == [3, 1, 3, 1]


if __name__ == "__main__":
    test_schema()
    print("schema tests passed")
