"""Stream one OpenDigger hour and keep only funnel target events.

Target events are stars (WatchEvent started), forks, opened issues and
opened pull requests. Every actor's total activity across all event types is
counted while streaming, because the later low-activity and star-only
stargazer shares need each stargazer's overall activity, which a target-only
filter would throw away. Raw events are never stored; kept records carry
minimal fields only. Event-time checks bucket by created_at, never by file
hour, because OpenDigger files are bucketed by observed (arrival) time.
"""

import gzip
import hashlib
import json
import urllib.request
import zlib
from collections import Counter
from datetime import datetime, timedelta, timezone

from manifest import data_url, fetch_manifest

# type -> payload actions to keep (None = keep all actions of that type)
TARGETS = {
    "WatchEvent": {"started"},  # a star
    "ForkEvent": None,  # forks carry no action
    "IssuesEvent": {"opened"},
    "PullRequestEvent": {"opened"},
}


def _hour_start(hour):
    date, h = hour.rsplit("-", 1)
    return datetime.strptime(date, "%Y-%m-%d").replace(
        hour=int(h), tzinfo=timezone.utc
    )


class _Filter:
    def __init__(self, hour):
        self.start = _hour_start(hour)
        self.end = self.start + timedelta(hours=1)
        self.kept = []
        self.seen_ids = set()
        self.actor_activity = Counter()
        self.lag = Counter()
        self.total = self.duplicates = 0
        self.missing_actor = self.missing_repo = 0

    def add(self, event):
        self.total += 1
        actor = event.get("actor") or {}
        if actor.get("id") is not None:
            self.actor_activity[str(actor["id"])] += 1
        else:
            self.missing_actor += 1
        repo = event.get("repo") or {}
        if not repo.get("id"):
            self.missing_repo += 1

        if event.get("type") not in TARGETS:
            return
        actions = TARGETS[event["type"]]
        action = (event.get("payload") or {}).get("action")
        if actions is not None and action not in actions:
            return
        if event["id"] in self.seen_ids:
            self.duplicates += 1
            return
        self.seen_ids.add(event["id"])

        created = datetime.strptime(
            event["created_at"], "%Y-%m-%dT%H:%M:%SZ"
        ).replace(tzinfo=timezone.utc)
        self.lag[
            "in_hour" if self.start <= created < self.end
            else "early" if created < self.start else "late"
        ] += 1
        self.kept.append({
            "id": event["id"],
            "type": event["type"],
            "action": action,
            "created_at": event["created_at"],
            "actor_id": actor.get("id"),
            "actor_login": actor.get("login"),
            "repo_id": repo.get("id"),
            "repo_name": repo.get("name"),
        })

    def stats(self, hour):
        return {
            "hour": hour,
            "total_events": self.total,
            "kept_target_events": len(self.kept),
            "kept_by_type": dict(Counter(k["type"] for k in self.kept)),
            "duplicate_target_ids": self.duplicates,
            "missing_actor": self.missing_actor,
            "missing_repo": self.missing_repo,
            "target_lag": dict(self.lag),
            "distinct_actors": len(self.actor_activity),
            "actor_activity": dict(self.actor_activity),
        }


def stream_filter(fileobj, hour):
    """Return (kept_records, stats) for one gzipped hourly file object."""
    result = _Filter(hour)
    with gzip.open(fileobj, "rt", encoding="utf-8") as lines:
        for line in lines:
            if line.strip():
                result.add(json.loads(line))
    return result.kept, result.stats(hour)


def stream_hour(hour, timeout=120):
    """Download one hour, verify its manifest, return (kept, stats).

    The compressed stream is hashed and counted as it arrives, then
    decompressed incrementally, so the raw file is never stored.
    """
    manifest = fetch_manifest(hour)
    result = _Filter(hour)
    digest = hashlib.sha256()
    compressed_bytes = 0
    decompressor = zlib.decompressobj(31)  # gzip wrapper
    pending = b""
    request = urllib.request.Request(
        data_url(hour), headers={"User-Agent": "sustained-github-trending"}
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            compressed_bytes += len(chunk)
            pending += decompressor.decompress(chunk)
            *lines, pending = pending.split(b"\n")
            for line in lines:
                if line.strip():
                    result.add(json.loads(line))
    pending += decompressor.flush()
    if pending.strip():
        result.add(json.loads(pending))

    stats = result.stats(hour)
    stats["manifest"] = {
        "event_count_match": result.total == manifest["event_count"],
        "compressed_bytes_match": compressed_bytes == manifest["compressed_bytes"],
        "sha256_match": digest.hexdigest() == manifest["sha256"],
    }
    if not all(stats["manifest"].values()):
        raise ValueError(f"manifest mismatch for {hour}: {stats['manifest']}")
    return result.kept, stats


if __name__ == "__main__":
    import sys

    hour = sys.argv[1] if len(sys.argv) > 1 else "2026-10-14-12"
    _, summary = stream_hour(hour)
    summary.pop("actor_activity")  # per-actor counts are for the pipeline
    print(json.dumps(summary, indent=2, sort_keys=True))
