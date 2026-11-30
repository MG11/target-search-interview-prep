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

“Shoes for rainy trail runs” may benefit from semantic recall. Exact SKU lookup should remain reliable lexically. If vector retrieval times out, return lexical-only only under the agreed product contract and record the actual mode.

Facets in this design count the eligible lexical/filter set, not just the fused 100 candidates. State approximate counts explicitly if chosen.

## 5. Trade-offs

Extra model inference, ANN memory and reranker calls increase cost. A relevance win can still be unacceptable if p99 or protected-item leakage worsens. Partial responses must not poison a cache as full hybrid results.

## 6. Alternatives

Improve analyzers/synonyms/query understanding first. A single vector-capable search engine simplifies version/failure boundaries; a separate engine gives independent tuning but requires explicit coordination and reconciliation.

## 7. Interview answer

“I retrieve bounded lexical and vector candidates in parallel, apply policy-safe filters, fuse ranks and rerank only what fits the deadline. I evaluate query cohorts rather than assume semantic search always wins. Model rollout is a versioned index migration, including stale-job protection and rollback.”

**Follow-ups:** New model dimensions? Separate compatible generation. Missing vectors? Serve lexical and repair enrichment. CTR rises but NDCG falls? Investigate cohort bias, business guardrails and experiment validity before declaring a win.
