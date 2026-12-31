import gzip
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from stream_filter import stream_filter

EVENTS = [
    # star, in hour
    {"id": "1", "type": "WatchEvent", "payload": {"action": "started"},
     "created_at": "2026-10-14T12:10:00Z",
     "actor": {"id": 10, "login": "a"}, "repo": {"id": 1, "name": "x/y"}},
    # duplicate star id: dropped, but actor activity still counts
    {"id": "1", "type": "WatchEvent", "payload": {"action": "started"},
     "created_at": "2026-10-14T12:11:00Z",
     "actor": {"id": 10, "login": "a"}, "repo": {"id": 1, "name": "x/y"}},
    # fork created before the file hour: kept, bucketed early
    {"id": "2", "type": "ForkEvent", "payload": {},
     "created_at": "2026-10-14T09:00:00Z",
     "actor": {"id": 11, "login": "b"}, "repo": {"id": 1, "name": "x/y"}},
    # issue labeled: not a target, but counts toward actor activity
    {"id": "3", "type": "IssuesEvent", "payload": {"action": "labeled"},
     "created_at": "2026-10-14T12:20:00Z",
     "actor": {"id": 10, "login": "a"}, "repo": {"id": 1, "name": "x/y"}},
    # PR opened after the hour: kept, bucketed late; repo missing
    {"id": "4", "type": "PullRequestEvent", "payload": {"action": "opened"},
     "created_at": "2026-10-14T13:05:00Z",
     "actor": {"id": 12, "login": "c"}, "repo": {}},
    # push by a fourth actor: activity only
    {"id": "5", "type": "PushEvent", "payload": {},
     "created_at": "2026-10-14T12:30:00Z",
     "actor": {"id": 13, "login": "d"}, "repo": {"id": 2, "name": "x/z"}},
]


def test_stream_filter():
    raw = "\n".join(json.dumps(e) for e in EVENTS).encode()
    kept, stats = stream_filter(io.BytesIO(gzip.compress(raw)), "2026-10-14-12")
    assert [k["id"] for k in kept] == ["1", "2", "4"]
    assert stats["total_events"] == 6
    assert stats["kept_by_type"] == {
        "WatchEvent": 1, "ForkEvent": 1, "PullRequestEvent": 1}
    assert stats["duplicate_target_ids"] == 1
    assert stats["missing_repo"] == 1
    assert stats["target_lag"] == {"in_hour": 1, "early": 1, "late": 1}
    # actor 10 acted 3 times across all types, not just target events
    assert stats["actor_activity"] == {"10": 3, "11": 1, "12": 1, "13": 1}
    assert stats["distinct_actors"] == 4


if __name__ == "__main__":
    test_stream_filter()
    print("stream filter tests passed")
