"""Clean parsed events: de-duplicate, drop missing-repo, bucket by event time.

Input is the parsed events schema.py returns, so there is no new download.
OpenDigger files are bucketed by observed (arrival) time, and the same event
can arrive in more than one hourly file, so de-duplication is by event_id
across hours, keeping the first occurrence. Bucketing uses created_at
(event time), never the file hour an event arrived in.

Events with no repo are dropped here, because the burst and funnel features
are per repository and an event with no repo cannot be assigned to one. They
are counted in the report, not hidden: in the Day 3 sample hour they were
16 of 96,796 kept events. The counts reconcile exactly, so
events_in = events_out + duplicates_dropped + missing_repo_dropped.
"""


def clean_events(events):
    """Return (cleaned_events, counts) for parsed events from schema.py.

    Cleaned events keep their schema fields unchanged and are sorted by
    created_at, so each event sits under its event time, not its file hour.
    """
    seen_ids = set()
    cleaned = []
    duplicates = missing_repo = 0
    for event in events:
        if event["event_id"] in seen_ids:
            duplicates += 1
            continue
        seen_ids.add(event["event_id"])
        if event["missing_repo"]:
            missing_repo += 1
            continue
        cleaned.append(event)
    cleaned.sort(key=lambda event: event["created_at"])
    counts = {
        "events_in": len(events),
        "duplicates_dropped": duplicates,
        "missing_repo_dropped": missing_repo,
        "events_out": len(cleaned),
    }
    return cleaned, counts


def bucket_by_date(events):
    """Group cleaned events by the UTC date of created_at.

    This is the partition the Parquet writer uses next; an event that
    arrived in a later file hour still lands on its own event date.
    """
    buckets = {}
    for event in events:
        buckets.setdefault(event["created_at"].date(), []).append(event)
    return buckets
