# H08. Relevance evaluation and experiments

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's hybrid information-retrieval and ranking requirements
> ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Dates:** no date asked (original practice).
> - **Not used:** a Microsoft Research experimentation page timed out
>   ([R3-S17](../sources.md#inaccessible-or-unused-references)); nothing here
>   relies on it.
> - **Supplemental knowledge:** NDCG, MRR, interleaving, inverse propensity
>   weighting, CUPED, sample-ratio-mismatch checks and sequential testing are
>   general engineering and statistics knowledge, not material read for this
>   round.
> - **Assumptions:** every number is an interview assumption, including all
>   traffic, conversion and experiment results.
> - **Related root answers:** [HLD 01](../../01-product-search.md) and
>   [T02](../../questions/T02-hybrid-search.md) mention offline NDCG and
>   controlled experiments briefly. This answer is the full evaluation and
>   experimentation system.

**Practice prompt:** the search team has a new ranker, R8, and will later ship
new embedding models and fusion settings. Design how the team decides whether
to launch: human relevance judgments and offline metrics, online A/B
experiments with assignment and exposure logging, click bias, guardrails that
separate quality from latency and availability, and a rollout with fast
rollback. Use [H04](H04-distributed-serving.md)'s 200 ms p99 search budget and
10,000 peak (4,000 average) searches per second.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The ranking pipeline whose changes this answer evaluates |
| [H02 Filtered vector retrieval](H02-filtered-vector-retrieval.md) | Earlier answer | Filtered ANN recall, measured separately from ranking quality |
| [H04 Distributed serving](H04-distributed-serving.md) | Earlier answer | The 200 ms p99 budget and availability used as guardrails |
| [C10 Ranking and retrieval metrics](../concepts.md#c10-ranking-and-retrieval-metrics) | Concept | NDCG, MRR, recall@k and the sample-ratio check |
| [C4 Reciprocal rank fusion](../concepts.md#c4-reciprocal-rank-fusion) | Concept | Fusion settings are one of the changes experiments compare |
| [C3 Embeddings, similarity and ANN indexes](../concepts.md#c3-embeddings-similarity-and-ann-indexes) | Concept | Why a faithful ANN index can still return irrelevant items |
| [T02 Lexical plus vector search](../../questions/T02-hybrid-search.md) | Refresher | Evaluating ANN recall against an exact baseline |
| [Product search HLD](../../01-product-search.md) | Refresher | Its relevance section: offline NDCG, then controlled experiments with guardrails |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
`ndcg@3:` and `vector recall@3=` lines show judged rankings where recall is 1.00
but NDCG is poor ([what each line shows](../../practice/README.md)).

**Self-check**

1. What does DCG discount by position, and what does NDCG divide by?
   ([C10](../concepts.md#c10-ranking-and-retrieval-metrics))
2. Why can an ANN index with recall 1.00 against exact search still score
   poorly on NDCG? ([C10](../concepts.md#c10-ranking-and-retrieval-metrics),
   [C3](../concepts.md#c3-embeddings-similarity-and-ann-indexes))
3. The planned split is 50/50, but the logged exposures aren't. What check runs
   before anyone reads the scorecard?
   ([C10](../concepts.md#c10-ranking-and-retrieval-metrics))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Decision, randomization unit, primary metric, available judgments |
| 5-12 | 2-4 | Requirements, judging budget, log volume, sample size |
| 12-20 | 5-7 | Metrics, invariants, experiment states, contracts, stores |
| 20-35 | 8-10 | Offline gates, assignment and exposure path, daily analysis |
| 35-48 | 11-13 | Layers, click bias, SRM, latency confounds, failures |
| 48-55 | 14-15 | Guardrails, rollout ladder, rollback, alternatives |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption |
|---|---|---|
| What decision are we making? | Gating, launching and debugging need different evidence | Launch ranker R8 to replace R7; same index and encoder |
| What is the randomization unit? | One visitor's searches are correlated, and purchases happen per visitor | Visitor: signed-in ID, otherwise a stable first-party visitor ID |
| What is the primary metric? | It sets the sample size and duration | Search conversion: the share of searching visitors who buy an item found through search; 5% baseline over the test |
| Which guardrails can block a launch? | They define the stop rules | p99 latency, errors and timeouts, zero-result rate, revenue per visitor |
| Do human judgments exist? | Offline gates need labels | We fund a judged set; LLM pre-labels only with a human audit |
| How long can a test run? | Weekly cycles and novelty effects | At least 14 days (two full weeks) |
| Are there sponsored or merchandised slots? | They change clicks and attribution | Yes; analyzed separately; we test organic ranking |
| Who decides? | Governance | A launch review (search, product, analytics) against pre-registered criteria |

## 2. Functional requirements

1. Keep a versioned judged query set with graded labels (0–3) and versioned
   rater guidelines.
2. Evaluate any candidate serving manifest offline (index generation, query
   encoder, ranker and fusion: the [H05](H05-zero-downtime-migration.md) unit)
   and produce a gate report.
3. Define experiments: layer, arms, traffic split, primary metric, minimum
   detectable effect (MDE), duration and guardrails, with approvals.
4. Assign visitors deterministically, apply each arm's manifest and log what
   was actually served.
5. Join impressions to clicks, carts and purchases by `ranking_id`, and compute
   metrics with correct variance.
6. Watch guardrails in near real time and stop an arm automatically.
7. Ramp, hold back and launch, recording every decision in an audit trail.
8. Produce position-debiased click labels for training
   ([H06](H06-ranking-feature-store.md)).

## 3. Nonfunctional requirements and SLOs

| Area | Target (assumption) |
|---|---|
| Search overhead | Assignment under 1 ms in process; logging is asynchronous, so no added p99 |
| Severe regressions | Stopped within about 16 minutes: 15 minutes of sustained breach, then a config flip that reaches pods within 60 s |
| Daily scorecards | Ready by 09:00 for the previous day |
| Correctness | Deterministic assignment, an SRM check on every scorecard, analysis reproducible from logged snapshots |
| Exposure completeness | At least 99.9% of served rankings logged; loss measured per arm |
| Availability | Experimentation is off the critical path; if it fails, search serves the production manifest |
| Privacy | Hashed visitor IDs in logs; 90-day raw retention; judged queries scrubbed of personal data |
| Offline evaluation | A full candidate run in under 20 minutes |

## 4. Capacity estimates

| Quantity | Calculation | Result | Design consequence |
|---|---|---|---|
| Search requests | 4,000/s × 86,400 | 345.6M per day | Includes pages, infinite scroll and refinements |
| Searching visitors | Assumption | 15M per day (about 23 requests each); 50M distinct in 14 days | Sample-size denominator |
| Impression log | 345.6M × 1,200 B (IDs, arms, manifest, top 24 results, flags, latency) | 414.72 GB/day; 37.3 TB raw for 90 days | Date-partitioned, compressed columnar tables |
| Peak impression stream | 10,000/s × 1.2 KB | 12 MB/s | 48 Kafka partitions is ample |
| Outcome events | 345.6M × 0.8 per search × 300 B | about 83 GB/day | Same key and partitioning as impressions |
| Visitor aggregates | 15M × 200 B | 3 GB/day | Analysis reads these, not raw logs |
| Metric statistics | 50 experiments × 3 arms × 40 metrics × 200 segments × 100 B | 1.2M rows, 120 MB per day | A small store of sufficient statistics |
| Judged set | 5,000 queries × 40 pooled results | 200,000 pairs | Stratified head, torso and tail |
| Judging effort | (200,000 + 40,000 double-judged) × 30 s | 2,000 rater hours: 13.3 days for 25 raters × 6 h | Funded once, then refreshed |
| Monthly refresh | 500 new queries × 40 × 30 s | about 167 h, 1.1 team-days | Keeps the set current |
| Pooling a candidate | 10,000 unjudged results in a candidate's top 10 × 30 s | about 83 h | Judge before the gate decision |
| Offline run | (5,000 judged + 100,000 replayed queries) / 100 QPS | 1,050 s, about 17.5 minutes | Meets the 20-minute target |

**Sample size for the primary metric.** For a binary metric with baseline p
and absolute effect δ, a common rule of thumb for 80% power at two-sided
α = 0.05 is n per arm ≈ 16 × p(1 − p) / δ².

- p = 0.05 and a 1% relative MDE, so δ = 0.0005.
- n ≈ 16 × 0.0475 / 0.00000025 = **3,040,000 visitors per arm**. The exact
  form, (1.96 + 0.84)² × 2p(1 − p) / δ², gives about 2.98M; the rule of thumb
  rounds up.
- CUPED, using each visitor's pre-period conversion with correlation ρ = 0.5,
  multiplies the variance by 1 − ρ² = 0.75: about 2.28M per arm.
- A ranker change doesn't affect every visitor. Suppose shadow traffic shows
  R8 changes the top 10 for 40% of searching visitors within 14 days.
  Triggered analysis then needs 3.04M triggered visitors per arm, which means
  7.6M assigned per arm: 15.2% of the 50M distinct visitors.
- Without triggering, the diluted effect is 0.4 × 1% = 0.4% relative, which
  needs 3.04M / 0.4² = 19M per arm. That is impossible at this traffic.
- **Decision:** run 20% control and 20% treatment for 14 days, analyze
  triggered visitors and report intention-to-treat (ITT) as well.

## 5. Entities, invariants and data model

**Entities:**

- **Judged query:** `query_id`, normalized text, locale, segment (head, torso,
  tail) and intent class (identifier, navigational, broad, attribute-heavy).
- **Judgment:** `(query_id, item_id, grade, rater_id_hash, guideline_version)`.
  Grades: 3 exact (meets every stated constraint), 2 relevant (a minor
  mismatch), 1 related (an accessory or the wrong variant), 0 irrelevant.
- **Evaluation run:** candidate and baseline manifests, judged-set version,
  eligibility snapshot, metrics and gate results.
- **Experiment:** layer, salt, arms (each bound to a manifest), bucket
  allocation, primary metric, MDE, trigger, guardrails, duration, owners and
  approvals.
- **Assignment:** not stored. It's a pure function of `(salt, visitor_id)`.
- **Impression:** `ranking_id`, hashed visitor, assignments, `manifest_id`,
  `served_variant`, mode, `degraded`, results with positions and slot types,
  and latency.
- **Outcome:** a click, add-to-cart or purchase with the `ranking_id` it came
  from.

**Metric definitions** (graded gain 2^grade − 1; position discount
log2(position + 1)):

| Metric | Definition | Question it answers |
|---|---|---|
| NDCG@k | DCG of the ranking divided by DCG of the ideal ordering of judged items | Are the best items near the top? |
| MRR | Mean over queries of 1 / position of the first result graded 2 or more | How soon does the first good result appear? |
| Recall@k | Share of all relevant judged items that appear in the top k | Did retrieval find the relevant items? |
| ANN fidelity | Share of the exact (brute-force, filtered) top k that the ANN index also returns | Does the index approximate exact search? |
| Judged@k | Share of the top k that has a judgment | Can we trust this candidate's score? |

**Invariants:**

| ID | Invariant |
|---|---|
| E1 | Assignment is a pure function of salt and visitor ID: one visitor gets the same arm on every pod, in every region and on every day of the experiment |
| E2 | Every served ranking logs exactly one impression with `ranking_id`, the assigned arm and what was actually served, including fallbacks and errors |
| E3 | Outcomes join to impressions only through `ranking_id`; purchases carry it through the cart line, never through time proximity |
| E4 | Result-cache keys include the `manifest_id`, so an arm never serves another arm's results |
| E5 | Launch decisions use only pre-registered metrics, MDE and duration; anything else is labeled exploratory |
| E6 | Offline comparisons use one judged-set version, one eligibility snapshot and pinned index generations |
| E7 | Judgments are immutable; a new guideline version adds rows |
| E8 | Experiments in one layer are mutually exclusive; layers use independent salts, so they're orthogonal |

**Experiment states:**

```text
DRAFT -> REVIEWED (pre-registration, power check, approvals)
REVIEWED -> CANARY (1%, guardrails only, 24 h)
CANARY -> RUNNING (20% / 20%, 14 days)
RUNNING -> ANALYZED -> LAUNCHING (50%, then 95% with a 5% holdback) or REJECTED
CANARY, RUNNING or LAUNCHING -> STOPPED (guardrail trip or SRM)
STOPPED -> DRAFT (after a fix; restart with a new salt)
LAUNCHING -> CLOSED (holdback ends after 4 weeks; the manifest becomes the default)
```

A restart uses a new salt, so visitors who had a broken experience aren't
placed in the same arm again and don't carry its effects into the new run.

## 6. API design and contracts

```text
POST /v1/offline-evals                {candidate_manifest: 43, baseline_manifest: 42, judged_set: "js-2026-12", replay_sample: 100000}
GET  /v1/offline-evals/{run_id}       -> {metrics, segment_deltas, judged_at_10, gates: [{name, value, threshold, passed}]}
POST /v1/experiments                  {experiment definition below}               -> {experiment_id, state: DRAFT}
POST /v1/experiments/{id}/review      -> {power: {n_per_arm, days}, approvals_needed}
POST /v1/experiments/{id}/ramp        {percent, expected_version, idempotency_key} -> 409 if gates fail or the version is stale
POST /v1/experiments/{id}/stop        {reason}                                    -> {state: STOPPED}
GET  /v1/experiments/{id}/scorecard   -> {srm, primary, guardrails, segments, snapshot_ids}
```

- `stop` is always allowed and never gated, like H05's `rollback`.
- `ramp` uses optimistic concurrency and needs approval above 20%.

**Experiment definition:**

```json
{
  "experiment_id": "exp-ranker-r8",
  "layer": "search-ranking",
  "salt": "r8-2026-12",
  "unit": "visitor",
  "arms": [
    {"name": "control", "buckets": [0, 1999], "manifest_id": 42, "ranker": "R7"},
    {"name": "treatment", "buckets": [2000, 3999], "manifest_id": 43, "ranker": "R8"}
  ],
  "primary_metric": "search_conversion_per_visitor",
  "mde_relative": 0.01,
  "min_days": 14,
  "trigger": "top10_differs",
  "guardrails": [
    {"metric": "search_p99_ms", "max_increase": 10},
    {"metric": "error_timeout_rate", "max_increase_pp": 0.1},
    {"metric": "zero_result_rate", "max_increase_pp": 0.2},
    {"metric": "revenue_per_visitor", "noninferiority_margin_relative": 0.005}
  ],
  "auto_stop": {"p99_increase_relative": 0.2, "error_increase_pp": 0.5, "sustained_minutes": 15}
}
```

Manifest 43 is H05's manifest 42 with ranker R8: the same index and encoder.

**Impression (exposure) event**, written by the search API at serve time:

```json
{
  "ranking_id": "rk-20261221-000913",
  "request_id": "r-7f3a",
  "visitor_hash": "vh-5d1c09",
  "served_at": "2026-12-21T10:31:07.412Z",
  "assignments": {"search-ranking": "exp-ranker-r8:treatment", "serving-bundle": "default"},
  "manifest_id": 43,
  "served_variant": "R8",
  "mode": "full",
  "degraded": [],
  "query_class": "broad",
  "page": 1,
  "results": [
    {"item_id": "v987", "position": 1, "slot": "organic"},
    {"item_id": "v555", "position": 2, "slot": "sponsored"}
  ],
  "latency_ms": 142
}
```

- If R8 fails and the service uses `fused_order` ([H01](H01-hybrid-product-search.md),
  [H06](H06-ranking-feature-store.md)), the event still records the
  treatment assignment, with `served_variant: "fused_order"` and
  `degraded: ["reranker"]`. Analysis stays on the assignment; the served
  variant is a diagnostic.
- An outcome event carries `ranking_id`, type (`click`, `add_to_cart` or
  `purchase`), `item_id`, position and time. The cart line stores the
  `ranking_id`, so a purchase two days later is attributed exactly.

## 7. Storage, schemas and indexes

| Store | Schema | Keys and indexes | Why |
|---|---|---|---|
| `experiments` (Postgres) | `experiment_id PK, layer, salt, unit, arms JSONB, state, primary_metric, mde_relative, trigger, guardrails JSONB, start_at, end_at, owner, version INT` | UNIQUE (layer, salt); index on state | Small and transactional; optimistic concurrency |
| `layer_allocations` (Postgres) | `layer, buckets int4range, experiment_id, arm` | `EXCLUDE USING gist (layer WITH =, buckets WITH &&)` (needs `btree_gist`) | Enforces E8: no overlapping buckets within a layer |
| `decisions` (Postgres) | `experiment_id, decided_at, decision, scorecard_snapshot, approvers, notes` | PK (experiment_id, decided_at) | Audit trail |
| Kafka `search-impressions.v1` | Impression event | Key `ranking_id`; 48 partitions; RF 3; 7 days | Monitoring and lake ingestion |
| Kafka `search-outcomes.v1` | Outcome event | Key `ranking_id`; 48 partitions | Co-partitioned with impressions, so a stream join needs no repartition |
| Lake `impressions` (Iceberg on Parquet) | Event columns; `results` as an array of structs | Partition by date; cluster by visitor-hash bucket | One day per scan; fast per-visitor aggregation |
| Lake `outcomes` | `ranking_id, type, item_id, position, order_id, ts` | Partition by date | Joined within a 7-day attribution window |
| `visitor_cumulative` | `(experiment_id, arm, visitor_hash, as_of_date)` → searches, triggered, clicks, carts, orders, revenue, pre-period covariates | Partition by `as_of_date` | Analysis input |
| `metric_stats` | `(experiment_id, arm, metric, segment, as_of_date)` → n, Σy, Σy², Σx, Σx², Σxy | PK on the tuple | Variance, the delta method and CUPED without rescanning |
| `judgments` (Postgres) | `query_id, item_id, grade SMALLINT CHECK (grade BETWEEN 0 AND 3), rater_id_hash, guideline_version, judged_at` | UNIQUE (query_id, item_id, rater_id_hash, guideline_version) | Immutable labels (E7) |
| `judged_sets` | `set_version, query_id, segment, weight` | PK (set_version, query_id) | Frozen query sets |

Statistics are cumulative per visitor up to `as_of_date`. Daily rows can't
simply be added to get a variance, because one visitor's days are correlated.

## 8. High-level architecture

![H08 relevance evaluation and experiments architecture, left to right](../diagrams/h08-relevance-evaluation-architecture.png)

[Editable SVG](../diagrams/h08-relevance-evaluation-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h08-relevance-evaluation-architecture)

Three lanes, left to right:

1. **Offline evaluation (amber):** the judged-set builder samples and scrubs
   queries; raters grade pooled results, optionally starting from LLM
   pre-labels; the evaluator runs the candidate and baseline manifests on a
   pinned index generation and eligibility snapshot; the gate report goes to
   the experiment registry.
2. **Online experiments (blue):** the config service pushes experiments to the
   gateway SDK, which assigns arms in process. The search API applies the arm's
   manifest and logs impressions and outcomes to Kafka. The lake feeds the
   daily analysis (completeness, SRM, CUPED, delta method), which publishes
   scorecards.
3. **Rollout control (green):** a Kafka Streams guardrail monitor computes
   per-arm, per-minute health. The rollout controller stops, ramps and holds
   back through config writes. The launch review records decisions and makes
   the winning manifest the default.

## 9. Component responsibilities

| Component | Responsibility | Key decision |
|---|---|---|
| Judged-set builder | Stratified sampling of head, torso and tail queries; PII scrub; privacy floor | Frozen versions, refreshed monthly |
| Judging tool | Graded labels under versioned guidelines; 20% double-judged; gold questions | LLM pre-labels are suggestions, audited by people |
| Offline evaluator | Candidate vs. baseline on the same snapshot; paired confidence intervals by query | Reproducible; unjudged counts as 0 and judged@10 is reported |
| Config service | Experiments, layers, allocations, approvals | Versioned pushes; search serves production if it's down |
| Gateway SDK | `bucket = murmur3(salt + visitor_id) mod 10,000` per layer | No network call on the request path |
| Search API | Applies the arm's manifest, includes it in cache keys, logs one impression per ranking | Logs at serve time, including fallbacks (E2) |
| Event pipeline | Kafka to lake; deduplicates by `ranking_id` and event ID | Loss rate measured per arm |
| Trigger job | Rescores logged candidates with the other arm's ranker after the response | The same rule in both arms; no added latency |
| Guardrail monitor | Per-minute, per-arm latency, errors, zero results and add-to-cart rate | Missing data counts as a failure, not as health |
| Analysis engine | Visitor aggregation, SRM, CUPED, delta method, segments | Pre-registered primary metric |
| Rollout controller | Ramps, stops, holdbacks, launches | Stop is always allowed |
| Click-label builder | Propensities from randomized swaps; IPS-weighted labels for H06 | Clipped weights |

### Offline evaluation: judgments and gates

1. **Query sampling:** 5,000 queries (1,000 head, 2,000 torso, 2,000 tail),
   sampled by frequency band from 30 days of logs, scrubbed of personal data
   and limited to queries above [H07](H07-autocomplete-trending.md)'s privacy
   floor. Identifier queries (SKUs, model numbers) form a separate golden set.
2. **Pooling:** judge the union of the top 40 results from production and
   recent candidates, so a new candidate mostly hits judged items.
3. **Guidelines:** grades 0–3 with examples. Constraints in the query count:
   for "size 8 running shoes", a shoe without size 8 is the wrong variant
   (grade 1).
4. **Agreement:** weighted Cohen's kappa on the 20% overlap, plus gold
   questions. Below an assumed 0.6, fix the guidelines before trusting small
   NDCG differences.
5. **Pinning:** a pinned index generation and eligibility snapshot (stores and
   availability at a fixed time). Otherwise inventory changes look like
   ranking changes.
6. **Unjudged results:** score them as 0 but report judged@10. If a candidate's
   judged@10 is below 0.9, pool and judge its new results (about 83 h for
   10,000 pairs) before deciding.
7. **Significance:** a paired bootstrap over queries gives a 95% confidence
   interval for each NDCG difference, overall and per segment.

**Gates before any online traffic (assumptions):**

| Gate | Threshold |
|---|---|
| NDCG@10 overall | No more than 0.5% below baseline (H05's gate); a ranker meant to improve quality also needs a positive interval on its target segment |
| NDCG@10 per segment | No head, torso, tail or intent segment more than 2% below baseline |
| Identifier golden set | 100% at rank 1 |
| ANN fidelity (retrieval changes) | Recall@100 ≥ 0.95 against exact filtered search ([H02](H02-filtered-vector-retrieval.md)) |
| Replay | Zero-result rate within 0.1 pp; p99 inside the stage budget; no eligibility violations |

### ANN recall is not relevance

For the query "men's running shoes", the judged items are A road runner (3),
B trail runner (3), C cross-trainer (2), D running socks (1) and E shoe cleaner
(0). The ideal top 3 has grades 3, 3, 2:

IDCG@3 = (2³ − 1)/log2(2) + (2³ − 1)/log2(3) + (2² − 1)/log2(4)
= 7 + 4.4165 + 1.5 = **12.9165**

| Ranking | Top 3 | Grades | DCG@3 | NDCG@3 |
|---|---|---|---|---|
| R7 | A, C, E | 3, 2, 0 | 7 + 1.8928 + 0 = 8.8928 | **0.6885** |
| R8 | A, B, E | 3, 3, 0 | 7 + 4.4165 + 0 = 11.4165 | **0.8839** |
| Vector branch alone | E, A, D | 0, 3, 1 | 0 + 4.4165 + 0.5 = 4.9165 | **0.3806** |

Suppose the embedding model is weak for this query: the exact nearest
neighbors are E, A and D, and the HNSW index returns exactly those three, with
recall@100 of 0.99 against exact search. The index is faithful, yet the
results are poor. **ANN recall measures fidelity to exact vector search; NDCG
and MRR measure relevance to the shopper.** So:

- Tune `ef_search` (or ScaNN's leaves to search) on NDCG@10 and latency
  together, with recall as a floor, not the objective.
- Recall falling from 0.99 to 0.95 may cost no NDCG if fusion and reranking
  recover; check on judged data before buying more memory.
- Compare embedding models on NDCG and MRR; compare index settings for one
  model on recall and latency.

MRR for three queries whose first grade-2 result is at positions 1, 2 and 3:
(1 + 1/2 + 1/3) / 3 = **0.611**. MRR suits identifier and navigational
queries; NDCG suits broad queries with many good answers.

```python
import math


def dcg(grades, k):
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(grades[:k]))


def ndcg(ranked_grades, judged_grades, k):
    ideal = dcg(sorted(judged_grades, reverse=True), k)
    return dcg(ranked_grades, k) / ideal if ideal else 0.0


def reciprocal_rank(grades, threshold=2):
    for i, g in enumerate(grades):
        if g >= threshold:
            return 1.0 / (i + 1)
    return 0.0


judged = [3, 3, 2, 1, 0]
assert round(ndcg([3, 2, 0], judged, 3), 4) == 0.6885
assert round(ndcg([0, 3, 1], judged, 3), 4) == 0.3806
```

The practice module (`practice/search_hld.py`) implements and tests the same
functions.

### Click bias and debiasing

Clicks aren't relevance labels:

- **Position bias:** shoppers examine top positions more.
- **Presentation bias:** images, price badges and ratings attract clicks.
- **Trust bias:** shoppers assume the top result is the best.
- **Sponsored slots** attract clicks differently; analyze them separately.
- **A click isn't satisfaction:** returning straight to the results is a
  negative signal. Carts and purchases are stronger but sparser.

Debiasing:

1. **Estimate examination propensities** with a 1% exploration layer that
   randomly swaps pairs of positions. Each item appears in both positions
   equally often, so click-rate ratios estimate how much each position is
   examined.
2. **Weight clicks by 1 / propensity.** If position 5's propensity is 0.3
   relative to position 1, an item clicked 40 times per 1,000 impressions at
   position 5 has an adjusted rate of 0.04 / 0.3 = 13.3%. That beats an item
   clicked 10% of the time at position 1, although naive labels rank it lower.
3. **Clip weights** at 10 (a propensity floor of 0.1) to bound variance.
4. **Validate** click-derived labels against human judgments on overlapping
   pairs.
5. **Exploration slots:** the same layer places a new or cold-start item at
   positions 6–8 in eligible searches ([H06](H06-ranking-feature-store.md)
   follow-up 6). Its cost is measured against the layer's own holdback.

**Interleaving** (team draft) mixes R7's and R8's results in one list and
credits each click to the ranker that contributed the item. It typically needs
far fewer visitors than an A/B test to detect a preference, so use it to screen
candidates. It can't measure revenue, latency or zero results, so it never
replaces the launch A/B.

## 10. Critical request sequence

![H08 experiment, guardrail and analysis sequence, left to right](../diagrams/h08-relevance-evaluation-sequence.png)

[Editable SVG](../diagrams/h08-relevance-evaluation-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h08-relevance-evaluation-sequence)

**Sequence A: a request in the experiment, and its outcome.**

1. A visitor searches "men's running shoes". The gateway SDK computes
   `murmur3("r8-2026-12" + visitor_id) mod 10,000`, say 3,517: treatment
   (buckets 2,000–3,999). Other layers hash with their own salts.
2. The request carries its `assignments` and `manifest_id = 43`. The search
   API's cache key includes 43, so it can't reuse a control result (E4).
3. On a miss: retrieval ([H01](H01-hybrid-product-search.md)), then features
   and R8 ranking ([H06](H06-ranking-feature-store.md)). The response carries
   `ranking_id = rk-20261221-000913`.
4. Asynchronously, the impression goes to `search-impressions.v1` with
   `served_variant = R8` and an empty `degraded` list.
5. The shopper clicks position 1 and adds v987 to the cart. Both outcomes carry
   the `ranking_id`; the cart line stores it, so the purchase two days later is
   attributed exactly (E3).
6. Nearline, the trigger job rescores the logged candidates with R7. The top 10
   differs, so the visitor is triggered. Control visitors get the mirror-image
   check with R8.

**Assignment versus exposure.** Every visitor has an arm on arrival, but only
visitors who search are exposed. Analysis includes visitors from their first
search onward. That first search happens before they've seen either ranker,
so exposure is balanced between arms; the SRM check on exposed visitors
confirms it. Triggering then narrows the analysis to visitors whose rankings
differ.

**Sequence B: a guardrail trips during the 1% canary.**

1. At 1%, treatment gets about 100 requests per second at peak, about 90,000
   in 15 minutes: enough to estimate p99.
2. From 10:00, treatment's p99 is 171 ms against control's 142 ms (+20.4%),
   because R8 times out on one query class and falls back.
3. The monitor evaluates every 5 minutes. After the third consecutive breach
   (10:15), it calls `stop`.
4. The controller writes allocation 0 for treatment: one versioned config
   write. Gateways pick it up within 60 s (push, with a 30 s poll fallback).
5. Treatment visitors get manifest 42 on their next request. No R8 results
   come from cache, because cache keys include the manifest.
6. The state is STOPPED, the owner is paged and data after the stop is
   excluded. After a fix, the experiment restarts with a new salt.

**Sequence C: daily analysis finds a sample-ratio mismatch (SRM).**

1. At 02:00 the lake confirms the completeness markers for 21 Dec: impressions
   per arm match the search API's request counters, with loss under 0.1%.
2. The job builds visitor-level cumulative aggregates and sufficient
   statistics.
3. **SRM check:** with equal allocations, the arms should split 50/50.
   Observed: 1,000,000 control visitors and 990,000 treatment visitors, so
   995,000 each were expected. χ² = 2 × 5,000² / 995,000 = 50.25, and
   p ≈ 1.4 × 10⁻¹². The threshold is p < 0.001, so the scorecard is marked
   **invalid** and nobody reads the metrics.
4. Diagnosis compares counts at each stage (gateway assignments, responses,
   impressions) and by segment (platform, app version, region, hour, bot score,
   `degraded`). Here, R8's error path returned before writing an impression
   for one query class, so treatment lost those visitors.
5. Fix: write the impression on every path, including errors (E2). Rerun, and
   exclude the affected period for **both** arms.

**A clean scorecard at day 14 (illustrative numbers):** each arm has about
10M assigned searching visitors (20% of 50M), and 40% of them trigger.

| Check | Control | Treatment | Result |
|---|---|---|---|
| Triggered visitors | 4,001,630 | 3,998,370 | SRM χ² = 1.33, p = 0.25: valid |
| Search conversion | 5.00% | 5.06% | +1.2% relative; 95% CI +0.6% to +1.8%; p = 0.0001 |
| Search conversion with CUPED | | | 95% CI +0.7% to +1.7% |
| p99 latency | 146 ms | 150 ms | +4 ms (CI +2 to +6 ms), under the 10 ms guardrail |
| Errors and timeouts | 0.20% | 0.21% | +0.01 pp, under 0.1 pp |
| Zero-result rate | 3.1% | 3.1% | Unchanged; a ranker doesn't change recall |
| Revenue per visitor (winsorized at the 99.9th percentile) | | | +0.8%, CI −0.3% to +1.9%: non-inferior at the −0.5% margin |

Decision: launch. Ramp to 50%, then 95% with a 5% holdback for 4 weeks.

## 11. Scaling, partitioning, hot keys and regions

- **Assignment** is stateless and in process. It scales with gateway pods and
  needs no per-visitor storage.
- **Layers:** `search-ranking`, `retrieval-fusion`, `ui-presentation` and
  `serving-bundle`; H05's migration canaries run in the last one. Each layer
  has its own salt and 10,000 buckets (0.01% granularity). Changes that
  interact, such as a ranker and fusion weights tuned together, share a layer
  so they're never crossed.
- **Traffic budget:** R8 uses 40% of the ranking layer for 14 days.
  Interleaving screens candidates first, so only the best one or two need a
  full A/B.
- **Kafka:** `ranking_id` is random, so partitions stay balanced, with no hot
  keys.
- **Heavy visitors:** bots, store kiosks and internal monitors can dominate
  per-visitor statistics. Pre-registered rules exclude bots and internal
  traffic in both arms; kiosks are analyzed separately; revenue is winsorized.
- **Analysis cost** grows with data, not with the number of experiments: one
  pass over a day's partition groups by experiment, arm and visitor.
- **Regions:** the same salt and hash everywhere, so a traveling visitor keeps
  their arm. Guardrails run per region as well as globally, so a regional
  regression isn't hidden in a global average. During a regional evacuation
  the experiment continues, and the scorecard flags the period.

## 12. Caching, queues, retries, backpressure and DLQs

- **Config cache:** the SDK keeps experiment config in memory, updated by push
  with a 30 s poll fallback. With no config at startup, it serves production
  only.
- **Result cache:** keys include `manifest_id` (E4). Without it, treatment
  visitors receive control's cached results: the measured effect shrinks
  toward zero without causing an SRM, which makes it hard to notice. Detect it
  by checking that `served_variant` matches the assigned arm for at least
  99.9% of impressions.
- **Impression logging:** asynchronous, with a bounded per-pod buffer (50,000
  events, about 60 MB) and an idempotent Kafka producer with `acks=all`. If
  the buffer fills, events are dropped and counted per arm; search is never
  blocked. Loss that differs by arm shows up as an SRM.
- **Retries:** the producer retries with backoff; lake ingestion merges on
  `ranking_id` and event ID, so duplicates are harmless.
- **DLQ:** malformed events go to `search-impressions.dlq` with a reason. A DLQ
  rate that differs by arm is treated as an SRM risk.
- **Late data:** the daily job waits for hourly completeness markers. Events
  more than 24 hours late trigger an idempotent recompute of the affected day.
- **Guardrail stream:** one-minute windows with a 2-minute grace. If an arm
  sends no events for 5 minutes, that raises an alert and makes the arm a stop
  candidate: silence isn't health.

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Response |
|---|---|---|
| SRM | χ² on every scorecard (p < 0.001), including triggered counts | Invalidate, localize by stage and segment, fix, restart with a new salt |
| Cache key without the arm | `served_variant` differs from the assigned arm for more than 0.1% | Fix the key, purge, discard the affected days |
| Config service down | Health checks | The SDK keeps the last known config; a cold start serves production only |
| Impression loss in one arm | Per-arm drop counters, SRM | Fix, and exclude the period for both arms |
| Guardrail stream lag | Consumer lag above 5 minutes | Treat as unknown: pause ramps; never auto-launch on stale data |
| Bot surge | Bot-score distribution per arm | Pre-registered exclusion, identical in both arms |
| Novelty or learning effects | Effect by days since first exposure | Run 14 days, read week 2, and use the holdback to confirm persistence |
| Peeking | Daily reads of fixed-horizon p-values | Sequential bounds for early stops; the launch decision at day 14 |
| Many metrics and segments | Dozens of "significant" findings | One primary metric; false-discovery-rate control for secondary metrics |
| Judgment drift | Agreement drops after a guideline change | Recalibrate raters; rejudge an audit sample |
| Interference between arms | Treatment sells out an item that control visitors then can't buy | Geo or time-based switchback designs for inventory-sensitive changes |
| Offline win, online flat | Gate report vs. scorecard | See follow-up 1 |

### Separating quality from latency and availability

A treatment arm can differ in three ways at once: ranking quality, latency and
how often it degrades. The decision metric is ITT on the assigned arm, because
that's what launching would do. To understand the result:

- **Offline judged metrics** measure quality with no latency or availability
  effects.
- **Served-variant rates per arm:** if R8 falls back to `fused_order` on 3% of
  searches, its online quality effect is diluted. Report quality among
  non-degraded responses as a diagnostic only, because conditioning on an
  outcome that happened after assignment can bias it.
- **A slowdown experiment** adds deliberate delay (for example 20 ms) to a
  small extra arm to price latency in conversion. A quality gain can then be
  weighed against a latency cost explicitly.
- **Availability** is a guardrail: errors and timeouts are never traded for
  relevance.

### Statistics that keep decisions honest

- Pre-register the primary metric, MDE, duration, guardrails and trigger
  before starting (E5).
- Ratio metrics such as clicks per search use the delta method, or a bootstrap
  clustered by visitor, because one visitor's searches are correlated.
- CUPED uses pre-experiment data only; a covariate measured during the test
  can absorb the effect.
- Monthly A/A tests check that the false-positive rate is near α and that SRM
  alarms are rare. A synthetic +1% effect injected into replayed data must be
  detected at the planned power.
- Trigger rates must be balanced across arms. If the treatment changes who
  triggers, fall back to ITT.

## 14. Replication, consistency, availability and recovery

- **Config:** a Postgres primary with replicas; versioned writes; SDKs cache.
  `stop` works even when analysis is down.
- **Assignment:** nothing to replicate. A salt never changes during an
  experiment; changing it reshuffles visitors, so it starts a new experiment.
- **Events:** Kafka with RF 3, `min.insync.replicas=2` and `acks=all`. Lake
  tables are snapshot-isolated, so any analysis can be rerun.
- **Reproducibility:** each scorecard records its input snapshot IDs, code
  version and parameters.
- **Judgments:** immutable rows, backups and versioned exports.
- **Data loss:** exclude a lost period for both arms, never one; extend the
  test if power falls below plan.

### Guardrails that stop a launch

These launch-blocking criteria are tested statistically over the 14-day A/B.
They're separate from the auto-stop thresholds, which catch severe problems in
minutes:

1. **Latency and availability:** p99 more than 10 ms worse, or errors and
   timeouts up more than 0.1 pp.
2. **Zero-result rate:** up more than 0.2 pp.
3. **Business:** a significant drop in conversion, or revenue per visitor
   failing non-inferiority at −0.5%.

SRM is a validity gate: with an SRM, there's no result to judge.

### Rollout ladder and rollback

| Step | Traffic | Duration | Exit criteria |
|---|---|---|---|
| Offline gates | None | About 20 minutes per run | The section 9 gates |
| Shadow | A copy of 5% | 2 days | Overlap and rank-biased overlap reviewed; latency and errors; 0 eligibility violations; no cache writes or impressions |
| Canary | 1% | 24 hours | Auto-stop thresholds only; no metric reads |
| A/B | 20% / 20% | 14 days | Primary metric and guardrails |
| Ramp | 50% | 2 days | Guardrails hold at higher load |
| Launch with holdback | 95% / 5% | 4 weeks | The effect persists; then the manifest becomes the default |

- **Auto-stop:** p99 up 20% or errors up 0.5 pp, sustained for 15 minutes.
  One config write, live within 60 s.
- **Rollback target:** the current production manifest (index generation,
  encoder and ranker together, as in [H05](H05-zero-downtime-migration.md)),
  not "the previous build". Rolling back a ranker never pairs it with a
  different vector space.
- After launch, rollback is the same config write back to manifest 42, which
  stays available until the holdback closes.

## 15. Trade-offs, alternatives and future evolution

| Choice | Alternative | Why this choice |
|---|---|---|
| Visitor randomization | Search-level randomization | Consistent experience; purchases are per visitor; search-level units are correlated |
| A/B for launch decisions | Interleaving only | Interleaving is more sensitive to preference but can't see revenue, latency or availability, so it screens candidates |
| Human judgments and NDCG | Click-only offline metrics | Clicks are biased and miss constraint violations; judgments are costly, so use both |
| Fixed horizon with sequential harm stops | Fully sequential testing | More power at the planned duration, while stopping for harm stays valid |
| CUPED | No variance reduction | 25% fewer visitors at ρ = 0.5 |
| Triggered analysis | ITT only | 2.5× fewer assigned visitors here (7.6M vs. 19M per arm); needs a symmetric trigger and an SRM check on triggered counts |
| A/B | Multi-armed bandits | Bandits suit short-lived choices such as promotions; launches need unbiased effect estimates |
| LLM-assisted judging | People only | Faster and cheaper, but can be systematically biased; audit against people and never use it as the only gate |

**Evolution:**

- Off-policy (counterfactual) evaluation from logged propensities, to screen
  rankers before they get any traffic.
- A long-term holdout across many launches, to measure their combined effect.
- Heterogeneous-effect analysis by segment, with multiple-testing control.
- Automated pooling with LLM pre-labels and a human audit.

## Cross-cutting concerns

- **Security and privacy:**
  - Logs carry a keyed hash of the visitor ID; analysts never see raw IDs.
  - Judged queries are scrubbed and must pass H07's privacy floor.
  - Raw logs are kept 90 days; aggregates longer.
- **Authorization:** creating an experiment needs an owner and a reviewer;
  ramps above 20% need search and product approval; any on-call engineer can
  stop.
- **Fairness:** check effects by platform, region, new vs. returning visitors
  and accessibility modes before launch.
- **Abuse:** bots and internal traffic are excluded by pre-registered rules
  applied to both arms.
- **Idempotency:** one unique `ranking_id` per response; outcome dedup by event
  ID; ramp idempotency keys; analysis overwrites partitions.
- **Observability:** served-variant match rate, impression loss per arm, SRM
  p-values, trigger rate, guardrail dashboards, judged@10 and rater agreement.
- **Testing:**
  - Unit tests for NDCG, MRR and recall (the practice module).
  - Contract tests for the impression schema.
  - A/A tests and synthetic-effect injection.
  - Chaos tests: kill the config service; drop impressions in one arm and
    check that the SRM check fires.
- **Cost drivers:** raw impressions (37.3 TB per 90 days before compression),
  daily analysis compute and rater hours (2,000 at first, then about 167 a
  month).

## Interviewer follow-ups

1. **"Offline NDCG rose 2%, but the A/B is flat. Why?"** Check in order:
   - **Power:** was the test sized for this effect? A ranker that changes few
     results needs triggered analysis.
   - **Coverage:** does the judged set's head, torso and tail mix match
     traffic, and is the candidate's judged@10 high?
   - **Visibility:** mobile shows about 4 results above the fold, so NDCG@10
     rewards positions shoppers rarely see. Use NDCG@4 for mobile.
   - **What judgments miss:** price, delivery speed and availability drive
     purchases.
   - **Latency or fallbacks** offsetting the quality gain (section 13).

   Don't launch on the offline result alone, and don't discard it either:
   fix the measurement.
2. **"How do you know raters are reliable?"** Gold questions with known
   answers, 20% double judging with weighted kappa, adjudication of
   disagreements, per-rater accuracy tracking and recalibration whenever the
   guidelines change.
3. **"Why not use clicks as labels?"** Position, presentation and trust bias,
   plus clicks that aren't satisfaction. Use clicks weighted by inverse
   propensity from randomized swaps, prefer carts and purchases where volume
   allows, and validate against judgments.
4. **"Randomize by search or by visitor?"** By visitor. Purchases happen per
   visitor, one visitor's searches are correlated, and switching rankers
   mid-session confuses shoppers. Search-level randomization is fine for
   interleaving, with variance clustered by visitor.
5. **"R8 adds 1.2% conversion but 15 ms of p99. Do you launch?"** The
   pre-registered guardrail is 10 ms, so not as it is. Make R8 cheaper
   (distill it, score fewer candidates, drop slow features), or take an
   explicit exception to the launch review backed by a slowdown experiment
   that prices 15 ms. Never quietly relax the guardrail.
6. **"How long do you run, and can you stop early?"** 14 days, from the power
   calculation, covering two weekly cycles. Peeking daily at a fixed-horizon
   p-value inflates false positives. Stopping early for a win needs a
   sequential design planned up front; stopping for harm is always allowed.
7. **"How do you evaluate a new embedding model?"** Offline: ANN recall@100
   against exact search on the new index (fidelity), NDCG and MRR on the judged
   set (relevance) and the identifier golden set. Then H05's shadow and canary,
   run as an experiment in the `serving-bundle` layer where the arm is the
   whole manifest, so vector spaces never mix.
8. **"You see an SRM. What now?"** Don't read the metrics. Localize it by stage
   and segment, find the cause (error paths that skip logging, redirects, bot
   filters, caching), fix it, then restart with a new salt or exclude the bad
   period for both arms.
9. **"How do you prevent p-hacking?"** Pre-registration, one primary metric,
   false-discovery-rate control for secondary metrics, A/A calibration and a
   launch review that checks the pre-registered plan.
10. **"How does H06 get training labels from this?"** It joins impressions to
    outcomes by `ranking_id`, weights clicks by inverse propensity, excludes
    sponsored slots and degraded rankings, and uses the feature values logged
    at serve time.

## Two-minute spoken close

> "I separate three questions: is the ranking better, is it as fast and
> available, and does it change shopper behavior? Offline, I use a stratified
> judged set of 5,000 queries graded 0 to 3, double-judged for agreement, and
> compute NDCG@10 and MRR on a pinned index and eligibility snapshot. ANN
> recall is fidelity to exact search, not relevance: an index can return
> exactly the true nearest neighbors and still score an NDCG of 0.38.
>
> Online, the gateway hashes visitors into 10,000 buckets per layer. The arm
> is a whole serving manifest, cache keys include it, and every served ranking
> logs one impression with a `ranking_id` that clicks, carts and purchases
> join to. At a 5% conversion baseline, a 1% relative effect needs about 3
> million visitors per arm, and because R8 changes rankings for only 40% of
> visitors, we run 20/20 for 14 days with triggered analysis and CUPED.
>
> Every scorecard starts with an SRM check; with a mismatch there's no result.
> A launch is blocked by p99 more than 10 ms worse, errors up 0.1 points, zero
> results up 0.2 points or a revenue drop. Severe regressions stop the arm
> automatically in about 16 minutes, and rollback is one config write back to
> the current production manifest. Clicks become training labels only after
> position debiasing, and interleaving screens candidates before they spend
> A/B traffic."
