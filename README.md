# From Stars to Staying Power

Predicting sustained GitHub trending with an attention-to-contribution funnel.

Group D15 project for 22AIE312 Big Data Analytics.

Team: Abdul Azhar Jamesh, B S V Vinayak, Deepak Prabhu and Pranesh M.

## Research question

When a repository suddenly trends, does early attention convert into contribution, and can first-48-hour conversion predict sustained interest better than stars alone?

## Approach

We first try October 2026 GitHub events from OpenDigger's hourly archive at `gharchive.open-digger.net`, in rolling windows:

- 14-day baseline
- 7-day burst, with features from the first 48 hours
- 10-day follow-up for sustained interest

For each suddenly growing repository, we measure the funnel from stars to forks, issues and pull requests. The features include forks and issue/PR actors per star, stargazers who later contribute, and distinct or repeat actors.

We also add two simple suspicion features: low-activity stargazer share and star-only stargazer share. These are risk signals, not proof that stars are fake.

Spark MLlib will compare three feature sets:

1. Stars only
2. Stars + conversion
3. Stars + conversion + suspicion

The model trains on an earlier burst cohort and tests on a later one. We report precision@20 and PR-AUC. Sustained interest is a proxy based on later forks, issues and pull requests from active accounts.

## Tools

- HDFS and MapReduce for storage and a baseline count
- Spark DataFrames and Spark SQL for cleaning and feature building
- Spark MLlib for the ablation study
- MongoDB for staying-power rankings

## Status

Day 1, 29 December 2026: repository, README and build plan created. No results are claimed yet.

Sample checks on 29 December 2026 found that OpenDigger files are bucketed by observed time, not event `created_at`, and raw data is roughly 10 GB/day. So the pipeline streams and filters hourly files, verifies each manifest, de-duplicates by event ID, buckets by `created_at`, and downloads a 7-day arrival buffer after the follow-up window. Raw files are not stored locally.

If the 2026 pipeline proves too hard or not doable at the halfway gate, we fall back to January 2025 GH Archive data, which sample checks found cleaner and about four times smaller. The research question and method stay the same either way.

The first half of the project is planned by 20 January 2027: the data pipeline, burst detection, funnel and suspicion features, and sustained-interest labels working on a sample, plus a clear 2026-vs-2025 feasibility decision. The full run, final ML results, scaling comparison and dashboard come after that.

See [docs/PLAN.md](docs/PLAN.md) for the daily build plan.
