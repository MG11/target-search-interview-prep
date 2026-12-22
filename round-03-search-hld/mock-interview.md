# Round 3 mock interview: search HLD

> **Format:** assumed 60-minute practice, **not** a confirmed format. Your
> recruiter said only that Round 3 will be "mostly high level design around
> search" ([R3-S01](sources.md#user-supplied-and-role-evidence)). The duration,
> interviewer, tool and prompt are unknown. This is an offline script with
> links to model answers. It doesn't predict the real prompt, and it doesn't
> need you to answer here.

## How to run it

1. **Pick one route per session.** Run the primary route first. In later
   sessions run one branch each. Don't cram several designs into one hour.
2. **Keep the answers closed.** Open the linked model answer only in the
   debrief.
3. **Work on a blank canvas, left to right.** Speak aloud and keep the seven
   time boxes from the [framework](framework.md#time-boxes).
4. **Let the interviewer inject probes.** A partner, or your own timer, reads
   each probe at its listed minute, wherever you are in the design.
5. **Score, then repair.** Fix any red flag first, then re-run the weakest box
   within 24 hours.

## Primary route: hybrid product search

**Interviewer opening:** "Design product search for a large retailer. Shoppers
type exact item numbers and natural-language queries. Results must respect
eligibility and support facets, sorting and pagination."

| Minutes | Interviewer prompt | Candidate checkpoint | Model answer |
|---|---|---|---|
| 0-5 | "What would you like to know?" | Asks about query mix, identifier formats, who owns eligibility, scale and freshness. Names the boundary: an ineligible item is never shown | [H01 §1](individual-solutions/H01-hybrid-product-search.md#1-clarifying-questions) |
| 5-12 | "Assume 10M variants and 10k peak QPS. How big is this?" | Splits the 200 ms budget; works out 10M × 768 × 4 B = 30.72 GB of raw vectors and what it means for shards and replicas; labels every number as an assumption | [H01 §3–§4](individual-solutions/H01-hybrid-product-search.md#4-capacity-estimates) |
| 12-20 | "Show me the API and the index mapping." | Filter AST, cursor, and `mode` and `coverage` in the response; analyzer multi-fields, an exact identifier field, doc values, a vector field | [H01 §5–§7](individual-solutions/H01-hybrid-product-search.md#6-api-design-and-contracts) |
| 20-35 | "Walk `TCIN 12345678`, `iphone 15 case` and `comfy couch for small apartment` through it." | The identifier short-circuits. Lexical and ANN run in parallel with eligibility in both. RRF with k = 60, collapse by parent, rerank the top 200 | [H01 §10](individual-solutions/H01-hybrid-product-search.md#10-critical-request-sequence) |
| 35-48 | "ANN is slow and one query is suddenly hot. How does page 2 work?" | ANN is optional, so the response falls back to lexical-only and reports its `mode`. Complete cache keys, request coalescing, a bounded cursor window | [H01 §11–§13](individual-solutions/H01-hybrid-product-search.md#13-bottlenecks-and-failure-scenarios) |
| 48-55 | "Why not vectors alone? When would you add a vector DB?" | Identifiers, exact attributes and explainability. Revisit at more than 50M vectors or more than 5k vector writes/s | [H01 §15](individual-solutions/H01-hybrid-product-search.md#when-to-add-a-separate-vector-db-vs-the-existing-stack) |
| 55-60 | "Summarize it for me." | Two-minute close | [H01 close](individual-solutions/H01-hybrid-product-search.md#two-minute-spoken-close) |

**Optional probes, pick two:** "Why k = 60?", "Vectors rank an iPhone 14 case
above an iPhone 15 case", "How are facets correct when half the results are
semantic?" and "Page 2 shows an item that just went out of stock". All four are
answered in [H01's follow-ups](individual-solutions/H01-hybrid-product-search.md#interviewer-follow-ups).

## Branches

Each branch uses the same seven time boxes. The interviewer reads the opening,
then the probes at the listed minutes. "F" numbers point to each answer's
"Interviewer follow-ups" list.

### Branch A: filtered vector retrieval

**Opening:** "A shopper searches 'running shoes' under INR 5,000, size 8,
available near me. Only 3 of your ANN top 100 qualify. Fix it."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 10 | "With post-filtering, how many candidates for 100 eligible?" | 100 / 0.03 ≈ 3,334, so selectivity, not k, decides the plan |
| 25 | "What does pre-filtering mean in Elastic?" | A filter inside the kNN clause pre-filters; an enclosing bool filter post-filters. Engine-specific, not universal (F4) |
| 35 | "Only 9 items exist. What does the user see?" | The 9 items, lexical results that pass the same filters, and suggestions with real counts. The filter is never silently dropped (F6) |
| 45 | "Stock bitmaps are 3 minutes stale." | The watermark alert fires, "near me" is labelled approximate, hydration revalidates the visible page, and checkout stays authoritative (F7) |
| 50 | "HNSW or ScaNN?" | No winner claimed; compare at equal filtered recall, then p99, update cost and memory (F5) |

**Decisive checkpoint:** the planner chooses by estimated selectivity, expands
k' through 100, 400, 1,600 and 3,200 under a 4,000 cap, then uses an exact
filtered fallback or reports an honest underfill.
Model answer: [H02](individual-solutions/H02-filtered-vector-retrieval.md).

### Branch B: near-real-time indexing

**Opening:** "Catalog, price, inventory and policy come from separate systems.
Keep search fresh within seconds and correct under duplicates, late events,
deletes, crashes and replays."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 12 | "Inventory for V123 arrives before the product exists." | It's applied to state but held invisible. The catalog create makes the variant visible with current stock; orphans expire after 7 days with a metric (F3) |
| 25 | "The writer crashes after the bulk write and before committing offset 1,000." | Replay rewrites with `external_gte`, so the duplicate is harmless (§10 sequence B) |
| 35 | "A price event has a newer event time but an older version." | The version wins, because clocks skew across producers. Versions are compared only within one authority (F4) |
| 42 | "Lag doubled after traffic doubled." | Localize to partitions, split projector time from sink time, check rebalances and GC, then fix in order (F5) |
| 50 | "How do you know you didn't lose an event?" | Outbox plus CDC at the source, sequence-gap detection where available, and 4,096-bucket hash reconciliation for the rest (F8) |

**Decisive checkpoint:** per-authority versions, tombstone dominance, a durable
sink write before the offset commit, and Kafka exactly-once scoped to Kafka.
Model answer: [H03](individual-solutions/H03-near-real-time-indexing.md).

### Branch C: distributed serving and a P0

**Opening:** "One search fans out to query understanding, 8 lexical shards,
8 ANN shards, features, a reranker, hydration and a blocklist. 200 ms, 10k QPS."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 10 | "Each shard call has a 1% slow tail. How often is a request affected?" | 1 − 0.99^8 ≈ 7.7%, and 14.9% for 16 calls |
| 22 | "A call times out. What happens to it?" | It's cancelled at the transport with gRPC deadlines, and servers check cancellation in their scoring loops. `CompletableFuture.cancel(true)` interrupts nothing (F2) |
| 32 | "ANN shard 5 is slow on every replica." | ANN is optional: drop it at its budget and report `mode` and `coverage` (§10 sequence B) |
| 40 | "The result cache dies at peak." | Load rises 43%. L1, single-flight and priority shedding hold the line; kill switches remove optional work (F6) |
| 46 | "Lexical shards are down and the query is an identifier." | `503`, never "not found" (F4) |
| 50 | "Success is under 95% for 5 minutes. You're the incident commander." | Roles, mitigation before diagnosis, an update at T+15, verification at T+30 (§13 P0 drill) |

**Decisive checkpoint:** one deadline, k' sizing, bulkheads, honest degraded
modes and a rehearsed P0.
Model answer: [H04](individual-solutions/H04-distributed-serving.md).

### Branch D: zero-downtime migration

**Opening:** "Move from analyzer v3 and a 768-dim model to analyzer v4, a
1024-dim model and a new ranker. No downtime, no lost deletes."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 12 | "How do deletes survive the backfill?" | The snapshot carries tombstones, deletes are versioned soft-delete documents, and `external_gte` rejects the older write (F4) |
| 25 | "What breaks if you flip the alias before the encoder?" | Mixed vector spaces; the cutover unit is generation + encoder + ranker in one manifest (F3) |
| 35 | "Offline says better, online says worse." | The online guardrails win: roll back, inspect the shadow diffs by segment, then fix and rebuild (F5) |
| 42 | "At the 10% canary, G2 turns out to have a field-mapping bug." | Roll back to G1 in seconds and build G3; a physically corrupt segment instead recovers from a healthy copy (§13) |
| 50 | "A region dies mid-migration." | Each region serves one bundle, so fail over to the other region's bundle, pause, rebuild from snapshot plus replay, then resume (F6) |

**Decisive checkpoint:** the rollback target keeps receiving live updates until
G1 retires.
Model answer: [H05](individual-solutions/H05-zero-downtime-migration.md).

### Branch E: ranking feature store

**Opening:** "The reranker scores the top 200 candidates in a 30 ms slice.
Design its feature store."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 10 | "How much memory per ranker pod?" | 2 GB of static features plus fast features: 2.72 GB, more while swapping snapshots |
| 22 | "How do you prove there's no leakage?" | Join on event time **and** availability time at or before the impression, or log served values (F1) |
| 32 | "One item is a doorbuster during a sale." | Memory-resident static features remove the hot key (§11) |
| 40 | "The whole Redis cluster is down." | Search still works: ranking uses item features only, and a breaker keeps timeouts from eating the budget (F7) |
| 50 | "What about new items?" | Their CTR is missing, not zero; category priors and an item-age feature rank them sensibly (F6) |

**Decisive checkpoint:** shared, versioned feature definitions online and
offline, and point-in-time correctness that includes availability.
Model answer: [H06](individual-solutions/H06-ranking-feature-store.md).

### Branch F: autocomplete and trending

**Opening:** "Suggest up to 8 completions in 50 ms at 50,000 keystroke requests
per second, plus a regional 'Trending now' module."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 10 | "Where does the prefix table live?" | In memory on each suggest pod, behind an edge cache for global responses |
| 20 | "How do you size the sketch?" | Count-Min width ⌈e/ε⌉ and depth from δ (F7) |
| 30 | "A bot tries to make a query trend." | Distinct users, not searches; per-session dedup, source-diversity checks and manual approval for brand-new strings (F3) |
| 40 | "The pipeline is 30 minutes behind." | Event time. Processing time would dump the backlog into one window and fake a spike; the UI hides stale trending (F4) |
| 48 | "Personalize it without breaking caching." | Recent searches merge on the device and the affinity reorder runs on a private endpoint; shared caches hold global responses only (F5) |
| 52 | "Heavy hitters versus trending?" | Most frequent versus rising over a baseline: "socks" versus "rain boots" during a storm (F6) |

**Decisive checkpoint:** nothing is suggested below the privacy floor of 50
distinct users in 30 days.
Model answer: [H07](individual-solutions/H07-autocomplete-trending.md).

### Branch G: relevance evaluation

**Opening:** "The team has a new ranker, R8. Design how you decide whether to
launch it."

| Minute | Probe | A strong answer shows |
|---|---|---|
| 10 | "Compute NDCG@3 for the R7 example by hand." | 0.6885 for R7, from DCG 8.8928 (§9) |
| 20 | "Offline NDCG rose 2%, but the A/B is flat." | Check power and triggering, judged-set coverage, what's visible above the fold, and what judgments miss (F1) |
| 30 | "Randomize by search or by visitor?" | By visitor, with exposure logging (F4) |
| 38 | "R8 adds 1.2% conversion and 15 ms of p99." | Not as it is: the pre-registered guardrail is 10 ms. Make R8 cheaper, or take an explicit exception backed by a slowdown experiment (F5) |
| 45 | "You see a sample-ratio mismatch." | Don't read the metrics. Localize by stage and segment, fix the cause, restart with a new salt (F8) |
| 52 | "How long do you run?" | 14 days from the power calculation (about 3.04M visitors per arm), two weekly cycles. Stop early for a win only with a planned sequential design; stop for harm any time (F6) |

**Decisive checkpoint:** ANN recall isn't relevance, clicks are biased, and the
guardrails stop a launch.
Model answer: [H08](individual-solutions/H08-relevance-evaluation.md).

### Branch H: project-heavy round

Some adjacent round-3 reports were mostly about the candidate's own project
([R3-S05 and R3-S06](sources.md#adjacent-round-3-reports-publication-dates-only)).
They are anonymous, Senior or L5, and have publication dates only.

| Minutes | Interviewer prompt | Candidate checkpoint |
|---|---|---|
| 0-20 | "Walk me through a system you built." | Business problem, **your** ownership, architecture, one trade-off and one documented outcome. Use your [project prompt](../questions/B01-project.md) |
| 20-35 | "Add near-real-time search over that data." | Apply the [H03](individual-solutions/H03-near-real-time-indexing.md) and [H01](individual-solutions/H01-hybrid-product-search.md) lenses to **your** system |
| 35-48 | "A consumer dies after the DB write. Events arrive twice. Lag is rising." | Idempotent sinks, durable write before commit, the lag runbook ([T03](../questions/T03-kafka-correctness.md), [T05](../questions/T05-consumer-lag.md)) |
| 48-55 | "The cache dies and a dependency slows down." | Coalescing, bulkheads and honest degradation ([C9](concepts.md#c9-resilience-patterns), [T06](../questions/T06-redis.md)) |
| 55-60 | "Tell me about an incident you led." | Your factual [incident prompt](../questions/B03-incident.md) and the [leadership track](../rounds/leadership.md) |

Never present a design from this folder as your own history.

## Unknown-round fallbacks

| If the round opens with | Do this |
|---|---|
| A non-search HLD, such as file storage (like R3-S03) | Use the [framework](framework.md)'s seven boxes and correctness habits; don't force search into it |
| An API or transactional design, such as orders (like R3-S04) | Lead with the contract: idempotency keys, a state machine and conditional writes. Search results stay advisory |
| Your own project (like R3-S05 and R3-S06) | Branch H |
| A coding problem | The existing [coding answers](../questions/README.md) |
| A 45-minute slot | Compress sections 11–15 into one ten-minute block, as the framework says |

## Scoring rubric

Score each dimension from 0 to 4, for a total of 24. This is a practice rubric,
not Target's hiring bar.

| Dimension | 4 | 2 | 0 |
|---|---|---|---|
| Framing and SLOs | Clarifies authority, query mix and freshness; gives numeric SLOs | Some numbers, chosen late | Jumps to a technology |
| Capacity | Arithmetic that drives shard, replica and memory decisions | Numbers quoted but unused | None |
| Correctness | Invariants for versions, tombstones, eligibility and vector spaces | Happy path only | Unsafe, such as a commit before the write |
| Interfaces and diagrams | Contracts with `mode`, `coverage`, cursors and versions; a clear left-to-right diagram | A partial API | Boxes only |
| Failure and operations | Detection, blast radius, degraded mode, rollback and replay | "It fails over" | Not covered |
| Lead ownership | Owners, gates, P0 roles and communication | Mentioned once | Absent |

## Strong Lead signals

- Turns arithmetic into decisions.
- States the rejected alternative and when they'd revisit it.
- Gives every dependency a class: mandatory, optional or degradable.
- Names owners and the agreed SLOs with each team.
- Separates the interview MVP from later evolution.
- Closes with a crisp two-minute summary.

## Red flags: repair these first, whatever the total

- Vectors alone for identifier lookups.
- Post-filtering an ANN top 100 and calling 3 results a full page.
- Claiming HNSW or ScaNN is universally faster.
- Timestamps used as one version across all authorities.
- An offset committed before the sink write, or Kafka exactly-once claimed for
  an external index.
- Query and document vectors from different model versions.
- A rollback generation that stopped receiving updates.
- A timed-out call left running, or a client-side cancel that doesn't reach the
  server.
- A `200` with no results, or "not found", when mandatory shards failed.
- Training on feature values that weren't available at impression time.
- Suggestions below the privacy floor, or personalized responses in a shared
  cache.
- A launch decided by ANN recall alone, or by clicks without exposure logging.
- Invented personal achievements or metrics.

## Debrief template

| Field | Notes |
|---|---|
| Route and date |  |
| Minutes spent in each box |  |
| Checkpoints missed |  |
| Red flags hit |  |
| Sections to re-read |  |
| Re-run scheduled for |  |
