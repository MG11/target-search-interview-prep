# H01. Hybrid product search: exact SKUs and natural language

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)) and the
> role's hybrid-IR requirement ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
> Public context ([R3-S10, R3-S11 and R3-S13](../sources.md#official-and-public-engineering-context),
> retrieved 21 Dec 2026) informs framing only; it does not describe current
> internal architecture.
>
> - **Dates:** no date asked (original practice).
> - **Reported role, team, location and round:** none.
> - **Missing:** the exact prompt, format and duration.
> - **Assumptions:** every number below is an interview assumption.

**Practice prompt:** design product search for a large retailer that serves
exact identifier lookups, such as an item number or UPC, and natural-language
discovery queries, such as "comfy couch for small apartment". It combines
lexical and vector retrieval and enforces eligibility. It also supports facets,
sorting and pagination.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [Round 3 HLD framework](../framework.md) | Method | The time boxes and 15-section flow every answer follows |
| [C1 Postings lists and analyzers](../concepts.md#c1-postings-lists-and-analyzers) | Concept | The identifier route and the analyzed text fields behind the lexical branch |
| [C2 BM25 scoring](../concepts.md#c2-bm25-scoring) | Concept | Lexical relevance, and why its raw scores can't be added to vector scores |
| [C3 Embeddings, similarity and ANN indexes](../concepts.md#c3-embeddings-similarity-and-ann-indexes) | Concept | The semantic branch, its recall floor and its memory cost |
| [C4 Reciprocal rank fusion](../concepts.md#c4-reciprocal-rank-fusion) | Concept | Merging the lexical and vector lists before reranking |
| [C5 Facets and bitmaps](../concepts.md#c5-facets-and-bitmaps) | Concept | Eligibility filters and facet counts |
| [T01 How a search engine works](../../questions/T01-search-fundamentals.md) | Refresher | An inverted index versus a SQL scan |
| [T02 Lexical plus vector search](../../questions/T02-hybrid-search.md) | Refresher | Hybrid retrieval in short form |
| [Product search HLD](../../01-product-search.md) | Refresher | The repo's earlier product-search design, a familiar starting point |

**Hands-on:** from the repo root, run `python3 -m practice.demo search-hld`. The
`rrf:` line reproduces this answer's fusion table
([what each line shows](../../practice/README.md)).

**Self-check**

1. Why should a pasted SKU never depend on the vector branch?
   ([C1](../concepts.md#c1-postings-lists-and-analyzers))
2. Why fuse the lexical and vector lists by rank instead of adding BM25 and
   cosine scores? ([C2](../concepts.md#c2-bm25-scoring),
   [C4](../concepts.md#c4-reciprocal-rank-fusion))
3. Why is a selected facet counted without its own filter?
   ([C5](../concepts.md#c5-facets-and-bitmaps))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Query mix, identifier formats, eligibility rules, scale and freshness |
| 5-12 | 2-4 | Requirements, SLOs, the latency budget and capacity math |
| 12-20 | 5-7 | Entities, invariants, the API, the filter AST and the index mapping |
| 20-35 | 8-10 | Architecture, component roles, and three example queries on the sequence |
| 35-48 | 11-13 | Shards and replicas, caches and the cursor window, failure modes |
| 48-55 | 14-15 | Consistency and recovery; why not vectors alone; when to add a vector DB |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Why it matters | Assumption if unanswered |
|---|---|---|
| What share of queries are identifiers, short keywords or descriptive phrases? | It sets the routing and how much to spend on vectors | 15% identifier or model number, 60% short keyword, 25% descriptive |
| Which identifiers must resolve exactly? | Exact lookups must never be approximated | Item number (`TCIN 12345678` in examples), 12-digit UPC and dashed department-class-item codes; formats are illustrative |
| What makes an item ineligible? | Eligibility filters are mandatory in every branch | Not sellable, region-restricted, recalled, age-restricted without verification, or unavailable for the chosen fulfilment |
| How fresh must price and stock be? | It decides what the index may serve and what hydration revalidates | Inventory p99 ≤ 30 s, price ≤ 60 s, catalog ≤ 5 min ([H03](H03-near-real-time-indexing.md)) |
| How much personalization? | It changes the cache keys and features | Light: store context plus a ranking feature, no per-user index |
| What sorts and how deep is pagination? | Hybrid sets have no natural global order | Relevance, price ascending/descending, rating and newest; 1,000-result window |
| Which languages? | Analyzer and encoder choice | English first; multilingual encoder later |

**Correctness boundary to say aloud:** "Results are a derived projection and may
be seconds stale. They must never show a policy-ineligible item, and an exact
identifier for an eligible item must always appear first."

## 2. Functional requirements

1. **Exact identifier lookup:** item number, UPC or item code returns that item
   pinned at rank 1, or a product-page redirect hint. It is never approximated.
2. **Keyword search:** includes typo tolerance, stemming, synonyms and
   field-weighted relevance.
3. **Semantic search:** descriptive queries retrieve items with no shared
   vocabulary, for example "couch" retrieving a loveseat.
4. **Filters:** category, brand, price range, size, color, rating and
   availability (ship, pickup or a nearby store).
5. **Facets with counts:** multi-select facets keep counts for sibling values.
6. **Sorts:** relevance, price, rating and newest, each with a deterministic
   tie-break.
7. **Stable pagination:** pages neither duplicate nor skip within a cursor's
   lifetime.
8. **Variant collapse:** one card per parent product, showing the matching
   variant.
9. **Operations:** versioned synonym and boost rules, debug explanations and
   experiment assignment.

Neighbours deliberately left to other answers: filtered-ANN internals
([H02](H02-filtered-vector-retrieval.md)), indexing correctness
([H03](H03-near-real-time-indexing.md)), multi-system deadlines
([H04](H04-distributed-serving.md)), model migration
([H05](H05-zero-downtime-migration.md)), the feature store
([H06](H06-ranking-feature-store.md)), typeahead
([H07](H07-autocomplete-trending.md)) and evaluation
([H08](H08-relevance-evaluation.md)).

## 3. Nonfunctional requirements and SLOs

| Property | Target (assumption) | Note |
|---|---|---|
| Latency | Search service p99 ≤ 200 ms, p50 ≤ 80 ms | Client network excluded |
| Availability | 99.95% of requests return useful results | Lexical-only results count as available, with `mode` set |
| Exact-identifier correctness | 100% of eligible exact matches at rank 1 | Measured by a golden set on every deploy |
| Eligibility | 0 ineligible items shown | Fail closed |
| Consistency | One index generation per request and cursor | Avoids page drift during a cutover |
| Freshness | Per [H03](H03-near-real-time-indexing.md) | Hydration revalidates price and stock on the visible page |
| Scale | 10k peak QPS, 3k average; 10M variants | Grows 2× in two years |

### Latency budget: 200 ms

| Stage | Budget (ms) | Reasoning |
|---|---|---|
| Gateway, auth and parse | 10 | Local work |
| Query understanding and query embedding | 15 | Run in parallel; embedding has its own 12 ms deadline |
| Parallel retrieval: lexical with facets, plus ANN | 60 | Per-shard deadline about 50 ms |
| Fusion, dedup and parent collapse | 5 | In memory, about 1,600 to 4,000 candidates |
| Feature fetch and rerank of top 200 | 30 | Fallback to fused order |
| Hydration of the visible page | 30 | Display fields plus price and stock revalidation |
| Response assembly and serialization | 20 | Includes facets |
| Reserve for hedges, GC and jitter | 30 | Never pre-spent |
| **Total** | **200** | 10 + 15 + 60 + 5 + 30 + 30 + 20 + 30 |

The budget allocates **deadlines**, not predicted latencies. Stage p99s do not
add linearly, and the reserve absorbs correlated slowness.

## 4. Capacity estimates

**Assumptions:** 10M sellable variants grouped into about 2M parents; 10k peak
QPS; a 30% result-cache hit rate; page size 24; average response 40 KB.

| Quantity | Calculation | Result | Decision it drives |
|---|---|---|---|
| Retrieval QPS | 10,000 × (1 - 0.30) | 7,000 QPS | Replica count |
| Raw float32 vectors | 10M × 768 dims × 4 B | 30.72 GB | Too large to replicate cheaply in RAM |
| int8 vectors | 10M × 768 × 1 B | 7.68 GB | Serve quantized; rescore from float32 |
| HNSW layer-0 graph, M = 16 | 10M × (2 × 16 links × 4 B) | 1.28 GB | Upper layers add only a small fraction |
| Lexical index (assumed 4 KB per doc indexed) | 10M × 4 KB | about 40 GB | Divided across shards |
| Docs per shard, 8 shards | 10M / 8 | 1.25M | About 5 GB lexical + 0.96 GB int8 + 0.16 GB graph |
| Shard copies (assume 1,000 hybrid QPS per copy) | 7,000 / 1,000 = 7; × 1.5 headroom = 10.5 | 11 copies per shard | Across 3 zones: 4 + 4 + 3 |
| Total shard copies per region | 8 × 11 | 88 | At 2 copies per node, 44 nodes per region |
| Shard requests per second | 7,000 × 8 shards × 2 branches | 112,000/s | Why fan-out width and per-shard top-k matter |
| Candidates fused per request | Lexical 300 + ANN 200 per shard, × 8 shards | 4,000 ids | Tiny in memory |
| Rerank throughput | 7,000 × 200 candidates | 1.4M scored/s | At an assumed 5 µs each, about 7 cores plus feature I/O |
| Query encodes | 7,000 × 40% semantic route × (1 - 0.6 embedding-cache hit) | 1,120/s | 2 to 3 encoder replicas per region with N + 1 |
| Egress | 10,000 × 40 KB | 400 MB/s, about 3.2 Gbps | Compression; no full documents in responses |
| Cursor windows | 1M live windows × about 16 KB | about 16 GB | Redis cluster with a 10-minute TTL |

Losing one zone leaves 7 copies per shard, which is exactly the 7,000 QPS
baseline. A cold result cache raises retrieval to 10,000 QPS, which 11 copies
can absorb, but **not** at the same time as a zone loss. That combination
triggers load shedding (section 13).

The 1,000 QPS per copy figure is an assumption to replace with a load test at
the real p99. Replica count is driven by QPS, while shard count is driven by
memory and per-query latency.

## 5. Entities, invariants and data model

| Entity | Key fields | Owner |
|---|---|---|
| Parent product | `parent_id`, title, brand, category path, description, image refs | Catalog |
| Variant (sellable item) | `variant_id`, `parent_id`, size, color, `identifiers[]`, `catalog_version` | Catalog |
| Price | `variant_id`, `price_cents`, currency, `price_version` | Pricing |
| Availability | `variant_id`, ship flag, store bitmap membership, `inventory_version` | Inventory |
| Eligibility | sellable flag, region set, recall flag, age restriction, `policy_version` | Policy |
| Embedding | `variant_id`, `model_version`, 768-dim vector | Embedding pipeline |
| Search snapshot | `index_generation`, `embedding_model`, `ranker_version`, experiment bucket | Search platform |

**Invariants:**

- **I1, exact first:** an exact identifier match for an eligible item is rank 1.
  An unavailable shard yields "temporarily unavailable", never "not found".
- **I2, one filter definition:** a single filter AST is compiled into every
  branch (identifier, lexical and ANN). Eligibility clauses cannot be removed
  by any caller.
- **I3, one vector space:** the query encoder version equals the document
  vectors' `model_version` for the request, or ANN is skipped.
- **I4, stable pages:** a cursor pins its snapshot, and ties break by `variant_id`.
- **I5, one card per parent per page:** the displayed variant satisfies the
  active filters.
- **I6, defined facets:** facet counts are computed over the defined result set
  `R` (section 7), and that definition is documented.

## 6. API design and contracts

```http
GET /v2/search?q=comfy+couch+for+small+apartment&filters=<url-encoded AST>&sort=relevance&page_size=24&cursor=<opaque>
X-Request-Deadline-Ms: 200
X-Store-Context: stores=1021,1045;zip=560001
```

```json
{
  "query": {"raw": "comfy couch for small apartment", "route": "hybrid", "corrected": null},
  "results": [
    {"parent_id": "P778", "variant_id": "44120931", "title": "Compact two-seat loveseat",
     "price": {"amount_minor": 2499900, "currency": "INR"}, "availability": "in_stock_nearby"}
  ],
  "facets": [{"name": "brand", "multi_select": true,
              "values": [{"value": "BrandA", "count": 41, "selected": false}]}],
  "page": {"next_cursor": "eyJ3IjoiLi4uIn0.sig", "total_estimate": 1730, "total_is_estimate": true},
  "mode": "full",
  "coverage": {"lexical_shards": "8/8", "vector_shards": "8/8", "rerank": "ok"},
  "versions": {"index_generation": "g42", "embedding_model": "m7", "ranker": "r17"}
}
```

**Contract rules:**

- **`mode`** is one of:

  | `mode` | Meaning |
  |---|---|
  | `full` | Every branch completed |
  | `lexical_only` | ANN was skipped or timed out |
  | `fused_order` | The reranker was skipped |
  | `partial` | A shard was missing |
  | `stale_cache` | Served from cache past its TTL |

  Any non-`full` mode shortens the cache TTL and sets the reported `coverage`.
- **Filters** arrive as a JSON AST over an allowlist of fields. Clients never
  send engine query syntax, which prevents filter injection.
- **Cursors** are opaque and HMAC-signed. Each one contains the window key, an
  offset and the snapshot versions. A tampered cursor returns `400`.
- **Errors:** an exact-identifier lookup whose shard is unavailable returns `503`
  with `retry_after`, never an empty result.

Example filter AST, also used by [H02](H02-filtered-vector-retrieval.md):

```json
{"and": [
  {"term": {"category": "sofas"}},
  {"range": {"price_minor": {"lte": 5000000}}},
  {"term": {"sellable": true}},
  {"term": {"region": "IN"}}
]}
```

The compiler produces one lexical filter, one ANN filter and one bitmap
expression from this AST. A contract test asserts that the three produce the
same eligible set on fixtures.

**Internal interfaces (JVM services):**

```text
QueryUnderstanding.parse(raw, context) -> ParsedQuery{route, tokens, identifiers, entities, filterAst}
LexicalRetriever.search(shard, ParsedQuery, k=300, deadline) -> List<Hit(id, score, rank)>
VectorRetriever.knn(shard, vector, modelVersion, filterAst, k=200, deadline) -> List<Hit>
Fusion.rrf(lists, k=60, weights) -> List<Fused(id, score)>   // deterministic tie: id ascending
Reranker.rerank(candidates<=200, features, deadline) -> List<Scored> or FALLBACK
```

## 7. Storage, schemas and indexes

**Primary engine:** an existing Lucene-based engine (Elasticsearch, OpenSearch
or Solr) holds lexical fields, doc values and an HNSW vector field in one index.
One query can then apply the same filters to both branches, and one indexing
path keeps them consistent. The criteria for splitting vectors into a separate
store are in section 15.

| Field | Type and analysis | Purpose |
|---|---|---|
| `identifiers` | keyword, normalized (uppercase, dashes and spaces removed) | Union of item number, UPCs and item codes for exact lookup |
| `title` | text: standard tokenizer, lowercase, ASCII folding, light English stemmer | Main BM25 field, boost 3 |
| `title.exact` | keyword-lowercase normalizer | Exact-phrase boost |
| `title.shingles` | 2-word shingles | Rewards adjacent matches such as "iphone 15" |
| `brand` | keyword plus text subfield | Facet, filter and boost 2 |
| `category_path` | keyword hierarchy, for example `home>furniture>sofas` | Facet and filter |
| `description` | text, standard | BM25, boost 0.5 |
| `compatible_models` | keyword | Exact model-number guard, for example `iphone-15` |
| `price_minor`, `rating`, `launch_date` | numeric and date doc values | Range filters and sorts |
| `size`, `color`, `material` | keyword doc values | Facets and filters |
| `sellable`, `region`, `age_restricted`, `recalled` | keyword or boolean | Mandatory eligibility clauses |
| `parent_id` | keyword, also the routing key | Collapse; co-locates variants on one shard |
| `embedding` | 768-dim vector, cosine, int8-quantized HNSW (M = 16) | ANN branch; float32 kept for rescoring |
| `embedding_model` | keyword | Guards I3 |
| `catalog_version`, `price_version`, `inventory_version` | long | Conditional writes ([H03](H03-near-real-time-indexing.md)) |

- **Synonyms:** a query-time `synonym_graph` filter (for example sofa ⇄ couch,
  tee ⇄ t-shirt) lets synonym updates ship as versioned configuration without
  reindexing. Index-time analyzer changes require a new generation
  ([H05](H05-zero-downtime-migration.md)).
- **Store availability:** this is too high-churn to embed as per-document
  arrays. It lives in per-store bitmaps compiled into the filter
  ([H02](H02-filtered-vector-retrieval.md)).

**Defined result set for facets and sorts:** `R = L ∪ Sτ`, where:

- `L` is the eligible lexical match set.
- `Sτ` is the eligible ANN results with similarity ≥ τ, capped at 1,000.

How facets and sorts use `R`:

- **Facet counts** combine engine aggregations over `L` with counts for the
  bounded `Sτ \ L` from doc values. Merging the two gives exact counts over `R`.
- **Multi-select facets** exclude a facet's own clause when computing its counts.
  Selecting Brand A therefore still shows Brand B's count.
- **Price sorts** read `L` from the engine with `search_after(price, variant_id)`.
  The merger sorts `Sτ \ L` (≤ 1,000) in memory and merges the two streams.
- **Why τ matters:** without the threshold, a price sort would surface the
  cheapest, barely related neighbours.

**Supporting stores:**

| Store | Contents | Choice |
|---|---|---|
| Rules store | Synonyms, redirects and boosts, versioned | Relational DB, pushed as configuration |
| Cursor-window cache | Window key → up to 1,000 ordered ids plus versions | Redis cluster |
| Query-embedding cache | (normalized query, model version) → vector | In-process LRU plus Redis |
| Feature store | Ranking features ([H06](H06-ranking-feature-store.md)) | Separate store |

## 8. High-level architecture

![Hybrid search architecture, left to right](../diagrams/h01-hybrid-search-architecture.png)

[Editable SVG](../diagrams/h01-hybrid-search-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h01-hybrid-search-architecture)

The diagram has three lanes:

- **Serving (green), left to right:** client and edge → search API → query
  understanding, which routes each query to one of three branches:
  - the identifier lookup
  - lexical BM25 retrieval
  - the query encoder followed by filtered ANN

  The branches feed fusion with dedup and collapse, then the reranker, then
  facets, sort and the cursor window, then the response.
- **Data (blue):** catalog, price, inventory and policy authorities → Kafka → a
  version-aware indexer ([H03](H03-near-real-time-indexing.md)) → the index.
  The embedding pipeline writes vectors tagged with `model_version`.
- **Operations (amber):** the result and cursor caches, rules configuration,
  experiment assignment and telemetry.

## 9. Component responsibilities

| Component | Responsibility | Key choice | Failure mode and response |
|---|---|---|---|
| Search API | Auth, rate limits, deadline, snapshot pinning and `mode` assembly | Stateless JVM service | Overload: shed optional branches first |
| Query understanding | Normalize, detect identifiers by regex and checksum, spell-correct, classify intent, extract entities, build the filter AST | Deterministic rules plus a small classifier | Classifier timeout: default to `hybrid` |
| Identifier lookup | Term query on `identifiers` across shards | Skips ANN entirely | Shard down: `503`, never "not found" |
| Lexical retriever | Multi-field BM25 with boosts, fuzzy terms and facets over `L` | Top 300 per shard for an exact global top 300 | Shard timeout: `partial`, with coverage reported |
| Query encoder | Text → 768-dim vector, version-tagged | Cached by normalized query | Timeout: skip ANN, `lexical_only` |
| Vector retriever | Filtered HNSW kNN, k = 200 per shard, then float32 rescoring | Filter inside the kNN clause ([H02](H02-filtered-vector-retrieval.md)) | Underfill is reported, not hidden |
| Fusion | Weighted RRF, k = 60; dedup by `variant_id`; collapse by `parent_id` | Scale-free and calibration-free | Pure function; cannot fail independently |
| Reranker | LambdaMART-style model over the top 200 | Features from [H06](H06-ranking-feature-store.md) | Timeout: `fused_order` |
| Facet and sort assembler | Exact counts over `R`; disjunctive facets; merge for sorts | Bounded `Sτ` | Engine aggregation timeout: omit facets, never wrong counts |
| Hydrator | Display fields, plus price and stock revalidation for the visible page | Fast key-value read | Drops a now-ineligible item and backfills from the window |
| Cursor-window cache | Stores the fused, reranked top 1,000 window | Complete key (section 12) | Miss: recompute deterministically on the same generation |

## 10. Critical request sequence

![Hybrid search request sequence, left to right](../diagrams/h01-hybrid-search-sequence.png)

[Editable SVG](../diagrams/h01-hybrid-search-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h01-hybrid-search-sequence)

### Three queries through the same pipeline

| Query | Route decided by query understanding | What happens |
|---|---|---|
| `TCIN 12345678` | **Identifier.** The `TCIN` prefix plus 8 digits matches a rule | A term lookup finds one eligible variant: it is pinned at rank 1 with a product-page redirect hint. ANN is never called, because vectors blur digits. Not found means a lexical fallback on the digits (model numbers) and a "no exact match" banner. |
| `iphone 15 case` | **Keyword-dominant hybrid.** An entity extractor finds model `iphone-15` | Lexical uses shingles, so the bigram "iphone 15" scores. ANN runs with weight 0.5, and an entity guard filters on `compatible_models = iphone-15`. Without the guard, "iphone 14 case" sits very close in vector space. |
| `comfy couch for small apartment` | **Semantic-weighted hybrid** (descriptive, 5 tokens) | BM25 matches "couch" (and "sofa" through synonyms) but misses "loveseat". ANN finds loveseats and apartment-size sofas. RRF promotes items found by both. The reranker uses dimensions, rating and conversion features. |

### Fusion worked example (k = 60, equal weights)

| Doc | Lexical rank | Vector rank | RRF score |
|---|---|---|---|
| A, a two-seat sofa | 1 | 5 | 1/61 + 1/65 = 0.016393 + 0.015385 = **0.031778** |
| C, a compact loveseat | none | 1 | 1/61 = **0.016393** |
| B, a sofa cover | 2 | none | 1/62 = **0.016129** |

The result order is A, C, B. A doc found by both branches rises; the sofa
cover, which is lexically relevant but semantically off, falls. Ties break by
`variant_id`. Variants then collapse by `parent_id`, and each parent takes its
best fused score.

### Failure path shown in the diagram

1. The encoder exceeds its 12 ms deadline, so the API cancels the call and
   skips ANN.
2. Lexical retrieval completes on all 8 shards, so fusion receives one list.
3. The reranker still runs.
4. The response has `mode=lexical_only`. The window is cached for only 10 s,
   and a counter increments the `lexical_only` rate SLI.

## 11. Scaling, partitioning, hot keys and regions

- **Partitioning:** document partitioning by `hash(parent_id)` into 8 shards.
  Co-locating variants permits per-shard collapse and keeps a parent's variants
  in one consistent shard view.
  - **Exact per-shard top-k:** each shard returns its own top 300 lexical and
    top 200 ANN hits, so the global top-k is exact. That is 4,000 ids per
    request, which is cheap.
  - **When to add a merge tier:** past roughly 32 shards, add an intermediate
    merge tier rather than widening the fan-out.
- **Replicas:** 11 per shard over 3 zones. Adaptive replica selection uses
  queue depth and recent latency.
- **Hot queries:** head queries hit the result cache. Single-flight coalescing
  ensures one in-flight computation per cache key.
- **Hot writes:** bulk price events are throttled and prioritized by the
  indexer ([H03](H03-near-real-time-indexing.md)), so merges do not hurt read p99.
- **Regions:** at least 2 active-active regions, each with a complete index fed
  from replicated event streams. Each region is sized for 100% of traffic, or 3
  regions at 50% each, so failover does not require cold scaling.
- **Growth to 20M variants:** double the shards to keep per-shard latency, and
  reindex to a new generation behind an alias, as in [H05](H05-zero-downtime-migration.md).

## 12. Caching, queues, retries, backpressure and DLQs

**Result and cursor-window cache key:**

```text
hash(normalized_query, filter_ast_canonical, sort, page_size_class, store_set_hash,
     locale, index_generation, embedding_model, ranker_version, experiment_bucket)
```

Any missing field in this key would serve one context's results to another. For
example, without the store set a Pune user could see Bengaluru availability.

| Concern | Policy |
|---|---|
| TTL | 5 min for relevance windows, 60 s when an availability filter is active, and stale-while-revalidate up to +60 s for head queries |
| Partial responses | Cached only with their `mode`, for 10 s; never promoted to a `full` entry |
| Zero-result queries | Negative cache for 60 s, keyed the same way |
| Stampedes | Single-flight per key, plus probabilistic early refresh |
| Query embeddings | 24 h TTL, keyed by model version; encoding is deterministic |
| Retries | No blind retries. One hedged shard request after the observed p95 (about 25 ms), capped at 5% extra load |
| Backpressure | Bulkhead pools per dependency (lexical, ANN, encoder, features). A full queue rejects immediately so the branch degrades |
| Async logging | Impression and click events go to Kafka without blocking. Overflow is dropped and counted, which is acceptable for analytics and not for billing |
| DLQ | None on the read path; indexing DLQs live in [H03](H03-near-real-time-indexing.md) |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | User-visible behavior | Recovery |
|---|---|---|---|
| Encoder slow or down | Deadline misses, error rate | `lexical_only` results | Autoscale or roll back; alert above 1% |
| One ANN shard slow | Per-shard p99 | ANN covers 7 of 8 shards: `partial` | Outlier ejection, replica replacement |
| Lexical shard unavailable | No healthy replica | `partial` for discovery; `503` for an identifier not found on the remaining shards | Restore the replica from snapshot |
| Reranker or features down | Timeout | `fused_order` | Circuit breaker opens; probe periodically |
| Cache cluster lost | Hit ratio falls to 0 | Retrieval rises from 7,000 to 10,000 QPS (+43%); capacity covers it | Shed facets beyond the top 5 and ANN for head queries if a zone is also lost |
| Bad synonym deploy | Zero-result spike, CTR drop in canary | Canary only | Instant config rollback; offline gate in [H08](H08-relevance-evaluation.md) |
| Encoder and index model mismatch | Version check per request | ANN skipped, so `lexical_only` | Fix the alias or pin; this enforces I3 |
| Recalled item still in the index | Hydration revalidation against a replicated recall list | Item removed from the page | Priority policy topic ([H03](H03-near-real-time-indexing.md)) |
| Deep pagination abuse | Cursor offset past 1,000 | "Refine your search" | Per-client rate limits |

The main **bottleneck** is fan-out tail latency: 8 shards × 2 branches. This is
handled in depth in [H04](H04-distributed-serving.md).

## 14. Replication, consistency, availability and recovery

- **Consistency:** the index is eventually consistent with authorities within
  the [H03](H03-near-real-time-indexing.md) SLOs. Results are advisory, and
  checkout revalidates price and stock authoritatively.
- **Snapshot isolation per request:** the API resolves the generation alias once
  and pins it in the cursor. The previous generation stays readable for at least
  the 10-minute cursor TTL after a cutover.
- **Replication:** engine primary-replica replication within a region. Each
  region indexes independently from the event log, so there is no cross-region
  synchronous dependency on the read path.
- **RPO and RTO:** the index is derived, so its RPO relative to Kafka is 0, and
  it can be rebuilt from snapshot plus replay. Regional failover RTO is minutes,
  via global load balancing, because every region is pre-sized.
- **Availability strategy:** degrade, don't fail. Only identifier resolution and
  eligibility are mandatory; ANN, reranking and facets are optional.

## 15. Trade-offs, alternatives and future evolution

### Why not vectors alone?

1. **Identifiers and model numbers:** embeddings place "iphone 14 case" next to
   "iphone 15 case", and digits have weak semantics.
2. **No crisp match set:** kNN always returns k neighbours, even for nonsense,
   so facets, counts and "no results" need a lexical set or a calibrated
   threshold.
3. **Rare tokens:** new brands and part numbers that are absent from the
   encoder's training are handled well by BM25.
4. **Filters:** restrictive filters degrade ANN recall or cost
   ([H02](H02-filtered-vector-retrieval.md)).
5. **Control and explainability:** merchandising rules, synonyms and debugging
   are simpler with lexical signals.
6. **Cost:** BM25 is cheap; ANN memory and encoders are not.

### Why not lexical alone?

Lexical-only search suffers from vocabulary mismatch (couch, sofa, loveseat),
descriptive intent ("for small apartment") and long or conversational queries.
Hybrid retrieval measurably helps these queries. Prove the gain per query class
with [H08](H08-relevance-evaluation.md) before claiming it.

### Fusion choice

| Option | Benefit | Cost | When |
|---|---|---|---|
| RRF (chosen for stage 1) | No score calibration; robust | Ignores score gaps: a weak rank-1 match still earns 1/61 | Default first stage |
| Normalized score blending | Uses magnitude | Needs per-query-class calibration; drifts with model updates | When scores are calibrated |
| Learned fusion in LTR | Best quality | Needs features and labels | Stage 2: raw BM25 and cosine scores are LTR features |

### When to add a separate vector DB vs. the existing stack

| Signal | Stay in the existing engine | Add a dedicated vector store |
|---|---|---|
| Scale | Tens of millions of vectors fit in replicated RAM | Hundreds of millions or billions, or many embeddings per item |
| Filters | Filters must apply with lexical in one query | Filters are simple, or can be replicated faithfully |
| Updates | One indexing path; deletes and versions consistent | Re-embedding churn overwhelms the engine's merges |
| Algorithms | HNSW with int8 meets filtered recall and p99 in your benchmark | You need IVF-PQ, ScaNN-style or GPU search the engine lacks |
| Organization | One team operates search | A shared vector platform serves many teams |

If the catalog already lives in a database with vector support, that database
is also an "existing stack" option ([R3-S11, R3-S13](../sources.md#official-and-public-engineering-context)).

**Costs of splitting:**

- Dual writes, and eligibility replicated into a second system
- Two deadlines and two failure modes in [H04](H04-distributed-serving.md)
- A cross-system generation-consistency risk in [H05](H05-zero-downtime-migration.md)

Decide with an equal-recall benchmark ([H02](H02-filtered-vector-retrieval.md)),
not with vendor claims.

### Evolution thresholds

| Threshold | Response |
|---|---|
| More than 50M vectors, or more than 5k vector writes/s | Revisit a dedicated vector tier |
| ANN above 40% of the retrieval budget | Tune ef and quantization first |
| Fan-out tail dominates p99 | Use fewer, larger shards or two-tier merging |

## Cross-cutting concerns

- **Security, privacy and abuse:**
  - Scrub queries of phone numbers, emails and card-like digit runs before
    logging.
  - Bound query length (256 characters) and filter clauses (50).
  - Allowlist AST fields, and sign cursors.
  - Rate-limit per client and detect scraping.
  - Restrict debug explanations to internal roles.
- **Idempotency and duplicates:** search is a safe GET. Impression events carry
  `request_id` plus position for downstream dedup. Fusion dedups by
  `variant_id`, and collapse dedups by `parent_id`.
- **Observability:**
  - Track p50 and p99 by route and by `mode`, the zero-result rate, exact-ID
    rank-1 rate, ANN timeout rate, shard coverage, cache hit ratio and fusion
    overlap `|L ∩ V| / K`.
  - Track the reranker fallback rate and the hydration drop rate. A rising
    hydration drop rate means the index is stale.
  - Alert on SLO burn rates.
- **Testing:**
  - Analyzer unit tests: `iPhone-15` → `iphone`, `15`.
  - Identifier regex and checksum tests.
  - Property tests: RRF is deterministic and order-independent of input lists.
  - A filter-AST contract test across all three compilers.
  - A golden-query suite in which exact IDs must rank 1.
  - A load test at 1.5× peak with a cold cache, and chaos tests that kill
    encoder and ANN shards.
  - Shadow replay of production queries.
- **Deployment and rollback:** synonyms, weights and routes are versioned,
  canaried configuration. Analyzer or embedding changes mean a new generation,
  handled by [H05](H05-zero-downtime-migration.md). Ranker versions are pinned
  per experiment arm.
- **Cost drivers:**
  - Replica count, driven by QPS
  - Vector RAM: int8 saves 75%, from 30.72 GB to 7.68 GB
  - Encoder accelerators, reduced by the embedding cache
  - Cache memory, which buys back 30% of retrieval capacity

## Interviewer follow-ups

1. **"Why k = 60 in RRF?"** It is the commonly used default from the original
   RRF paper. It damps the dominance of top ranks so that agreement between
   lists matters. A lower k favours top ranks. Tune k and branch weights per
   route offline, using NDCG from [H08](H08-relevance-evaluation.md).
2. **"Vectors rank an iPhone 14 case above an iPhone 15 case. Fix it."**
   - Extract the model entity and apply a `compatible_models` filter, or a
     strong boost when confidence is high.
   - Add a "model token matched" LTR feature.
   - Mine hard negatives (14 vs. 15) for encoder fine-tuning.
3. **"How are facets correct when half the results are semantic?"** Define
   `R = L ∪ Sτ`, count `L` with engine aggregations, count the bounded `Sτ \ L`
   from doc values, and merge. The count is exact over a documented set, not
   over "everything similar".
4. **"How do you report the total count?"** Count `L` exactly up to 10,000 and
   display "10,000+" beyond that. Then add `|Sτ \ L|`, which is at most 1,000.
   Set `total_is_estimate` when the count is truncated.
5. **"Page 2 shows an item that just went out of stock."** Hydration
   revalidates the visible page, drops the item and backfills from the window.
   The window itself expires within 60 s under availability filters.
6. **"When do you skip ANN?"**
   - Identifier routes
   - Head keywords where an experiment shows no gain
   - Encoder or index version mismatch
   - Load shedding

   Each skip is reported in `mode` and metrics.
7. **"How would you add a vector DB without breaking eligibility?"**
   - Replicate eligibility fields with the same versions.
   - Compile one AST into both systems, and run a contract test on fixtures.
   - Check generation consistency per request.
   - Migrate through shadow traffic and canary, as in [H05](H05-zero-downtime-migration.md).
8. **"What's your first scaling bottleneck?"** Fan-out tail latency, then the
   replica count for QPS. Memory isn't the constraint at 10M with int8.
   Mitigate with hedging (≤ 5%), adaptive replica selection and fewer shards.

## Two-minute spoken close

"I treat search as a derived, versioned projection of catalog, price, inventory
and policy. Query understanding routes each query.

- **Identifiers** take an exact term lookup that is never approximated.
- **Short keywords** are lexical-dominant.
- **Descriptive queries** are semantic-weighted.

One filter AST compiles into every branch, so eligibility is identical
everywhere. Lexical BM25 and filtered ANN run in parallel under a 60 ms slice
of a 200 ms deadline. RRF with k = 60 fuses them without calibration. I dedup
by variant, collapse by parent and rerank the top 200 with a model that falls
back to fused order.

Facets and price sorts are defined over the eligible lexical set plus
thresholded semantic results, so counts are exact over a documented set. A
signed cursor pins the index generation and a cached top-1,000 window. At 10k
QPS with a 30% cache hit rate, that's 8 shards × 11 replicas per region.
Vectors cost 30.72 GB raw, or 7.68 GB in int8.

Vectors alone fail on identifiers, rare tokens and crisp match sets.
Lexical-only search fails on vocabulary mismatch, so hybrid is the default. I
would only split into a dedicated vector DB when scale, update churn or
algorithm needs beat the cost of dual writes and duplicated eligibility, proven
by an equal-recall benchmark."
