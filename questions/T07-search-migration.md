# T07. How do you migrate SQL search to Elasticsearch without downtime?

**Role-based synthesis, S01.** The plan below is not a claim about the candidate's historical implementation.

## 1. Definition

A search migration changes the derived read projection while preserving authoritative writes, correctness and a rollback path.

## 2. How it works

First prove the access-pattern bottleneck with query plans and representative latency/quality measurements. Select mappings/analyzers and define ID, source version, delete/restriction and freshness contracts.

Capture committed mutations through outbox/CDC with a proven snapshot/change boundary. Backfill a new generation and replay/live-apply changes using the same atomic source-version guard. Retain deletion protection; a later old snapshot must not resurrect a live delete.

Validate counts, sampled IDs/versions/hashes, deletes, source-to-visible lag, ranking/filter semantics and load. Shadow queries must respect privacy and avoid extra writes. Canary cohorts, then atomically switch routing/alias. Keep the old serving path current throughout the rollback window.

## 3. Why it is needed

“Copy rows then switch” loses or reorders changes during the copy. A rollback to a stale old generation is also unsafe. The source, CDC/backfill and serving teams need explicit ownership and compatibility contracts.

## 4. Example

Snapshot contains product version 5; live version 6 deletes it before snapshot application. The versioned tombstone 6 rejects update 5. A catalog source outage prevents catch-up; delay activation rather than accepting a guessed completeness threshold.

## 5. Trade-offs

Dual generations require extra storage/ingest capacity. A broader query model may change ranking and pagination; correctness comparison is not merely matching result order byte-for-byte. Agree semantic tolerances and hard invariants separately.

## 6. Alternatives

Tune SQL indexes/query shape if sufficient; add relational full-text search; migrate gradually by query cohort. Avoid unnecessary engine changes when measurements do not justify complexity.

## 7. Interview answer

“I would make migration a controlled projection rollout: capture all committed changes, backfill and catch up with version/delete guards, shadow correctness and load, canary, then switch atomically. I retain a current rollback path and measure both search quality and freshness.”

**Follow-ups:** How measure a claimed improvement? Same workload, baseline and percentile, comparable infra/data, observation window and guardrails. Reindex mapping changes? New generation, not blind in-place reinterpretation. Unknown source ordering? Resolve it before promising safe live migration.
