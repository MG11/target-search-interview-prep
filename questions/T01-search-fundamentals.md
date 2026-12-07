# T01. How does a search engine work, and why not SQL?

**Role-based engineering synthesis, S01.** Not a reported exact-role question. Aim for 3-4 minutes, then deeper follow-ups.

## 1. Definition

An inverted index maps terms to matching document IDs and occurrence statistics. A search engine combines this with analyzers, relevance scoring, filters and distributed execution. SQL remains suitable for transactional truth and many structured queries.

## 2. How it works

Indexing analyzes text into tokens and builds postings. Query analysis produces comparable tokens; retrieval intersects/unions relevant postings and scores candidates. BM25 rewards informative matching terms and useful term frequency with saturation and document-length normalization. Exact constants and analyzers are tuning choices, not universal.

Use analyzed `text` for full-text title/body; `keyword` for IDs, brand, category, exact filters and sorting; numeric fields for ranges. Analyzed title is not the right field for exact SKU matching. Synonym expansion and stemming can improve recall but harm precision if applied carelessly. Index/query analysis must be compatible, not necessarily identical.

A shard contains a partition of index data. Search fans out to relevant shards and merges top candidates/aggregations. Replicas improve redundancy/read capacity; adding primary shards also increases fan-out and overhead.

## 3. Why it is needed

Specialized indexing and ranking support token relevance, facets and text search without scanning all products. A search index is a projection, not the source of truth for permissions, inventory reservations or payments.

## 4. Example

### Design walkthrough

![Inverted-index construction, distributed retrieval and pagination](../diagrams/search-fundamentals-detailed.png)

[Editable diagram](../diagrams/search-fundamentals-detailed.svg).

**Mental model: the index at the back of a book.** Rather than reading every page to find "waterproof", look up the word and jump to its page references. A search engine's postings are document references with statistics/positions needed for matching and scoring.

The first lane builds this directory. Take three products:

| Document | Simplified analyzed terms |
|---|---|
| A | waterproof, trail, shoe |
| B | road, running, shoe |
| C | waterproof, hiking, boot |

The postings for `waterproof` include A/C; `shoe` includes A/B. If the practice query requires both terms, their intersection is A. A production query may use different Boolean/minimum-match rules; choose them explicitly rather than assuming every query means AND.

Analysis turns text into tokens using compatible case normalization, tokenization and language rules. Exact SKU lookup uses a separate exact field because punctuation/stemming can change an identifier. The official catalog remains authoritative; these postings are a derived view.

The second lane serves queries. The coordinator sends the query to relevant document shards, choosing an available copy of each shard rather than querying every replica. Each shard applies filters and returns local top candidates. The coordinator merges them and loads the necessary result fields.

BM25 considers term rarity, saturating term frequency and length normalization. Repeating "shoe" 100 times should not make a bad product dominate indefinitely. Distributed term statistics and score comparability depend on engine/search mode; benchmark the actual configuration. Business relevance can add stock/quality signals, but lexical score is not proof of availability or permission.

The third lane covers continued pages and maintenance. A refresh makes indexed changes searchable; it is separate from durable acknowledgment. A point-in-time handle keeps supported pagination on a compatible view. `search_after` uses the previous final sort values plus a unique tie-breaker; an expired handle requires a restart, not a fabricated continuation.

**Capacity intuition:** six shards returning 50 candidates each send at most 300 candidates to the merge step for that branch. Facet aggregation can do substantially more work than those top hits. With 5 KB payloads for 10M documents, raw document payload is 50 GB; postings, stored fields, doc values, replicas and rebuild headroom are additional.

**Check the design:** exact SKU lookup survives text-analysis changes; an update is measured through search visibility; two documents with equal scores paginate deterministically; required shard failure follows an explicit partial/failure policy. The full HLD requires trusted core retrieval rather than silently treating missing mandatory data as a complete result.

For “waterproof running shoe,” retrieve analyzed title/description matches and apply market/category filters. Exact SKU “AB-123” should use an exact normalized field or dedicated matching path. Define facet counts independently of a tiny top-k hybrid candidate set.

Write acknowledgment is different from refresh/search visibility. A successful update may not be searchable immediately. For deep pagination, prefer supported point-in-time plus `search_after` with a unique tie-breaker and explicit expiry; avoid unbounded offset scans.

## 5. Trade-offs

Shards and replicas consume storage/CPU; refresh frequency trades freshness for write overhead. Wide/high-cardinality facets and leading wildcards can be expensive. Mapping explosion and poorly chosen analysis can break relevance or memory budgets. Measure quality and latency together.

## 6. Alternatives

SQL indexes/full-text extensions are often simpler for smaller structured workloads. Elasticsearch/Solr are justified when retrieval features/scaling require them; vectors complement rather than universally replace lexical matching.

## 7. Interview answer

“I keep SQL/catalog authority and use a derived inverted index for retrieval. The analyzer determines matchability; mappings distinguish full text from exact filters; BM25 is a lexical signal, not business truth. I size shard fan-out using real query/load tests and measure commit-to-visible freshness separately from write success.”

**Follow-ups:** Why can a synonym hurt precision? It may introduce an unintended sense. How do you measure quality? Labeled query cohorts, NDCG/recall and controlled user experiments with latency/zero-result guardrails. Why not cache everything? Query diversity, authorization and freshness constrain reuse.
