# T02. How would you combine lexical/vector search and change the model?

**Role-based synthesis, S01.** Four-minute concept answer.

## 1. Definition

Hybrid retrieval combines lexical matching with semantic vector similarity. Retrieval selects candidates; fusion merges them; reranking applies more expensive signals to a bounded set.

## 2. How it works

Run lexical and optional ANN retrieval with the same mandatory eligibility filters and a shared deadline. Deduplicate by the chosen identity (variant versus product is a product decision). Fuse ranked lists using reciprocal-rank fusion or calibrated/learned scores. Do not add raw BM25 and cosine scores as if their distributions were comparable.

ANN trades exact nearest-neighbor recall for memory/latency. Evaluate recall relative to an exact baseline on representative samples. Filter support matters: post-filtering a small ANN candidate set can lose all eligible matches.

Tag each embedding with model version and source content version. A slow old job must not attach its vector to newer content. Introduce changed dimensions/model/index mappings through a new generation: backfill, capture changes, validate quality/lag/load, canary, activate and keep a current rollback generation.

## 3. Why it is needed

Lexical handles exact identifiers and direct intent; semantic matching can recover useful results with different wording. It is valuable only if quality improvement exceeds added cost/latency.

## 4. Example

### Design walkthrough

![Hybrid candidate retrieval, versioned embeddings and model rollout](../diagrams/hybrid-search-detailed.png)

[Editable diagram](../diagrams/hybrid-search-detailed.svg).

**Mental model: ask a keyword librarian and a meaning librarian, then combine their suggestions.** The first is good at exact terms/SKUs; the second can connect "rainy trail runs" to "waterproof hiking footwear". Neither replaces authorization or product truth.

The first lane is the query path. Resolve market/policy and a compatible model/index generation. Start lexical and vector retrieval in parallel with bounded candidate sizes. Apply mandatory eligibility within retrieval using the engine's supported filtering strategy, then deduplicate and fuse candidates. Rerank only a limited set if time remains.

Raw BM25 and cosine are different score systems. With reciprocal-rank fusion, a document receives `sum(1 / (k + rank))` across lists containing it. For illustrative `k=60`, product A ranked 1st lexically and 10th semantically gets `1/61 + 1/70`, approximately 0.03068. Product B ranked 3rd in both gets `2/63`, approximately 0.03175. B wins this fusion even though A was first in one branch. Tune/evaluate `k`; the arithmetic does not prove better relevance.

The second lane keeps embeddings compatible. A worker receives product source version 42 and model M1, computes its vector, and conditionally attaches it only while that source/model combination is eligible. If product version 43 or model M2 is now active, the old job cannot overwrite current enrichment. Missing fresh vectors permit lexical retrieval while repair proceeds.

The third lane introduces a new model. M2 may change dimensions or semantic behavior, so build a compatible generation, backfill vectors and capture concurrent product changes. Compare ANN recall to an exact sample baseline, labeled relevance by query cohort, filtered recall, p99 and cost. Shadow/canary before activation; retain a current compatible rollback generation.

The diagram's query and embedding paths reuse the same versioned indexes; model generation is not recomputed for every candidate at query time. Query embedding inference is a separate bounded operation from asynchronous document embeddings.

**Failure example:** vector retrieval has not returned by its deadline. If lexical succeeds and the contract permits it, return `lexical_only` and record the degradation. Do not report hybrid mode, wait indefinitely, or cache the response as complete hybrid output. If required policy or lexical retrieval fails, optional vector results are not permission to invent a successful response.

**Cost intuition:** 100 lexical plus 100 vector candidates produce at most 200 distinct candidates before filtering/deduplication. A reranker can then evaluate only the top 50. For 10M 768-dimensional float32 vectors, raw vector values alone need 30.72 GB; ANN structures, replicas and new generations add storage/memory.

**Check the design:** exact identifiers remain reliable; old enrichment cannot attach to new content; filtered vector retrieval does not silently drop all eligible matches; model rollback includes compatible vectors; facet semantics do not claim exhaustive counts from a truncated hybrid list.

“Shoes for rainy trail runs” may benefit from semantic recall. Exact SKU lookup should remain reliable lexically. If vector retrieval times out, return lexical-only only under the agreed product contract and record the actual mode.

Facets in this design count the eligible lexical/filter set, not just the fused 100 candidates. State approximate counts explicitly if chosen.

## 5. Trade-offs

Extra model inference, ANN memory and reranker calls increase cost. A relevance win can still be unacceptable if p99 or protected-item leakage worsens. Partial responses must not poison a cache as full hybrid results.

## 6. Alternatives

Improve analyzers/synonyms/query understanding first. A single vector-capable search engine simplifies version/failure boundaries; a separate engine gives independent tuning but requires explicit coordination and reconciliation.

## 7. Interview answer

“I retrieve bounded lexical and vector candidates in parallel, apply policy-safe filters, fuse ranks and rerank only what fits the deadline. I evaluate query cohorts rather than assume semantic search always wins. Model rollout is a versioned index migration, including stale-job protection and rollback.”

**Follow-ups:** New model dimensions? Separate compatible generation. Missing vectors? Serve lexical and repair enrichment. CTR rises but NDCG falls? Investigate cohort bias, business guardrails and experiment validity before declaring a win.
