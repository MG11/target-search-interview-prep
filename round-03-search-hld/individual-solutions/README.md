# Round 3 answer index

Eight standalone search HLDs. Each one has a 60-minute route, all 15 numbered
sections, two diagrams, cross-cutting concerns, answered follow-ups and a
two-minute spoken close. None depends on another file to be understood; links
between answers are optional deep dives.

This index keeps two orderings apart:

- **Study priority** says what to prepare first for a search-HLD round. It is a
  judgement about expected value, not evidence.
- **Evidence chronology** says what was reported and when. For these eight
  topics there is no reported date asked, so chronology can't rank them.

## Study priority

Work top to bottom. The same order, with fundamentals and "ready when" criteria,
is the [priority checklist](../README.md#priority-checklist).

| # | Answer | Boundary that must never fail silently | Diagrams |
|---|---|---|---|
| 1 | [H01 Hybrid product search](H01-hybrid-product-search.md) | Eligibility applies in every retrieval branch, and an exact identifier never depends on ANN | [architecture](../diagrams/h01-hybrid-search-architecture.png), [sequence](../diagrams/h01-hybrid-search-sequence.png) |
| 2 | [H02 Filtered vector retrieval](H02-filtered-vector-retrieval.md) | A hard filter is never relaxed to fill a page; when bounded expansion runs out, the response underfills and says so | [architecture](../diagrams/h02-filtered-vector-architecture.png), [sequence](../diagrams/h02-filtered-vector-sequence.png) |
| 3 | [H03 Near-real-time indexing](H03-near-real-time-indexing.md) | An older event never overwrites a newer one within an authority, deletes dominate, and the sink write is durable before the offset commit | [architecture](../diagrams/h03-nrt-indexing-architecture.png), [sequence](../diagrams/h03-nrt-indexing-sequence.png) |
| 4 | [H04 Distributed serving](H04-distributed-serving.md) | One deadline for the whole request; a mandatory failure is an honest error, and a partial result is never cached as complete | [architecture](../diagrams/h04-distributed-serving-architecture.png), [sequence](../diagrams/h04-distributed-serving-sequence.png) |
| 5 | [H05 Zero-downtime migration](H05-zero-downtime-migration.md) | No request mixes generations or vector spaces, and the rollback target stays current until the rollback window closes | [architecture](../diagrams/h05-index-migration-architecture.png), [sequence](../diagrams/h05-index-migration-sequence.png) |
| 6 | [H06 Ranking feature store](H06-ranking-feature-store.md) | Training sees only values that existed and were available at the impression time; serving never blocks on a missing feature | [architecture](../diagrams/h06-feature-store-architecture.png), [sequence](../diagrams/h06-feature-store-sequence.png) |
| 7 | [H07 Autocomplete and trending](H07-autocomplete-trending.md) | A query below the privacy floor never appears, and a denylisted text leaves origin within 60 s and the edge cache on purge | [architecture](../diagrams/h07-autocomplete-trending-architecture.png), [sequence](../diagrams/h07-autocomplete-trending-sequence.png) |
| 8 | [H08 Relevance evaluation and experiments](H08-relevance-evaluation.md) | Every served ranking is logged with its assignment, and a sample-ratio mismatch invalidates the scorecard before anyone reads it | [architecture](../diagrams/h08-relevance-evaluation-architecture.png), [sequence](../diagrams/h08-relevance-evaluation-sequence.png) |

Editable SVGs and text companions for every diagram are in
[diagrams/text-diagrams.md](../diagrams/text-diagrams.md).

## Evidence chronology

**Sorting basis:** reported interview date or date asked, newest first. Groups
that have only publication dates are sorted newest first by publication date,
then come undated items and original practice. Publication and retrieval dates
are never used as dates asked. Full source rows are in the
[Round 3 ledger](../sources.md).

### Supported date asked, newest first

None. No inspected source gives a date asked for any Round 3 topic, and no
source reports any of the eight practice prompts.

### Adjacent round-3 reports: publication date only, newest first

None of these is a Lead Search report, and none of them is one of the eight
prompts. They shaped emphasis and follow-ups only. Prompts outside the eight
topics are deferred in [coverage](../coverage.md#source-dispositions).

| Published | Source | Reported content | Confidence | Effect on this round |
|---|---|---|---|---|
| 3 Apr 2026 | [R3-S03](../sources.md#adjacent-round-3-reports-publication-dates-only), [LeetCode 7768723](https://leetcode.com/discuss/post/7768723) | Senior R3: Google Drive–like HLD | Medium; adjacent | Framework timing only; prompt deferred |
| 2 May 2025 | [R3-S04](../sources.md#adjacent-round-3-reports-publication-dates-only), [interviewexperiences.in](https://interviewexperiences.in/experience/target/target-senior-software-engineer) | Senior R3: order-API design | Medium; adjacent | API-contract habit in section 6; prompt deferred |
| 14 Feb 2025 | [R3-S05](../sources.md#adjacent-round-3-reports-publication-dates-only), [LeetCode 6420594](https://leetcode.com/discuss/post/6420594/target-l5-bengaluru-offer-feb-13-by-anon-0au8/) | L5 Bengaluru R3: project architecture, Kafka scenarios, hobby projects. The candidate's own project resembled Top-K heavy hitters; it was not an assigned question | Medium; adjacent | Kafka follow-ups in [H03](H03-near-real-time-indexing.md); heavy-hitter mechanics in [H07](H07-autocomplete-trending.md); project-heavy fallback |
| 19 May 2024 | [R3-S06](../sources.md#adjacent-round-3-reports-publication-dates-only), [LeetCode 5176997](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/) | Senior Bengaluru R3: own project, then AdSense-like caching and resilience | Medium; adjacent | Cache-loss and resilience follow-ups in [H04](H04-distributed-serving.md); project-heavy fallback |

### Approximately dated or undated reports

| Date | Source | Reported content | Confidence | Effect on this round |
|---|---|---|---|---|
| Rough relative publication date only; interview date unknown | [R3-S07](../sources.md#undated-or-approximately-dated-reports), [Reddit r/LeetcodeDesi](https://www.reddit.com/r/LeetcodeDesi/comments/1y6soj4/sharing_all_my_interview_experiences_that_i_went/) | SDE2 R3: why consumer lag rises when event throughput increases | Low; different level | Lag and backpressure follow-up in [H03](H03-near-real-time-indexing.md) |

### Original practice: no date asked

All eight answers are ENGINEERING SYNTHESIS with **practice only** confidence.
They were chosen from your relayed recruiter guidance and the role
requirements ([R3-S01 and R3-S02](../sources.md#user-supplied-and-role-evidence)).
This group has no chronological order, so it's listed by stable ID.

| Answer | Date asked | Selection basis | Context or documentation used |
|---|---|---|---|
| [H01](H01-hybrid-product-search.md) | None (original practice) | R3-S01, R3-S02 (hybrid IR) | R3-S10, R3-S11, R3-S13 |
| [H02](H02-filtered-vector-retrieval.md) | None (original practice) | R3-S01, R3-S02 | R3-S10, R3-S12, R3-S13; engine docs R3-S14, R3-S15 |
| [H03](H03-near-real-time-indexing.md) | None (original practice) | R3-S01, R3-S02 (Kafka Streams, incremental correctness) | Adjacent R3-S05, R3-S07 |
| [H04](H04-distributed-serving.md) | None (original practice) | R3-S01, R3-S02 (multi-system serving, P0 leadership) | Adjacent R3-S06; context R3-S13 |
| [H05](H05-zero-downtime-migration.md) | None (original practice) | R3-S01, R3-S02 (minimal downtime) | Context R3-S13 |
| [H06](H06-ranking-feature-store.md) | None (original practice) | R3-S01, R3-S02 (ranking within tight deadlines) | Docs R3-S16 |
| [H07](H07-autocomplete-trending.md) | None (original practice) | R3-S01, R3-S02 (Kafka Streams, search serving) | Adjacent R3-S05 (mechanics only) |
| [H08](H08-relevance-evaluation.md) | None (original practice) | R3-S01, R3-S02 (hybrid IR quality) | None; R3-S17 was inaccessible and unused |

The source-to-answer matrix and deferred prompts are in
[coverage.md](../coverage.md).
