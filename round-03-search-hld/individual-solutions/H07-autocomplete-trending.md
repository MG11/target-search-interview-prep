# H07. Autocomplete and trending queries

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's Kafka Streams and search-serving requirements
> ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Adjacent evidence:** in one L5 Bengaluru report
>   ([R3-S05](../sources.md#adjacent-round-3-reports-publication-dates-only),
>   published 14 Feb 2025), the candidate's own project resembled a Top-K
>   heavy-hitters system. That was **not** an assigned question, so it only
>   supports practicing heavy-hitter mechanics.
> - **Dates:** no date asked (original practice).
> - **Supplemental knowledge:** Count-Min sketch and HyperLogLog error bounds
>   and Kafka Streams windowing are general engineering knowledge, not material
>   read for this round.
> - **Assumptions:** every number is an interview assumption.
> - **Related root answer:** [C09](../../questions/C09-top-k.md) is the batch
>   coding version of top-k frequent queries. This answer is the streaming,
>   windowed and privacy-aware system.

**Practice prompt:** as a shopper types into the product search box, suggest
up to 8 completions within 50 ms at the client, at 50,000 keystroke requests
per second at peak. Also show a "Trending now" module of rising queries per
region. Cover prefix serving, heavy hitters, event-time windows, skew, abuse
and privacy, and light personalization.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H03 Near-real-time indexing](H03-near-real-time-indexing.md) | Earlier answer | Keying, replay and late-event discipline, reused here for query-log counts |
| [C1 Postings lists and analyzers](../concepts.md#c1-postings-lists-and-analyzers) | Concept | Prefix options: a precomputed prefix table, edge n-grams or an FST |
| [C5 Facets and bitmaps](../concepts.md#c5-facets-and-bitmaps) | Concept | Count-Min and HyperLogLog for heavy hitters and distinct users |
| [C7 Kafka ordering, offsets and transactions](../concepts.md#c7-kafka-ordering-offsets-and-transactions) | Concept | Why key ordering turns a viral query into a hot partition |
| [C9 Resilience patterns](../concepts.md#c9-resilience-patterns) | Concept | Suggest is optional, so it degrades silently instead of failing search |
| [C09 Top-k frequent search queries](../../questions/C09-top-k.md) | Refresher | The exact top-k that the sketches approximate |
| [T04 Kafka Streams, joins, windows and late events](../../questions/T04-kafka-streams.md) | Refresher | Event-time windows and grace periods |
| [T05 Consumer lag during a sale](../../questions/T05-consumer-lag.md) | Refresher | Why a backlog builds during a spike, and how it drains |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
`count-min:` and `space-saving:` lines show this answer's sketch sizing and a
heavy-hitter table ([what each line shows](../../practice/README.md)).

**Self-check**

1. Does a Count-Min sketch overcount or undercount, and what bounds its error?
   ([C5](../concepts.md#c5-facets-and-bitmaps))
2. A backlog drains after an outage. Why must trending counts use event time,
   not arrival time? ([T04](../../questions/T04-kafka-streams.md))
3. Why does keying by normalized query create a hot partition during a viral
   search, and when do you split the key?
   ([C7](../concepts.md#c7-kafka-ordering-offsets-and-transactions))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Suggestion types, freshness, privacy floor, personalization scope |
| 5-12 | 2-4 | Requirements, keystroke QPS, prefix table and sketch sizing |
| 12-20 | 5-7 | Query normalization, candidate states, artifacts and tables |
| 20-35 | 8-10 | Daily build, trending stream, serving path and client contract |
| 35-48 | 11-13 | Skew, feedback loops, abuse, late events, failures |
| 48-55 | 14-15 | Recovery and alternatives such as an FST suggester |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption |
|---|---|---|
| Query completions or products? | Products need inventory and ranking; queries need a dictionary | Query completions plus up to 2 category chips |
| How fresh? | Batch or stream | Base suggestions daily; trending within about 5 minutes of a window closing |
| What is the privacy floor? | Rare queries can expose personal data | Suggest only queries issued by at least 50 distinct users in 30 days |
| Trending scope? | Regions and categories change state size | Per region and locale; categories later |
| Personalization? | It breaks shared caching | Light: the user's own recent searches and a category-affinity reorder |
| Typo tolerance? | Fuzzy prefix matching is costlier | Exact normalized prefixes now; fuzzy as an extension |
| Client behavior? | Debounce sets QPS | Debounce 100 ms; about 5 requests per submitted search |
| Is suggest mandatory? | It decides failure behavior | Optional: the search box works without it |

## 2. Functional requirements

1. Return up to 8 suggestions for a normalized prefix, locale and region.
2. Rank suggestions by recent popularity and search success.
3. Blend in trending queries that match the prefix.
4. Show a per-region "Trending now" list.
5. Show the user's own recent searches first when they match, and reorder by
   category affinity for signed-in users.
6. Never show a query below the privacy floor, containing personal data, or on
   the denylist.
7. Remove a newly denylisted suggestion everywhere within minutes.

## 3. Nonfunctional requirements and SLOs

| Area | Target (assumption) |
|---|---|
| Latency | Server p99 10 ms; client p99 50 ms on good networks |
| Throughput | 50,000 keystroke requests per second at peak |
| Availability | 99.9%; on failure the client hides suggestions |
| Freshness | Base daily; trending visible within 5 minutes of window close |
| Privacy | 30-day floor of 50 distinct users; a window floor of 110 estimated distinct users |
| Abuse | A bot farm can't make a query trend without real user diversity |
| Correctness | Event-time counts; a backlog drain never creates a fake spike |

## 4. Capacity estimates

| Quantity | Calculation | Result | Design consequence |
|---|---|---|---|
| Keystroke requests | 10,000 searches/s × 5 | 50,000/s peak | Edge cache first |
| Origin requests | 50,000 × 40% edge miss | 20,000/s | Small service |
| Origin CPU | 20,000 × 0.35 ms | 7 cores; 17.5 vCPU at 40% | 6 pods × 4 vCPU across 3 zones |
| Suggestible queries | Assumed after the 30-day floor | 2M | The dictionary |
| Distinct prefixes | Assumed, up to 20 characters, with sharing | 10M | Verified at build time |
| Prefix table | 10M × 120 B (top 10 IDs and scores, key, overhead) | 1.2 GB | Fits in every pod |
| String pool | 2M × 30 B | 60 MB | Shared by all prefixes |
| Artifact load | 1.3 GB at 200 MB/s | about 6.5 s | Fast restart and rollback |
| Pod memory | Two generations during a swap: 2 × 1.3 GB | 2.6 GB | 8 GB pods |
| Query log | 10,000 × 300 B peak; 4,000 × 86,400 × 300 B per day | 3 MB/s; 103.7 GB/day; about 3.1 TB for 30 days | Daily build input |
| Daily build input | 30 × 345.6M | about 10.4B events | One Spark job |
| Window events | 10,000/s × 600 s | 6M per 10 minutes (upper bound for one region) | Sketch sizing |
| Per-task events | 6M / 12 partitions | about 500,000 per window | Partitioning shrinks the sketch |
| Candidate table | At most 500,000 / 150 ≈ 3,333 true candidates per task; cap 5,000 × 1.6 KB (HLL plus text) | 8 MB per task per window | Bounded even under floods |

**Count-Min sizing.** A Count-Min sketch never undercounts. With probability at
least 1 − δ it overcounts by at most εN, where width w = ⌈e/ε⌉ and depth
d = ⌈ln(1/δ)⌉.

- Per task, choose ε = 0.0001 and δ = e⁻⁵ ≈ 0.67%: w = ⌈2.71828 / 0.0001⌉ =
  27,183 and d = 5.
- Memory: 27,183 × 5 × 4 B = 543,660 B, about 544 KB per open window per task.
- Error: εN = 0.0001 × 500,000 = 50 searches, which is small against the
  200-search trending threshold.
- Without partitioning, N = 6M, so the same ε would allow 600, larger than the
  threshold. Matching ±60 would need ε = 0.00001: w = 271,829 and about
  5.4 MB. Partitioning by query hash gets the accuracy for a tenth of the
  memory per task.

**Distinct users.** HyperLogLog with p = 11 uses 2,048 six-bit registers
(1,536 B), with a standard error of 1.04/√2048 ≈ 2.3%. The window floor of
110 is about 3σ above 100 (100 × 1.069 ≈ 107), so an estimate of 110 or more
almost certainly means at least 100 real users.

## 5. Entities, invariants and data model

**Entities:**

- **Search event:** `event_id`, `edge_ts` (server receive time), region,
  locale, `session_hash`, optional `user_hash`, `norm_query`, `query_hash`,
  `source` (typed or suggestion-click), result count, bot score.
- **Suggestion:** an ID, text, category chips, base score and the generation
  that produced it.
- **Prefix entry:** `(locale, prefix)` → the top 10 suggestion IDs and scores.
- **Trending candidate:** region, window end, query, count estimate, distinct
  users estimate, baseline, score and state.
- **Denylist rule:** exact text or pattern, reason, author and time.

**Normalization** (shared by collectors, the build and serving): Unicode NFKC,
lowercase, collapse whitespace, trim punctuation, keep digits. For example,
`"  Running   Shoes!"` becomes `"running shoes"`.

**Invariants:**

| ID | Invariant |
|---|---|
| A1 | A suggestion shown to anyone passed the privacy floor, the PII filters and the denylist; a user's own recent searches are shown only to that user |
| A2 | Counts are assigned by event time; reprocessing gives the same window counts |
| A3 | The sketch never undercounts; distinct users are counted only after admission (or from the window start for pre-admitted candidates), so the floor can delay a trending query but never expose a rare one |
| A4 | Every response is built from one generation and one trending version and records both; cached responses are tagged so a purge can remove a generation or a single suggestion |
| A5 | A denylisted text disappears from origin within 60 s and from the edge within the purge time |
| A6 | Searches that came from clicking a suggestion carry half weight, limiting self-reinforcement |

**Trending candidate states:**

```text
OBSERVED -> CANDIDATE (sketch estimate >= 150, or a candidate last window)
CANDIDATE -> ELIGIBLE (count >= 200, users >= 110, ratio >= 3, safe)
ELIGIBLE -> TRENDING (score >= 8)
TRENDING -> COOLING (score < 5 for one window) -> EXPIRED (second window)
any state -> BLOCKED (denylist or manual review)
```

The entry and exit thresholds differ (hysteresis), so a query near the
threshold doesn't flicker in and out.

## 6. API design and contracts

```text
GET /v1/suggest?q=run&locale=en-US&region=north&limit=8
Cache-Control: public, max-age=300
Surrogate-Key: gen-g311 s-8f1c s-02ab s-77d0 s-c4e9
```

The edge cache key is the URL: prefix, locale, region and limit. Each
suggestion ID is a hash of its normalized text, and the response lists one
surrogate key per suggestion. So a denylist purge removes exactly the cached
responses containing that text, and a rollback purges `gen-g311`.

```json
{
  "generation": "g311",
  "trending_version": "north-20261221T1040Z",
  "q": "run",
  "suggestions": [
    {"text": "running shoes", "type": "query", "match": [0, 3]},
    {"text": "running shoes women", "type": "query", "match": [0, 3]},
    {"text": "running vest", "type": "trending", "match": [0, 3]},
    {"text": "runner rug", "type": "query", "match": [0, 3]}
  ],
  "chips": [{"category": "Athletic shoes", "id": "c-221"}]
}
```

- **Personalized variant:** `GET /v1/suggest/personal?q=run` with the user's
  session. It returns `Cache-Control: private, max-age=60` and never enters the
  shared cache.
- **Trending:** `GET /v1/trending?region=north&locale=en-US` returns the top 10
  with the window end and age; cached 60 s.
- **Denylist (internal):** `POST /internal/suggest-denylist {pattern, type,
  reason}` takes effect in pods within 60 s and triggers an edge purge.
- **Client contract:**
  - Debounce for 100 ms and send a sequence number.
  - Abort the in-flight request when the prefix changes, and render only the
    newest sequence.
  - Merge the on-device recent searches locally.
  - Hide the dropdown after a 150 ms timeout.

## 7. Storage, schemas and indexes

| Data | Store | Layout |
|---|---|---|
| Search events | Kafka `search-events.v1` (3 days), then the lakehouse (30 days raw) | Lake partitioned by `DATE(edge_ts)`, clustered by `query_hash` |
| Suggestion artifact | Object storage, one immutable file per generation | Open-addressing hash from prefix to an offset; arrays of `(suggestion_id int32, score float32)`; string pool |
| Generation registry | Postgres | `generations(id, locale, built_at, input_range, checks JSONB, status)` |
| Trending state | Kafka Streams state stores with changelog topics | Per task and window: sketch rows plus a bounded candidate table |
| Trending output | Compacted topic `trending.v1` | Key `(region, locale)`; value: the top 50 with scores and window end |
| Baselines | Lakehouse table, loaded daily | `(region, locale, query_hash, hour_of_week)` → expected count per 10 minutes |
| Denylist | Postgres plus compacted topic `suggest-denylist.v1` | Exact strings and patterns |

**Daily build** (Spark):

1. Read 30 days of events, drop bot-scored and PII-matching events, and
   normalize.
2. Compute exact distinct users per query; keep those with 50 or more.
3. Score each query: popularity with a 7-day half-life, multiplied by search
   success (the share of searches that led to a click or cart). Exclude
   zero-result queries and apply A6 weighting.
4. Run the safety classifier and the denylist.
5. For every prefix up to 20 characters, keep the top 10 queries.
6. Write the artifact, then validate it (section 13) before publishing.

## 8. High-level architecture

![H07 autocomplete and trending architecture, left to right](../diagrams/h07-autocomplete-trending-architecture.png)

[Editable SVG](../diagrams/h07-autocomplete-trending-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h07-autocomplete-trending-architecture)

Three lanes, left to right:

1. **Event collection and trending (blue):** edge collectors stamp `edge_ts`,
   normalize, filter PII and bots, and pre-aggregate per query per second.
   Records go to Kafka keyed by `query_hash`. A Kafka Streams app computes
   10-minute event-time windows per region with a sketch, a candidate table
   and per-candidate HLLs. A scorer compares counts with baselines and
   publishes `trending.v1`.
2. **Daily build (amber):** the lakehouse log feeds the Spark build (privacy
   floor, scoring, safety, prefix top-10). A validator gates publication to
   object storage and the generation registry.
3. **Serving (green):** the client debounces and sends to the CDN edge cache,
   which holds global responses only. Suggest pods hold the prefix table,
   merge trending matches through a small trie of trending texts, apply the
   denylist and return. Personalized requests bypass the shared cache.

## 9. Component responsibilities

| Component | Responsibility | Key decision |
|---|---|---|
| Client | Debounce, sequence numbers, abort, local recent searches | Personal history stays on the device unless the user syncs it |
| Edge cache | Caches global responses by prefix, locale and region for 5 minutes | Never caches personalized responses |
| Suggest pod | Lookup, trending merge, denylist filter, optional affinity reorder | Entire table in memory; no remote calls on the hot path |
| Edge collector | `edge_ts`, normalization, PII and bot filters, per-second pre-aggregation | Bounds records per query and protects downstream |
| Trending stream | Event-time windows, sketch, candidates, HLLs | Exactly-once v2 for internal state and output |
| Scorer | Baseline comparison, floors, hysteresis, safety | Separates "popular" from "rising" |
| Daily build | Floor, scoring, safety, prefix top-10 | Reproducible from the input range |
| Validator | Golden prefixes, change ratio, denylist scan, size checks | Blocks bad generations |
| Denylist service | Rules, propagation, edge purge | Defense in depth at build and serve time |

## 10. Critical request sequence

![H07 keystroke and trending sequence, left to right](../diagrams/h07-autocomplete-trending-sequence.png)

[Editable SVG](../diagrams/h07-autocomplete-trending-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h07-autocomplete-trending-sequence)

**Sequence A: typing "run".**

1. The user types `r`, `ru`, `run` within 250 ms. Debouncing sends `ru`
   (sequence 2) and `run` (sequence 3); the client aborts `ru` when `run`
   starts.
2. The edge looks up `(run, en-US, north, 8)`. On a miss it forwards to a pod.
3. The pod reads `prefix["run"]`: running shoes 0.92, running shoes women
   0.81, runner rug 0.40 and others.
4. The trending trie finds `running vest` (score 48) under `run`, and the pod
   blends it in with a bounded boost.
5. The pod drops denylisted texts and returns 8 suggestions in about 1 ms of
   server time.
6. The client renders sequence 3 and ignores any late sequence 2 response.

**Sequence B: a query starts trending.**

| Query | Baseline per 10 min | Current count | Score (c − b)/√(b + 10) | Ratio c/(b + 10) | Result |
|---|---|---|---|---|---|
| air fryer liners | 40 | 520 | 480 / 7.07 = 67.9 | 10.4 | Trending |
| rain boots | 200 | 900 | 700 / 14.5 = 48.3 | 4.29 | Trending |
| socks | 3,000 | 3,400 | 400 / 54.9 = 7.3 | 1.13 | Popular but not rising |

For "rain boots":

1. Collectors pre-aggregate per second. Each record carries the count and a
   sparse HyperLogLog of the user hashes, keyed by the query hash.
2. The task adds each record's count to the sketch. At an estimate of 150 the
   query becomes a CANDIDATE: later records update its exact counter and HLL
   instead of the sketch.
3. The window [10:30, 10:40) closes when stream time passes 10:42 (2-minute
   grace).
4. The scorer sees count 900, about 610 estimated distinct users and ratio
   4.29, and the safety check passes. So the query becomes TRENDING and is
   published to `trending.v1`.
5. Pods apply the new trending version within a minute.

**Sequence C: the pipeline falls 30 minutes behind.** Events keep their
`edge_ts` windows, so the backlog drain doesn't create a spike. The trending
version's age passes 15 minutes, so pods hide the module and stop blending
trending items. Base suggestions keep serving.

**Watermarks and late events.** A watermark is the stream processor's claim
that no older events are still expected. Flink emits explicit watermarks; Kafka
Streams instead tracks stream time (the largest timestamp a task has seen) and
closes a window once stream time passes its end plus the grace period. Grace
trades latency for completeness: 2 minutes covers normal collector and
mobile-batch delays. Anything later is dropped from trending and counted as a
metric, but the daily build still includes it.

**Stage-2 processing per record** (Kafka Streams Processor API, sketched as
pseudo-code):

```text
on window open:
    pre-admit last window's candidates with zero counts and empty HLLs
on record(query_hash, text, count, users_hll, edge_second):
    window = floor(edge_second, 10 min)
    if window_end(window) + grace < stream_time: count_late(); return
    cand = candidates[window].get(query_hash)
    if cand: cand.count += count; cand.users.merge(users_hll); return
    sketch[window].add(query_hash, count)
    estimate = sketch[window].estimate(query_hash)
    if estimate >= 150: candidates[window].admit(query_hash, text, estimate)
on stream_time passing window_end + grace:
    emit candidates[window] with counts and HLL estimates; free the window
```

Moving admitted queries out of the sketch is the augmented-sketch idea: heavy
hitters get exact counters, so they stop adding error to everyone else's
estimates.

## 11. Scaling, partitioning, hot keys and regions

- **Serving hot keys:** short prefixes such as `s` and `a` are the hottest.
  The edge cache absorbs them, and every pod holds the whole table, so there's
  no hot partition at origin.
- **Stream skew:** a viral query can reach 50,000 searches per second.
  Per-second pre-aggregation at about 60 collectors bounds it to at most 60
  records per second for that key. Once admitted, its counts go to an exact
  counter rather than the sketch, so it doesn't inflate the estimates of other
  queries in its partition.
- **Quiet partitions:** stream time in Kafka Streams advances only when records
  arrive. A quiet partition could hold a window open, so collectors send a
  heartbeat record to every partition every 10 seconds.
- **Feedback-loop skew:** suggestion clicks inflate the counts of what's
  already suggested. A6's half weight, plus scoring on search success rather
  than raw counts, limits the effect.
- **Time and region skew:** baselines are per region and hour of week, so a
  normal Saturday morning peak isn't "trending".
- **Regions:** the base artifact is global per locale and published to both
  regions. Trending runs in each region on its own traffic. If a region fails,
  the survivor serves base suggestions for everyone and its own trending list.

## 12. Caching, queues, retries, backpressure and DLQs

| Mechanism | Design |
|---|---|
| Edge cache | Key is the URL: prefix, locale, region and limit; 300 s TTL; surrogate keys for the generation and every suggestion for precise purges |
| Pod memory | Double-buffered artifact swap after a checksum and smoke test; 25% of pods at a time |
| Client retries | None; the next keystroke is the retry |
| Origin backpressure | Bounded queue; reject quickly, because a late suggestion is useless |
| Stream backpressure | Kafka absorbs bursts; collectors drop bot traffic first |
| Late events | Stream time plus a 2-minute grace closes each window; later events are dropped from trending and counted, and the daily build still includes them |
| Malformed events | To a DLQ topic with the collector version |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Response |
|---|---|---|
| Offensive suggestion goes live | User report, classifier alarm | Denylist entry: pods drop it within 60 s; purge surrogate keys at the edge; add a regression test |
| Bad generation | Validator: golden prefixes (for example, `ip` must include `iphone`), at most 20% of top-10 lists changed, denylist scan, size limits | Block publication; repoint to the previous generation |
| Bot farm pushes a query | Distinct users and source diversity (ASNs, sessions) are low compared with the count | Floors on distinct users, not counts; per-session dedup at collectors; manual review for new strings in "Trending now" |
| Random-string flood | Collector distinct-rate alarm | The sketch's memory is fixed; the candidate table is bounded; strings below 150 never enter state |
| Stream task crash | Rebalance | Restore from changelogs; exactly-once v2 avoids double counts |
| Pipeline lag | Consumer lag ([T05](../../questions/T05-consumer-lag.md)) | Event time prevents fake spikes; hide trending after 15 minutes |
| Edge server clock wrong | `edge_ts` more than 5 minutes in the future | Reject the event; alert |
| Suggest pods down | Health checks | The client hides suggestions; search still works |

## 14. Replication, consistency, availability and recovery

- **Consistency:** suggestions are eventually consistent and pinned to a
  generation (A4). A pod serves one generation at a time; the edge keys on it.
- **Recovery:**
  - Artifacts are immutable, and the previous 7 are kept, so rollback is a
    pointer change plus a 6.5-second load.
  - Trending state restores from changelog topics.
  - If changelogs are lost, recompute from `search-events.v1`, which has
    3 days of retention.
- **RPO:** zero for suggestions (rebuildable from logs); a trending window
  can be recomputed while the topic retains it.
- **RTO:** pods restart in seconds; full trending recovery takes one window.
- **Availability:** suggest is optional; the client degrades silently.

## 15. Trade-offs, alternatives and future evolution

| Choice | Alternative | Why this choice |
|---|---|---|
| Precomputed prefix → top-10 map | FST or trie with top-K per node (as in Lucene and Elasticsearch completion suggesters) | O(1) lookups and simple swaps; an FST is several times smaller and handles fuzzy matching; switch if memory or typo support becomes the priority |
| Sketch plus admitted candidates | Exact counts for every key | Fixed memory under floods; exact state is fine at normal load but unbounded under attack |
| Count-Min plus candidate table | Space-Saving with m counters | Space-Saving guarantees items above N/m and is deterministic, but transiently stores every arriving string |
| Event-time windows | Processing-time windows | Correct under lag and replay |
| Distinct-user floors | Raw-count thresholds | Raw counts are easy to fake |
| Personalization on the client and a private endpoint | Personalized responses in the shared cache | Keeps caching effective and avoids leaking data between users |

**Evolution:** typo-tolerant prefixes with Levenshtein automata over an FST;
category- and store-aware suggestions; product entity suggestions with live
availability; learned suggestion ranking evaluated through
[H08](H08-relevance-evaluation.md).

## Cross-cutting concerns

- **Security and privacy:**
  - A1 and the floors decide what may ever appear.
  - PII detectors remove emails, phone numbers, order numbers and long digit
    runs, unless the text matches the product and model-number dictionary.
  - Sensitive categories are reviewed with privacy and legal teams.
  - Raw logs have restricted access and 30-day retention.
- **Abuse:** rate limits per IP and session at the edge; bot scores; distinct
  users and diversity floors; manual review for brand-new strings in the
  public module.
- **Idempotency:** `event_id` dedup at collectors; exactly-once v2 in the
  stream; versioned outputs.
- **Observability:**
  - Suggestion CTR and keystrokes saved.
  - The zero-result rate of suggested queries.
  - p99 latency and edge hit rate.
  - Trending age, late-event rate, sketch error audits (exact recount of a
    sample) and denylist propagation time.
- **Testing:**
  - Property tests that the sketch never undercounts.
  - Window tests with late and out-of-order events.
  - Golden-prefix tests.
  - A load test at 50,000 requests per second.
  - Chaos tests that kill stream tasks.
  - A red-team list of abusive queries.
- **Cost drivers:** edge traffic, the daily build and 6 small pods.

## Interviewer follow-ups

1. **Why not use the Elasticsearch completion suggester?** It's a good start
   and FST-based. I'd still need the privacy floor, scoring and trending
   outside it. At 50,000 requests per second with an edge cache, a simple
   in-memory map is cheaper to operate and to reason about.
2. **How do new products, like a new console name, appear quickly?** They pass
   the window floors and become trending candidates within one window, and
   they're blended into matching prefixes. The next daily build adds them to
   the base dictionary if they pass the 30-day floor.
3. **How do you stop a bot from making a query trend?** Count distinct users,
   not searches, with per-session dedup and source-diversity checks, and
   require manual approval for brand-new strings in the public module.
4. **Why event time? What if the pipeline is 30 minutes behind?** Processing
   time would put 30 minutes of backlog into one window and fake a spike.
   Event time keeps counts correct; the UI hides stale trending.
5. **How do you personalize without breaking caching?** Recent searches merge
   on the device; the affinity reorder runs on a private endpoint. Shared
   caches only ever hold global responses.
6. **What's the difference between heavy hitters and trending?** Heavy hitters
   are the most frequent; trending compares the current window with a
   baseline. "Socks" is a heavy hitter; "rain boots" during a storm is
   trending.
7. **How do you choose the sketch size?** From the error you can tolerate
   relative to the threshold: w = ⌈e/ε⌉, d = ⌈ln(1/δ)⌉. Partitioning reduces
   N per task, and moving admitted heavy hitters to exact counters keeps it
   small, so ε can be larger.
8. **How do you measure success?** Suggestion acceptance, keystrokes saved,
   searches per session and the success rate of suggested queries, evaluated
   with experiments in [H08](H08-relevance-evaluation.md).

## Two-minute spoken close

> "I split autocomplete into a daily, privacy-safe dictionary and a fast
> trending layer. The daily build keeps only queries issued by at least 50
> distinct users in 30 days, removes personal data and blocked text, scores by
> recency and success, and precomputes the top 10 for every prefix. That's
> about 1.2 GB, so every pod holds it in memory, and the edge caches global
> responses for 5 minutes, tagged so we can purge one bad suggestion.
>
> Trending uses event-time, 10-minute windows in Kafka Streams. Collectors
> pre-aggregate each query per second, so a viral query can't overload a
> partition. Each task keeps a 544 KB Count-Min sketch, accurate to about 50
> searches, and admits a query to a candidate table only above 150. From then
> on it counts that query exactly and tracks distinct users with HyperLogLog,
> so the floor can delay a trending query but never expose a rare one. A query
> trends when its count beats its baseline with enough distinct users, with
> hysteresis to avoid flicker.
>
> Personalization stays on the device or a private endpoint, never in shared
> caches. A denylist removes bad text within a minute, and if any part fails,
> the client just hides suggestions; search still works."
