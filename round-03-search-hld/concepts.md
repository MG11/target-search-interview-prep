# Round 3 search fundamentals

> **Provenance:** ENGINEERING SYNTHESIS and supplemental technical knowledge,
> written for practice. None of these concepts is a reported interview
> question. Where engine behaviour matters, the note names the engine, because
> behaviour differs across engines and versions; check the docs for the version
> you run. The Elastic filtered-kNN notes come from official docs read on
> 21 Dec 2026 ([R3-S14, R3-S15](sources.md#official-and-public-engineering-context)).

Every concept follows the same seven steps: definition, how it works, why it's
needed, an example, trade-offs, alternatives and a spoken interview answer.
The examples reuse the shared assumptions from the eight answers:

- 10M variants on 8 shards (1.25M per shard)
- 768-dimensional embeddings
- 10k peak QPS with 30% cache hits
- one 200 ms deadline per request

| Concept | Where it carries weight | Deeper root answer |
|---|---|---|
| [C1 Postings lists and analyzers](#c1-postings-lists-and-analyzers) | H01 identifiers and multi-fields; H07 prefixes | None |
| [C2 BM25 scoring](#c2-bm25-scoring) | H01 lexical branch | [T02](../questions/T02-hybrid-search.md) |
| [C3 Embeddings, similarity and ANN indexes](#c3-embeddings-similarity-and-ann-indexes) | H01, H02, H05 | [T02](../questions/T02-hybrid-search.md), [T07](../questions/T07-search-migration.md) |
| [C4 Reciprocal rank fusion](#c4-reciprocal-rank-fusion) | H01 fusion | [T02](../questions/T02-hybrid-search.md) |
| [C5 Facets and bitmaps](#c5-facets-and-bitmaps) | H01 facets, H02 eligibility, H07 sketches | None |
| [C6 Refresh, flush and segment merges](#c6-refresh-flush-and-segment-merges) | H03 freshness, H05 generations | [T07](../questions/T07-search-migration.md) |
| [C7 Kafka ordering, offsets and transactions](#c7-kafka-ordering-offsets-and-transactions) | H03, H07, H08 logging | [T03](../questions/T03-kafka-correctness.md), [T04](../questions/T04-kafka-streams.md), [T05](../questions/T05-consumer-lag.md) |
| [C8 JVM concurrency and cancellation](#c8-jvm-concurrency-and-cancellation) | H04 fan-out, H06 feature fetch | [J02](../questions/J02-jvm-concurrency.md) |
| [C9 Resilience patterns](#c9-resilience-patterns) | H04, H06 fallbacks | [T08](../questions/T08-tail-latency.md), [T06](../questions/T06-redis.md) |
| [C10 Ranking and retrieval metrics](#c10-ranking-and-retrieval-metrics) | H08, H02 recall, H05 gates | None |

## C1. Postings lists and analyzers

**1. Definition.** An inverted index maps each term to a *postings list*: the
sorted IDs of the documents that contain it, optionally with term frequencies
and positions. An *analyzer* decides what the terms are. It runs character
filters, then a tokenizer, then token filters such as lowercasing, ASCII
folding, stemming and synonyms.

**2. How it works.**

- **Index time:** each field's analyzer turns text into tokens. Each Lucene
  segment stores a compressed term dictionary that points at compressed
  postings blocks with skip data.
- **Query time:** the query text goes through the field's search analyzer.
  - An AND walks the shortest postings list and skips ahead in the others.
  - An OR merges lists. Top-k pruning (block-max WAND or MaxScore in Lucene)
    skips documents that can't reach the top k, which is why exact total hit
    counts cost extra.
- **Positions** answer phrase queries.
- **Doc values** are a separate columnar store per document. They serve
  sorting, facets and range checks; postings serve matching.

**3. Why it's needed.** Scanning 1.25M documents per shard for every query
isn't feasible at 10k QPS. Exact tokens such as identifiers, brands, sizes and
model numbers need exact matching that embeddings don't guarantee. The analyzer
decides recall and precision before any ranking runs.

**4. Example.** Index one title several ways (multi-fields):

| Field | Analyzer | `Nike Men's Running Shoes, Size 8` becomes |
|---|---|---|
| `title` | Standard tokenizer, possessive removal, lowercase, English stemmer | `nike`, `men`, `run`, `shoe`, `size`, `8` |
| `title.exact` | Standard tokenizer, lowercase | `nike`, `men's`, `running`, `shoes`, `size`, `8` |
| `identifiers` | Keyword with a normalizer that lowercases and removes separators | `123-45-6789` and `123456789` both become `123456789` |

- The query `running shoe` analyzes to `run`, `shoe` and matches `title`.
- Boosting `title.exact` rewards exact wording.
- A pasted identifier is one exact term lookup that never depends on stemming
  or vectors (H01's identifier route).
- Search-time synonyms (couch ↔ sofa) can change without a reindex.
  Index-time synonyms are baked into postings, so changing them needs a
  reindex.

**5. Trade-offs.**

- Stemming raises recall but can merge distinct words. The Porter stemmer maps
  both "university" and "universe" to `univers`.
- Extra multi-fields and n-grams enlarge the index. Keep n-grams to short
  fields.
- Changing an index-time analyzer means a new index generation
  ([H05](individual-solutions/H05-zero-downtime-migration.md)), because
  existing postings were built with the old one.

**6. Alternatives.**

- Keyword fields for identifiers and facet values.
- A precomputed prefix table (H07's choice), edge n-grams or an FST completion
  suggester for type-ahead.
- Learned sparse expansion (for example SPLADE) adds related terms into
  ordinary postings.
- Dense vectors ([C3](#c3-embeddings-similarity-and-ann-indexes)) for
  paraphrase.

**7. Interview answer.**

> "An inverted index stores, for each term, the sorted list of documents
> containing it, so a query intersects a few compressed lists instead of
> scanning. The analyzer is a product decision. I index titles twice, stemmed
> for recall and unstemmed for precision, and identifiers as normalized
> keywords, so a pasted item number never depends on stemming or vectors.
> Synonyms go at search time so they can change without a reindex."

## C2. BM25 scoring

**1. Definition.** BM25 is a lexical relevance score. For each query term,
rarer terms count more (IDF), repeats help with diminishing returns (term
frequency saturation), and long fields are normalized.

**2. How it works.**

```text
score(D, Q) = sum over query terms t of
              IDF(t) × f(t, D) × (k1 + 1) / (f(t, D) + k1 × (1 − b + b × |D| / avgdl))

IDF(t)      = ln(1 + (N − n + 0.5) / (n + 0.5))         (Lucene's form)
f(t, D)     = occurrences of t in the field
|D|, avgdl  = field length and average field length
N, n        = documents, and documents containing t
defaults    = k1 = 1.2, b = 0.75
```

- **`k1` sets saturation:** the frequency factor can never exceed
  k1 + 1 = 2.2.
- **`b` sets length normalization:** 0 ignores length; 1 normalizes fully.
- **Lucene 8 and later drop the constant (k1 + 1)** from the numerator. That
  scales every score equally and doesn't change order.
- **Fields are scored separately and combined,** with boosts such as
  `title^3`. Cross-field scoring treats several fields as one.
- **Statistics are per shard by default.** Deleted documents still count until
  a merge removes them. Elasticsearch's `dfs_query_then_fetch` gathers global
  statistics first, at the cost of an extra round trip.

**3. Why it's needed.** It's a strong baseline that needs no training: cheap,
explainable and good at rare exact tokens such as model numbers, where
embeddings are weak. It also gives a crisp match set, which kNN doesn't.

**4. Example.** One shard has N = 1.25M documents.

- `loveseat` appears in n = 1,250 of them:
  IDF = ln(1 + 1,248,750.5 / 1,250.5) = **6.91**.
- `sofa` appears in n = 62,500: IDF = ln(1 + 1,187,500.5 / 62,500.5) = **2.996**.

For the query `sofa loveseat`:

| Title field | Frequency factor | Score |
|---|---|---|
| A: `loveseat` once, average length | 1 × 2.2 / (1 + 1.2) = 1.000 | 6.91 × 1.000 = **6.91** |
| B: `sofa` twice, average length | 2 × 2.2 / (2 + 1.2) = 1.375 | 2.996 × 1.375 = **4.12** |
| C: `sofa` once, twice the average length | 2.2 / (1 + 1.2 × 1.75) = 0.710 | 2.996 × 0.710 = **2.13** |
| D: `sofa` ten times (stuffed) | 22 / 11.2 = 1.964 | 2.996 × 1.964 = **5.88** |

The rare term dominates. Saturation keeps the stuffed title D below one honest
`loveseat`. These scores are query-specific and unbounded, so they can't be
added to cosine similarities ([C4](#c4-reciprocal-rank-fusion)).

**5. Trade-offs.**

- No semantics: "couch" doesn't match "loveseat" without synonyms or vectors.
- Length normalization can bury long but relevant descriptions. Tune `b` per
  field.
- Uneven routing (for example by `parent_id` with skewed categories) makes
  per-shard IDF differ, so the same document can score differently on
  different shards.
- Field boosts are manual until learning to rank replaces them.

**6. Alternatives.**

- BM25F or cross-field scoring for multi-field documents.
- Learned sparse retrieval.
- Dense retrieval for paraphrase.
- In practice BM25 usually stays as a feature inside a learned ranker.

**7. Interview answer.**

> "BM25 rewards rare terms through IDF, gives diminishing returns for repeats
> through k1, and normalizes length through b. It's my no-training baseline
> and the branch that guarantees exact-token matches. Its scores are
> unbounded and query-specific, so I fuse it with vectors by rank, not by
> adding scores."

## C3. Embeddings, similarity and ANN indexes

**1. Definition.** An embedding model maps text or images to a dense vector, so
that semantically similar items are close together. Similarity is cosine, dot
product or Euclidean (L2) distance. An approximate nearest neighbour (ANN)
index finds close vectors without comparing against every vector.

**2. How it works.**

- **Similarity:** for unit-length vectors, dot product equals cosine, and
  ‖a − b‖² = 2 − 2 cos(a, b). All three give the same order, so normalize once
  at write time.
- **Exact kNN** over 10M × 768 costs 7.68 billion multiply-adds per query.
  That's fine for a few thousand eligible candidates
  ([H02](individual-solutions/H02-filtered-vector-retrieval.md)), but not for
  the whole corpus at 10k QPS.
- **HNSW** is a layered proximity graph.
  - Search descends greedily from a sparse top layer, then runs a best-first
    search on the bottom layer with a candidate list of size `ef_search`.
  - `M` sets links per node (2M on the bottom layer); `ef_construction` sets
    build quality.
  - Inserts are incremental. Deletes are usually masked until a merge or
    rebuild.
- **Partition-based indexes (IVF, ScaNN):**
  - k-means splits vectors into partitions ("leaves"), and a query scores only
    the closest few.
  - Candidates are scored with compressed vectors, then the best are rescored
    at full precision. ScaNN's anisotropic quantization targets inner-product
    accuracy.
  - Partitions need retraining as data drifts.
- **Quantization:** int8 cuts vector memory by 4×. Rescoring the top
  candidates with float32 recovers most of the precision.
- **Per-segment search:** Lucene-based engines search each segment's graph and
  merge the results, so many small segments mean more graph searches
  ([C6](#c6-refresh-flush-and-segment-merges)).
- **Filters:** in Elastic's documented example, a filter inside the kNN clause
  is pre-filtering, while an enclosing `bool` filter is post-filtering.
  Restrictive filters can cost more graph exploration, and Lucene may score the
  eligible documents in a segment directly instead. This isn't a guarantee for
  every engine.

**3. Why it's needed.** Vocabulary mismatch. "comfy couch for small apartment"
should find loveseats that never say "couch". Embeddings also help with
descriptive, multilingual and image queries.

**4. Example.** Memory for 10M × 768 vectors (H01):

| Item | Calculation | Size |
|---|---|---|
| float32 vectors | 10M × 768 × 4 B | 30.72 GB |
| int8 vectors | 10M × 768 × 1 B | 7.68 GB |
| HNSW bottom-layer links, M = 16 | 10M × 32 links × 4 B | 1.28 GB |
| int8 plus graph, per shard of 8 | (7.68 + 1.28) / 8 | about 1.12 GB per replica |

Keep float32 on disk for rescoring and serve int8 from RAM. Add a dedicated
vector store only when the signals in
[H01](individual-solutions/H01-hybrid-product-search.md) say so: hundreds of
millions of vectors, re-embedding churn the engine's merges can't absorb,
algorithms the engine lacks, or a shared vector platform. H01 revisits the
question above 50M vectors or 5k vector writes per second. Otherwise stay in
the engine that already applies the filters.

**5. Trade-offs.**

- Approximate by design. Recall is measured against exact kNN, which isn't
  relevance ([C10](#c10-ranking-and-retrieval-metrics)).
- Memory-heavy, and slow to build at full quality.
- A new model needs every document re-embedded, and two vector spaces must
  never be mixed in one request
  ([H05](individual-solutions/H05-zero-downtime-migration.md)).
- Weak on identifiers, exact numbers and rare tokens.
- kNN always returns k neighbours, even for nonsense queries.
- HNSW versus ScaNN-style indexes depends on the data and filters. Compare
  them at equal filtered recall, p99, update cost and memory (H02).

**6. Alternatives.**

- Exact scoring for small or highly filtered sets.
- Lexical search with synonyms.
- Learned sparse retrieval, which fits an inverted index.
- A cross-encoder reranker, which improves order but doesn't retrieve.

**7. Interview answer.**

> "Embeddings put semantically similar items close together, and ANN finds
> neighbours without comparing against all 10 million. With HNSW I tune M and
> ef_search; with partition indexes, the leaves searched. I quantize to int8 and
> rescore with float32, which takes us from 31 GB to under 9 GB with the graph.
> I treat recall against exact kNN as a floor, judge relevance with NDCG, and
> never let vectors handle identifiers or eligibility alone."

## C4. Reciprocal rank fusion

**1. Definition.** Reciprocal rank fusion (RRF) merges ranked lists using only
ranks:

```text
RRF(d) = sum over lists i of  w_i / (k + rank_i(d))
```

Ranks start at 1. A document missing from a list contributes 0. k = 60 is the
common default, from the original RRF paper (Cormack, Clarke and Büttcher,
SIGIR 2009).

**2. How it works.**

1. Each branch returns its top N after the same eligibility filters, for
   example 200 lexical and 200 ANN.
2. Deduplicate by `variant_id` and sum the contributions.
3. Sort descending, breaking ties by `variant_id`. Deterministic order keeps
   pagination and caching stable.
4. Collapse variants to their parent, keeping the best score.
5. Send the top few hundred to the reranker.

`k` sets how flat the curve is:

- With k = 60, rank 10 earns 1/70 = 0.0143, only 13% less than rank 1's
  1/61 = 0.0164. Rank 100 earns 1/160, 38% of rank 1.
- With k = 1, rank 1 earns 0.5 and rank 10 earns 0.091: the top dominates.

**3. Why it's needed.** BM25 scores are unbounded and query-specific. Cosine
similarities cluster in a narrow, model-specific band. Adding raw scores lets
one branch dominate unpredictably. Ranks are comparable without calibration.

**4. Example.** From H01, with k = 60 and equal weights:

| Doc | Lexical rank | Vector rank | RRF score |
|---|---|---|---|
| A, a two-seat sofa | 1 | 5 | 1/61 + 1/65 = **0.031778** |
| C, a compact loveseat | none | 1 | 1/61 = **0.016393** |
| B, a sofa cover | 2 | none | 1/62 = **0.016129** |

A document found by both branches rises. The lexically relevant but
semantically wrong sofa cover falls.

**5. Trade-offs.**

- Ignores score gaps: a barely relevant rank-1 result earns the same as a
  perfect one.
- Depends on depth N. Anything past N earns 0, so use comparable depths.
- Weights need tuning per query class. Identifier queries skip ANN; descriptive
  queries weight it more (H01's routing).
- It's a first stage, not the final ranking.

**6. Alternatives.**

- Normalized score blending (per-query min-max or z-score, then a weighted
  sum). It can beat RRF once calibrated, but it's brittle across query types.
- Learned fusion: a ranker with both scores and ranks as features.
- A cross-encoder over the union of candidates.

**7. Interview answer.**

> "BM25 and cosine scores live on different scales, so I fuse by rank:
> each document gets w over 60 plus its rank, summed across branches. It needs
> no calibration and rewards documents both branches find. It ignores score
> gaps, so it's only stage one; a reranker decides the final order."

## C5. Facets and bitmaps

**1. Definition.** A facet is a count of matching documents per attribute value
(brand, size, price band, in stock nearby) over the current result set. A bitmap
represents a set of document ordinals: filters become AND and OR operations,
and counts become population counts.

**2. How it works.**

- **Roaring bitmaps** split 32-bit ordinals by their high 16 bits into
  containers. Each container is whichever is smaller:
  - an array of up to 4,096 sorted 16-bit values (2 B each)
  - a 65,536-bit bitmap (8 KB)
  - a list of runs
  AND and OR work container by container.
- **Filter caching:** engines cache filter bitsets per segment (Lucene's query
  cache), so a repeated `category = running shoes` is cheap.
- **Counting:** iterate the matching documents and read each value from doc
  values. For low-cardinality fields, intersect the result bitmap with one
  bitmap per value.
- **Disjunctive facets:** when the shopper selects brand = Nike, count the brand
  facet with every filter except brand, so other brands still show counts.
  Every other facet uses all filters. In Elasticsearch that's a `post_filter`
  plus per-facet filter aggregations.

**3. Why it's needed.** Hard filters (price, size, availability) and facet
counts run on almost every product search. H02's whole plan depends on knowing
how many documents are eligible, and a bitmap AND gives that count exactly.

**4. Example.** From H02, for running shoes under ₹5,000, size 8, near me:

- **Filter shares (assumed independent):** price ≤ 5,000 is 60%, size 8 is
  10%, and in stock at one of 5 nearby stores is 50%. That's 3% jointly, or
  1,500 eligible running shoes.
- **Measure, don't multiply:** size and price correlate, so the planner uses
  the bitmap AND's real cardinality, not the product of shares.
- **Store bitmaps:** each store's availability bitmap holds about 100,000
  in-stock variants × 2 B ≈ 200 KB. "Near me" is the OR of 5 store bitmaps.
- **The planner's decision:** the eligible count per shard chooses filtered
  ANN, bounded expansion or exact scoring.

**Short sketch notes (H07):**

- **HyperLogLog** estimates distinct counts from the longest run of leading
  zeros in hashed values, per register. Its standard error is about 1.04/√m.
  - H07 uses p = 11: 2,048 six-bit registers, 1,536 B and about 2.3% error.
  - HLLs merge by taking the register-wise maximum, so partition sketches
    combine cleanly.
- **Count-Min** keeps d rows of w counters. Each event increments one counter
  per row, and the estimate is the minimum across rows.
  - It never undercounts. With probability at least 1 − δ it overcounts by at
    most εN, when w = ⌈e/ε⌉ and d = ⌈ln(1/δ)⌉.
  - H07 uses ε = 0.0001 and δ = e⁻⁵: w = 27,183, d = 5, about 544 KB. With
    N = 500,000 the error is at most 50 searches.
  - It estimates counts but doesn't say which keys are heavy, so pair it with a
    candidate table or Space-Saving.
- **Space-Saving** keeps m counters. When a new key arrives and the table is
  full, it replaces the key with the smallest count and sets the new count to
  that minimum + 1. Every key with frequency above N/m is guaranteed to be in
  the table.

**5. Trade-offs.**

- Exact counts over huge result sets cost CPU. Display "1,000+" where precision
  doesn't matter.
- With hybrid results, define which set is counted. H01 counts over its
  defined result set; counting ANN neighbours gives unstable numbers.
- Numeric ranges need bucketed bitmaps or a points (BKD) index, not one bitmap
  per price.
- Store bitmaps per shard cost memory and need a freshness watermark (H02's
  p99 ≤ 30 s).

**6. Alternatives.**

- Precomputed category-level counts: cheap, but wrong once filters apply.
- Sampled approximate counts.
- Points (BKD) indexes for numeric ranges.
- Columnar OLAP stores for analytics-grade counting.

**7. Interview answer.**

> "Filters are set intersections, so I keep them as roaring bitmaps per shard:
> one per category, size and store's availability. ANDing them gives the exact
> eligible count, which drives the retrieval strategy, and population counts
> give facets. For a selected facet I count it without its own filter so the
> other values stay visible. For streams I use sketches: HyperLogLog for
> distinct users and Count-Min with a candidate table for heavy hitters."

## C6. Refresh, flush and segment merges

**1. Definition.** Lucene-based engines write immutable segments.

- **Refresh** makes recent writes searchable by opening a new segment.
- **Flush** (a Lucene commit) makes segments durable on disk and trims the
  write-ahead log.
- **Merges** combine small segments into larger ones and physically remove
  deleted documents.

**2. How it works** (Elasticsearch terms; Solr's soft commit is the visibility
step and its hard commit the durability step):

- **Write:** a write goes to an in-memory buffer and the translog. With the
  default `index.translog.durability: request`, the translog is fsynced before
  the write is acknowledged, so an acknowledged write survives a crash.
- **Refresh:** the default interval is 1 s. Unless the interval is set
  explicitly, Elasticsearch skips scheduled refreshes on shards that haven't
  been searched for 30 s.
  - That's why search is *near* real time: a write becomes visible at the next
    refresh, not when it's acknowledged.
  - A real-time GET by ID can read the latest version before a refresh.
- **Flush:** commits segments with fsync and starts a new translog generation.
  After a restart, only the translog after the last commit is replayed.
- **Updates are a delete plus an add.** The old document is marked deleted in a
  live-docs bitmap and still occupies space, and counts in term statistics,
  until a merge.
- **Merges:**
  - The tiered merge policy rewrites groups of similar-sized segments in the
    background.
  - A merged vector segment needs its own graph, so merging vector data is
    CPU-heavy.
  - Force-merge only indexes that no longer take writes, such as a finished
    generation before cutover (H05).

**3. Why it's needed.** Immutable segments allow lock-free concurrent reads,
compression and per-segment caches. The refresh interval trades freshness
against indexing throughput and segment count.

**4. Example** (H03):

- **Fast lane:** refresh every 1 s. An acknowledged price change is searchable
  about a second later. The end-to-end inventory target (p99 ≤ 30 s) is
  dominated by the pipeline, not the refresh.
- **Where stock lives:** H03 compares 5,000 reindexes per second of 5 KB
  documents (25 MB/s of rewritten documents, plus deletes for merges to clean
  up) with about 1,000 small bitmap deltas per second. That's why per-store
  stock lives in bitmaps.
- **Backfills:** raise the refresh interval during a backfill, but not on the
  fast lane. H05 loads a new, not-yet-serving generation with refresh off and
  0 replicas, then allocates replicas and restores the 1 s refresh before
  verification and shadow traffic.
- **Monotonic writes:** writes use `version_type=external_gte`, so the engine
  rejects older versions and replays are harmless.

**5. Trade-offs.**

- A shorter refresh is fresher but creates many small segments. That means
  more merge I/O, slower queries (especially kNN, which searches each segment)
  and lower indexing throughput.
- Merge storms hurt p99, so throttle merges.
- Deletes inflate the index until merged.

**6. Alternatives.**

- Segment replication (OpenSearch): replicas copy segment files from the
  primary instead of reindexing every document. That lowers replica CPU but
  adds some visibility lag.
- In-place or partial updates for numeric fields where the engine supports
  them (H03's evolution).
- Keep fast-changing data out of documents: bitmaps, side stores or hydration.

**7. Interview answer.**

> "Writes are durable in the translog when acknowledged but searchable only
> after a refresh opens a new segment, by default every second. Updates are a
> delete plus an add, so high-churn fields such as per-store stock don't belong
> in the document. I keep them in bitmaps. I raise the refresh interval for
> backfills, never for the fast lane, and watch merges because they hit p99,
> especially for vector segments."

## C7. Kafka ordering, offsets and transactions

**1. Definition.** Kafka stores each topic partition as an ordered, append-only
log. Order is guaranteed only within a partition. Consumers track their
position as a committed offset per partition. Transactions let a producer write
to several partitions and commit consumer offsets atomically.

**2. How it works.**

- **Keys:** the default partitioner hashes the key, so all of a key's events go
  to one partition, as long as the partition count doesn't change. Adding
  partitions remaps keys, so size partitions up front or migrate to a new
  topic.
- **Idempotent producer** (on by default since Kafka 3.0): the broker discards
  duplicate retries using a producer ID and per-partition sequence numbers, and
  keeps order with up to 5 in-flight requests.
- **Offsets:**
  - Commit after processing for at-least-once (a crash replays).
  - Commit before processing for at-most-once (a crash loses data).
  - Lag is the log-end offset minus the committed offset.
- **Transactions:**
  - A transactional producer writes its outputs and calls
    `sendOffsetsToTransaction` in one transaction.
  - Consumers with `isolation.level=read_committed` see only committed data.
  - A restarted instance with the same `transactional.id` bumps the epoch and
    fences the old one.
  - Kafka Streams wraps this as `processing.guarantee=exactly_once_v2`,
    including state-store changelogs. Its default commit interval is 100 ms
    under exactly-once, against 30 s under at-least-once.
- **The boundary:** exactly-once covers Kafka-to-Kafka only. A write to
  Elasticsearch, Redis or a database is outside the transaction.
- **Rebalancing:** cooperative-sticky assignment and static membership reduce
  stop-the-world rebalances. A group can't have more active consumers than
  partitions.

**3. Why it's needed.** Search indexing consumes independent authorities
(catalog, price, inventory). Each must apply in order per item and survive
crashes without losing or regressing data.

**4. Example** (H03): a crash after the sink write but before the offset
commit.

1. The index writer reads projection seq 2 for V123 and writes it with
   `version_type=external_gte`.
2. The pod dies before committing the offset.
3. The replacement reads seq 2 again and rewrites it. An equal version
   overwrites with identical content; an older version would be rejected.

The result is effectively-once *state*, not exactly-once delivery.

- Separate versions per authority stop an older catalog event from overwriting
  newer inventory.
- Tombstones win over updates.

**Lag** (the R3-S07 follow-up) grows when arrivals outpace processing. A
partition receiving 2,000 events/s with a consumer doing 1,500/s gains 500/s,
which is 30,000 events per minute. Find the real bottleneck, usually the sink
(bulk size, refresh, merges, 429 responses). Then add consumers up to the
partition count, apply backpressure, and keep fast and bulk lanes separate.

**5. Trade-offs.**

- More partitions mean more parallelism, but also more files, slower failovers
  and costlier rebalances.
- Transactions add commit latency. `read_committed` consumers wait behind open
  transactions at the last stable offset.
- Key ordering makes a hot key a hot partition. Split hot keys only when
  per-key order doesn't matter.

**6. Alternatives.**

- At-least-once with idempotent, versioned sinks. Often simpler, and enough.
- Transactional outbox plus CDC for database-originated events.
- Pulsar, Kinesis or Pub/Sub with ordering keys.
- Flink with two-phase-commit sinks, where the sink supports transactions.

**7. Interview answer.**

> "Kafka orders only within a partition, so I key by item ID. Exactly-once v2
> makes Kafka-to-Kafka processing atomic, but the search engine is outside it,
> so a crash after the write and before the offset commit replays. I make that
> harmless: per-authority versions, external_gte writes and tombstones that
> win. That's effectively-once state, which is the guarantee that matters."

## C8. JVM concurrency and cancellation

**1. Definition.** How a Java or Kotlin service runs many requests at once
(thread pools, event loops, futures, virtual threads, coroutines), and how it
stops work that no longer matters (cancellation and deadlines).

**2. How it works.**

- **Interrupts are cooperative.** `Thread.interrupt()` sets a flag. Blocking
  calls that honour it throw `InterruptedException`; CPU loops must check it.
- **`CompletableFuture.cancel(true)` doesn't interrupt.** The Javadoc says the
  flag has no effect: the future completes while the work keeps running.
  `orTimeout` and `completeOnTimeout` behave the same way.
- **Cancel at the RPC layer.** gRPC deadlines travel in `grpc-timeout`.
  Cancelling the call or its `Context` tells the server, which should check
  `Context.isCancelled()` in scoring loops.
- **Never block an event loop.** Blocking clients run on bounded executors, one
  per dependency, which act as bulkheads.
- **Virtual threads** (Java 21) make blocking cheap but add no cancellation.
  On JDK 21 to 23, blocking inside `synchronized` pins the carrier thread; JDK
  24 removed most of that pinning.
- **Kotlin coroutines:**
  - Cancellation is cooperative, at suspension points.
  - `withTimeout` doesn't stop a blocking call unless it's wrapped in
    `runInterruptible`.
  - `supervisorScope` keeps an optional child's failure from cancelling its
    siblings.
  - Never swallow `CancellationException`.
- **Structured concurrency** (`StructuredTaskScope`) was a preview API through
  JDK 25. Check its status in your JDK.
- **Safe publication:** share immutable snapshots, such as the active index
  generation, through a `volatile` field or `AtomicReference`. Use
  `ConcurrentHashMap` and `LongAdder` for hot counters.

**3. Why it's needed.** One search fans out to 16 or more calls under a
200 ms deadline. Work that continues after the deadline holds threads,
connections and CPU that new requests need. That's how a slow dependency turns
into a cascading failure.

**4. Example** (H04's timeline):

- The API starts 16 shard calls with about 50 ms each.
- At t = 50 ms, ANN shard 5's primary hasn't answered (its p95 is about 25 ms),
  so the API sends a hedge to another replica with the remaining budget.
- The hedge answers at 60 ms. The API cancels the primary call, and the server
  sees `Context.isCancelled()` and stops scoring.
- Without the cancel, the primary would keep scoring for a response nobody
  reads.

**5. Trade-offs.**

- **Callbacks and reactive code** use few threads but are hard to debug.
- **Virtual threads** keep code simple, but unbounded concurrency moves the
  queue into the dependency, so bulkheads are still needed.
- **Coroutines** are structured but only as cancellable as their suspension
  points.
- **Allocation per request drives GC pauses,** which land in p99. Choose and
  measure the collector (G1 with a pause target, or ZGC) under load.

**6. Alternatives.**

- Reactive libraries (Reactor) with `timeout` and cancellation signals.
- Per-dependency thread pools instead of semaphores, for blocking clients.
- Process-level isolation for very risky dependencies.

**7. Interview answer.**

> "Cancellation on the JVM is cooperative, and CompletableFuture.cancel
> doesn't interrupt anything. So I propagate one deadline through gRPC, give
> each call the remaining budget, and cancel at the RPC layer so the server
> stops scoring. Blocking clients get bounded per-dependency executors, and
> event loops never block. Virtual threads make blocking cheap but don't
> remove the need for deadlines or bulkheads."

## C9. Resilience patterns

**1. Definition.** Patterns that keep a service useful when its dependencies
are slow, failing or overloaded, and that stop one failure from spreading.

**2. How it works.** The settings come from H04.

| Pattern | Mechanism | Search-serving setting |
|---|---|---|
| Deadline propagation | One absolute deadline; each call gets the remaining time minus a reserve | 200 ms end to end; shard calls about 50 ms |
| Bulkhead | Bounded concurrency per dependency, by semaphore or pool | ANN limit 96 in flight per pod; about 47 expected |
| Circuit breaker | Opens on error or slow-call rate, fails fast, probes when half-open | Per dependency, each with a fallback |
| Retry with a budget | At most one retry, only for idempotent reads with time left | Only if remaining time > 2 × the dependency's p50; at most 10% of calls |
| Hedging | Second request to another replica after p95; cancel the loser | After about 25 ms; at most 5% extra (5,600 RPC/s on 112,000) |
| Load shedding | Reject early when queues or latency exceed limits, by priority | Adaptive concurrency limit per pod; bots and deep pages shed first |
| Graceful degradation | Classify each dependency as mandatory, degradable or optional | Eligibility and the recall blocklist mandatory; lexical mandatory for identifiers; ANN, reranker and extra facets optional; price and stock hydration degradable |
| Outlier ejection | Remove replicas with high error or latency from rotation | Eject a replica at 3× its peers' p99 for 30 s; at most 20% ejected |
| Backpressure | Bounded queues and write checks | Honour Netty channel writability for slow clients |
| Cache resilience | Stale-while-revalidate, request coalescing | Partial responses cached only 10 s, with their mode; never as complete |

**3. Why it's needed.**

- **Tail amplification:** with 8 shards each slow 1% of the time,
  P(at least one slow) = 1 − 0.99⁸ ≈ 7.7%. The shard p99 becomes roughly the
  request's p92.
- **Cache loss:** with 30% hits, losing the cache raises origin traffic from
  7,000/s to 10,000/s, which is 43% more.
- **Retry storms:** three naive retries can quadruple load on a dependency
  that's already failing.

**4. Example.** H04's P0 rules:

- Declare a P0 when success is below 95% for 5 minutes, p99 is above 1 s for
  5 minutes, or any ineligible item (such as a recalled product) is shown.
- The Lead acts as incident commander: decides, doesn't debug.
- At T+10, mitigate before diagnosing: roll back a correlated change, use kill
  switches for optional branches, shed bots, or fail over the region.
- A mandatory failure returns an honest error. If an identifier isn't found
  while some shards are unavailable, the response is `503`, never "not found".
- An optional or degradable failure returns a labelled response (`mode`,
  `degraded`, `coverage`), which is never cached as complete.

**5. Trade-offs.**

- Hedging adds load and can deepen overload, so cap it with a budget and turn
  it off when the dependency is saturated.
- Breakers with wrong thresholds flap, and can turn a partial outage into a
  full one.
- Degraded responses hide relevance loss unless measured: track the rate of
  `lexical_only` and partial responses as SLIs.
- Bulkhead sizes need load tests, not guesses.

**6. Alternatives.**

- Adaptive concurrency limits (gradient- or AIMD-based) instead of static
  bulkheads.
- Asynchronous processing through queues where latency allows.
- Client-side least-request or power-of-two-choices load balancing.
- Overprovisioning, which is simple but costs money all year.

**7. Interview answer.**

> "Fan-out turns rare slowness into common slowness: 1 − 0.99 to the 8th is
> almost 8%. So I propagate one deadline, isolate every dependency with its own
> bulkhead and breaker, retry at most once within a budget, and hedge after p95
> with at most 5% extra load. Every branch is mandatory, degradable or
> optional. Mandatory failures return an honest error; degraded responses say
> so and are never cached as complete."

## C10. Ranking and retrieval metrics

**1. Definition.**

- **Offline metrics** score a ranking against judged relevance.
- **ANN recall** measures how faithfully an approximate index reproduces exact
  vector search.
- **Online metrics** measure what shoppers do.
- Latency and availability are separate guardrails, not relevance.

**2. How it works.**

| Metric | Formula | Question it answers |
|---|---|---|
| Recall@k, ANN fidelity | \|ANN top k ∩ exact top k\| / k | Does the index return what exact search would? |
| Recall@k, retrieval | Relevant items in the top k / all judged relevant | Does the candidate stage find the good items? |
| Precision@k | Relevant items in the top k / k | How clean is the page? |
| MRR | Mean over queries of 1 / rank of the first result graded 2 or more | How soon does the first good result appear? Best for identifier and navigational queries |
| DCG@k | Sum over positions i = 1..k of (2^grade − 1) / log2(i + 1) | Graded gain, discounted by position |
| NDCG@k | DCG@k / IDCG@k, where IDCG uses the ideal order of all judged items | Comparable across queries, 0 to 1 |
| Online | CTR, add-to-cart, conversion, revenue per visitor, zero-result rate, reformulation | Business effect; needs experiments (H08) |

**3. Why it's needed.** It separates "is the index faithful?" from "are the
results good?", which need different fixes: index parameters versus the model
or ranker. Offline gates are cheap and fast; online experiments measure real
outcomes.

**4. Example.** From H08, for the query "men's running shoes", the judged
grades are A 3, B 3, C 2, D 1 and E 0.

- IDCG@3 = 7 + 4.4165 + 1.5 = 12.9165.

| Ranking | Top 3 | DCG@3 | NDCG@3 |
|---|---|---|---|
| R7 | A, C, E | 7 + 1.8928 + 0 = 8.8928 | **0.6885** |
| R8 | A, B, E | 7 + 4.4165 + 0 = 11.4165 | **0.8839** |
| Vector branch alone | E, A, D | 0 + 4.4165 + 0.5 = 4.9165 | **0.3806** |

- The vector-only ranking scores 0.3806 even with ANN recall@100 of 0.99: the
  index faithfully returns a weak model's neighbours.
- MRR for three queries whose first good result is at positions 1, 2 and 3 is
  (1 + 1/2 + 1/3) / 3 = **0.611**.
- **Experiment sizing:** for a conversion rate p = 0.05 and a 1% relative
  effect (δ = 0.0005), the rule of thumb n ≈ 16 p(1 − p) / δ² gives
  **3.04M visitors per arm**. CUPED with ρ = 0.5 lowers it to about 2.28M.
- **Sample-ratio check:** check the observed split against the planned one
  before reading any metric. A mismatch invalidates the scorecard.

**5. Trade-offs.**

- Judgments are expensive (H08 budgets 2,000 rater hours) and need guidelines
  and agreement checks.
- Unjudged results count as 0, which penalizes a new ranker that surfaces
  them. Pool the judgments from every candidate ranker.
- Clicks are position-biased. Use randomization, interleaving or inverse
  propensity weighting.
- Averages hide segment regressions, which is why H08 also gates per segment.
- Offline gains don't always appear online.

**6. Alternatives.**

- Interleaving (team-draft) detects ranking preference with less traffic, but
  doesn't measure revenue.
- Counterfactual evaluation from logged propensities.
- LLM-assisted labels with a human audit (H08's approach).
- MAP or ERR as alternative offline metrics.

**7. Interview answer.**

> "I keep three questions apart. Is the ANN index faithful? That's recall
> against exact kNN, and it's a floor. Is the ranking good? That's NDCG for
> broad queries and MRR for navigational ones, on judged data. Does it help
> shoppers? That's an A/B test with an SRM check, guardrails and a
> pre-registered metric. Latency and availability are guardrails, never
> evidence of better relevance."
