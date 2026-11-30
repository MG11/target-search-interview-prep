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

For “waterproof running shoe,” retrieve analyzed title/description matches and apply market/category filters. Exact SKU “AB-123” should use an exact normalized field or dedicated matching path. Define facet counts independently of a tiny top-k hybrid candidate set.

Write acknowledgment is different from refresh/search visibility. A successful update may not be searchable immediately. For deep pagination, prefer supported point-in-time plus `search_after` with a unique tie-breaker and explicit expiry; avoid unbounded offset scans.

## 5. Trade-offs

Shards and replicas consume storage/CPU; refresh frequency trades freshness for write overhead. Wide/high-cardinality facets and leading wildcards can be expensive. Mapping explosion and poorly chosen analysis can break relevance or memory budgets. Measure quality and latency together.

## 6. Alternatives

SQL indexes/full-text extensions are often simpler for smaller structured workloads. Elasticsearch/Solr are justified when retrieval features/scaling require them; vectors complement rather than universally replace lexical matching.

## 7. Interview answer

“I keep SQL/catalog authority and use a derived inverted index for retrieval. The analyzer determines matchability; mappings distinguish full text from exact filters; BM25 is a lexical signal, not business truth. I size shard fan-out using real query/load tests and measure commit-to-visible freshness separately from write success.”

**Follow-ups:** Why can a synonym hurt precision? It may introduce an unintended sense. How do you measure quality? Labeled query cohorts, NDCG/recall and controlled user experiments with latency/zero-result guardrails. Why not cache everything? Query diversity, authorization and freshness constrain reuse.
