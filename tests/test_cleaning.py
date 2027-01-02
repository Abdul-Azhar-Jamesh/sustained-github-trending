import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cleaning import bucket_by_date, clean_events
from schema import parse_records

# Records as stream_filter returns them, across two file hours: event 2
# arrives again in the second hour, event 4 has no repo, and event 5 was
# created the day before the hour it arrived in.
RECORDS = [
    {"id": "1", "type": "WatchEvent", "action": "started",
     "created_at": "2026-10-14T12:10:00Z", "actor_id": 10,
     "actor_login": "a", "repo_id": 1, "repo_name": "x/y"},
    {"id": "2", "type": "ForkEvent", "action": None,
     "created_at": "2026-10-14T12:20:00Z", "actor_id": 11,
     "actor_login": "b", "repo_id": 1, "repo_name": "x/y"},
    {"id": "3", "type": "IssuesEvent", "action": "opened",
     "created_at": "2026-10-14T12:30:00Z", "actor_id": 10,
     "actor_login": "a", "repo_id": 2, "repo_name": "x/z"},
    # missing repo: dropped in cleaning, but counted
    {"id": "4", "type": "PullRequestEvent", "action": "opened",
     "created_at": "2026-10-14T12:40:00Z", "actor_id": 12,
     "actor_login": "c", "repo_id": None, "repo_name": None},
    # created 13 Oct, arrived in a 14 Oct file hour (observed-time bucketing)
    {"id": "5", "type": "WatchEvent", "action": "started",
     "created_at": "2026-10-13T23:50:00Z", "actor_id": 13,
     "actor_login": "d", "repo_id": 1, "repo_name": "x/y"},
    # duplicate of event 2 from the next file hour: first occurrence kept
    {"id": "2", "type": "ForkEvent", "action": None,
     "created_at": "2026-10-14T12:20:00Z", "actor_id": 11,
     "actor_login": "b", "repo_id": 1, "repo_name": "x/y"},
]


def test_cleaning():
    events, rejected = parse_records(RECORDS)
    assert not rejected
    cleaned, counts = clean_events(events)
    # sorted by created_at, so the late-arriving event comes first
    assert [e["event_id"] for e in cleaned] == ["5", "1", "2", "3"]
    assert counts == {
        "events_in": 6, "duplicates_dropped": 1,
        "missing_repo_dropped": 1, "events_out": 4}
    assert counts["events_in"] == (
        counts["events_out"] + counts["duplicates_dropped"]
        + counts["missing_repo_dropped"])
    # bucketed by created_at date, never by file hour
    buckets = bucket_by_date(cleaned)
    assert [e["event_id"] for e in buckets[date(2026, 10, 13)]] == ["5"]
    assert [e["event_id"] for e in buckets[date(2026, 10, 14)]] == ["1", "2", "3"]
    # empty input stays empty, with zero counts
    assert clean_events([]) == ([], {
        "events_in": 0, "duplicates_dropped": 0,
        "missing_repo_dropped": 0, "events_out": 0})


if __name__ == "__main__":
    test_cleaning()
    print("cleaning tests passed")
