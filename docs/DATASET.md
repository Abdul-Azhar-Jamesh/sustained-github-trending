# Dataset

## Decision

We first try October 2026 GitHub events from OpenDigger's hourly archive at
`gharchive.open-digger.net`. If that proves really too hard or not doable, we
fall back to January 2025 GH Archive data from `data.gharchive.org` with the
same research question and method.

OpenDigger files use the GH Archive hourly name format, `YYYY-MM-DD-H.json.gz`
(hour in UTC), and each hour has a `.manifest.json` with the event count,
compressed size and SHA-256 checksum. The archive starts on 6 September 2026,
so it has no January 2025 files. We do not claim either archive is complete:
coverage depends on the public events available through GitHub's API.

## Sample checks (29 December 2026)

OpenDigger, streamed without storing raw files:

| Hour (UTC) | Events | Compressed | Notes |
| --- | ---: | ---: | --- |
| 2026-10-14 12:00 | 730,794 | 519,885,998 bytes | Manifest count and SHA-256 matched; 0 duplicate event IDs; 245,444 events (33.6%) had `created_at` outside the file hour |
| 2026-10-14 03:00 | 565,455 | 321,513,153 bytes | Only 367,067 events were created inside the hour |

Target events in the 12:00 sample: Watch (star) 23,615, Fork 5,533, Issues
opened 18,432, PullRequest opened 49,216. Actor fields were complete; repo
fields were missing in 16 events. Minimal filtered target records were about
8.5 MB gzip for that peak hour.

GH Archive comparison, same method:

| Hour (UTC) | Events | Compressed | Notes |
| --- | ---: | ---: | --- |
| 2025-01-15 12:00 | 270,553 | 120,295,429 bytes | 0 duplicates, 0 out-of-hour, no missing actor/repo fields |
| 2025-01-15 03:00 | 192,259 | 80,638,876 bytes | 0 duplicates, 0 out-of-hour, no missing actor/repo fields |

So 2026 raw data is roughly 10 GB/day, about four times the January 2025
samples, and OpenDigger buckets files by observed (arrival) time rather than
event `created_at`. Most late events are Push/Create/Delete, but stars and
forks also arrive late, so event-time cleaning is required, not optional.

## Cleaning rules for 2026

1. Verify each hour's manifest before use: event count, compressed bytes and
   SHA-256 must match the downloaded file.
2. Stream and filter hourly files; do not store all raw files locally.
   Aggregate actor activity while streaming.
3. De-duplicate by event ID across hours.
4. Bucket events by `created_at`, never by file hour.
5. Download a 7-day arrival buffer after the follow-up window so late events
   are captured before windows are closed.
6. Keep feature windows (first 48 hours) and label windows (follow-up)
   separate, so future data cannot leak into training.

## Fallback gate

We switch to January 2025 only with a measured reason, recorded before
switching, for example:

- Missing hours or late target events make the baseline/burst/follow-up
  windows unreliable.
- Streaming and filtering cannot finish the full span in the available time
  or storage.
- Filtered data is too large for the available cluster.

The gate is checked at the halfway review on 20 January 2027 and again before
the full run. Exact downloaded sizes and record counts are reported only after
they are measured.
