# Event schema

One normalized record per kept target event, parsed by `src/schema.py`
from the records `src/stream_filter.py` returns. No second download, and
no raw payload is stored.

| Field | Type | Rule |
|---|---|---|
| `event_id` | string | Raw GitHub event id, kept as a string |
| `kind` | string | `star`, `fork`, `issue_opened` or `pr_opened`, mapped from the raw type and action |
| `created_at` | timestamp (UTC) | Parsed from the event time, never the file hour |
| `actor_id` | int | Join key; always an int, here and in the activity counts |
| `actor_login` | string or null | Display only, never a join key |
| `repo_id` | int or null | Join key; null only when the raw event had no repo |
| `repo_name` | string or null | Display only, never a join key |
| `missing_repo` | bool | True when `repo_id` is null, so cleaning can count or drop these openly |

Logins and repo names can be renamed, so joins use `actor_id` and
`repo_id` only.

Records that cannot be parsed are rejected with a counted reason
(`unknown_type_action`, `bad_created_at` or `missing_id_or_actor`), never
kept silently. Events with no repo are kept and flagged: the Day 3 sample
hour had 16 of them, and dropping them here would hide them from cleaning
and make the counts disagree with Day 3.

## Actor activity

The counts `stream_filter` builds while streaming, one row per actor:
`actor_id` int, `total_events` int, covering every event type, not just
targets. After a JSON round trip the keys are strings, so
`parse_actor_activity` converts them back to int; without that, the
low-activity and star-only joins would silently miss.
