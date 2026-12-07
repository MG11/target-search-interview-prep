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

### Design walkthrough

![Snapshot and CDC migration, verified cutover and current rollback](../diagrams/search-migration-detailed.png)

[Editable diagram](../diagrams/search-migration-detailed.svg).

**Mental model: replace a shop's directory while the shop keeps changing products.** Copying yesterday's directory is not enough; you also need every relevant change made during and after the copy.

The first lane builds the new projection. Establish a source-supported consistent snapshot and corresponding CDC boundary B. Preserve changes after B while copying rows. The new index's snapshot writer and live consumer both apply authority-defined versions atomically. They can race safely for full-state events because older versions cannot replace newer ones.

The second lane verifies and activates. Replay/catch up to a measured boundary, reconcile source IDs/versions/deletes and run query/quality/load comparisons. Shadow reads sample real queries under permitted privacy/capacity limits. Canary a small cohort with hard correctness and latency rollback gates. Atomically change routing or the search alias only when the candidate is verified.

The third lane preserves recovery. Keep the prior serving path current with source changes throughout the rollback window. Existing compatible point-in-time cursors may finish on the old generation until expiry. If the new path regresses, route back to the maintained old path, then investigate. Retire old resources only after rollback, cursor and replay obligations end.

**Race example:** snapshot at B contains product version 5. Before that row is written, CDC applies delete version 6 to the new index. The snapshot's version 5 is rejected by the retained version-6 tombstone. A naive "copy all rows" job without this guard recreates the product.

A source outage or retention gap interrupts the proof that all concurrent changes were captured. Pause activation and repair the capture boundary; a high percentage of copied rows is not a substitute for this proof.

**SQL-to-engine distinction:** if SQL remains authoritative, it does not need a separate application best-effort dual-write. Every committed mutation still reaches the new search projection through outbox/CDC. If rolling back to a prior derived search index rather than SQL itself, that old index needs continued ingestion too.

**Compare semantics, not just bytes:** a new relevance engine may intentionally reorder results. Separate hard invariants (market/permission/deletion, required filters, valid pagination) from acceptable ranking changes. Evaluate labeled query cohorts and consistent workload percentiles, not one favorable query.

**Capacity intuition:** a 125 GB primary lexical index with one replica is about 250 GB before other overhead. Keeping old and new equivalents needs about 500 GB, plus vectors, ingest buffers, snapshots and recovery reserve. Backfill competes for source/sink I/O; rate-limit it to preserve live freshness.

**Check the design:** concurrent update/delete survives snapshot races; CDC boundary is demonstrated; new generation is query-visible and relevant, not just populated; rollback is current; no cursor silently changes interpretation; old generation is retired deliberately.

Snapshot contains product version 5; live version 6 deletes it before snapshot application. The versioned tombstone 6 rejects update 5. A catalog source outage prevents catch-up; delay activation rather than accepting a guessed completeness threshold.

## 5. Trade-offs

Dual generations require extra storage/ingest capacity. A broader query model may change ranking and pagination; correctness comparison is not merely matching result order byte-for-byte. Agree semantic tolerances and hard invariants separately.

## 6. Alternatives

Tune SQL indexes/query shape if sufficient; add relational full-text search; migrate gradually by query cohort. Avoid unnecessary engine changes when measurements do not justify complexity.

## 7. Interview answer

“I would make migration a controlled projection rollout: capture all committed changes, backfill and catch up with version/delete guards, shadow correctness and load, canary, then switch atomically. I retain a current rollback path and measure both search quality and freshness.”

**Follow-ups:** How measure a claimed improvement? Same workload, baseline and percentile, comparable infra/data, observation window and guardrails. Reindex mapping changes? New generation, not blind in-place reinterpretation. Unknown source ordering? Resolve it before promising safe live migration.
