# Daily build plan

One small part is committed each day. Before each day's work, open questions for that part are asked and answered. No design choice is assumed silently.

## First half: 29 December 2026 to 20 January 2027

Goal for this half: the data pipeline, burst detection, funnel and suspicion features, and sustained-interest labels working end to end on a sample.

- [x] 29 Dec: Day 1 repository, README and plan
- [x] 30 Dec: OpenDigger dataset notes, manifest check and fallback gate
- [x] 31 Dec: Sample-hour streaming filter and event-time checks
- [x] 1 Jan: Event schema and sample parser
- [ ] 2 Jan: Cleaning and de-duplication job
- [ ] 3 Jan: Parquet writer partitioned by date
- [ ] 4 Jan: Baseline and burst star counts by repository
- [ ] 5 Jan: Burst candidate rule and checks
- [ ] 6 Jan: First-48-hour funnel counts
- [ ] 7 Jan: Distinct and repeat actor features
- [ ] 8 Jan: Stargazer-to-contributor conversion
- [ ] 9 Jan: Low-activity stargazer share
- [ ] 10 Jan: Star-only stargazer share
- [ ] 11 Jan: Sustained-interest label from the follow-up window
- [ ] 12 Jan: Cohort builder, temporal split and leakage checks
- [ ] 13 Jan: Feature table assembly
- [ ] 14 Jan: MLlib stars-only baseline skeleton
- [ ] 15 Jan: MLlib conversion and suspicion ablation skeleton
- [ ] 16 Jan: Precision@20 and PR-AUC evaluation
- [ ] 17 Jan: MapReduce baseline event count
- [ ] 18 Jan: Scaling harness for sample sizes
- [ ] 19 Jan: MongoDB result schema and sample export
- [ ] 20 Jan: Halfway review, 2026 feasibility gate, cleanup and README update

## Second half: after 20 January 2027

- Full October 2026 OpenDigger run if the feasibility gate passes; otherwise full January 2025 GH Archive fallback run
- Final ablation results and error checks
- MapReduce vs Spark scaling comparison
- Staying-power dashboard
- Project report and final presentation

## Guardrails

- Feature windows and label windows stay separate.
- Low activity means low activity inside the data window, not proof of a new or fake account.
- Forks are a weak contribution signal and do not prove contribution.
- Sustained interest is reported as a proxy, not as proven real interest.
- Exact downloaded size and record count are reported after download, not estimated as final values.
- OpenDigger files are bucketed by observed time. Bucket events by `created_at`, de-duplicate by event ID, and include a 7-day arrival buffer after follow-up.
- Fall back to January 2025 only if 2026 is really too hard or not doable: for example, missing hours or late target events make windows unreliable, streaming/filtering cannot finish the full span in available time/storage, or filtered data is too large for the available cluster. Record the measured reason before switching.
