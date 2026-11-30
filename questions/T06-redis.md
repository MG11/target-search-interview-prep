# T06. How do you cache search safely and handle Redis failure?

**Role-based synthesis, S01.**

## 1. Definition

Redis can hold disposable low-latency cache entries and coordination state. A cache reduces repeated work; it does not replace authoritative data or required authorization.

## 2. How it works

Cache-aside: read cache, compute on miss, populate with declared TTL. Keys include query, all filters, market/locale, sort/page/snapshot, index/model/experiment generation and relevant authorization scope. Do not accidentally combine private and public results.

Fixed TTL bounds intended age; sliding TTL extends life on access and can keep hot stale data indefinitely. TTL is not a hard correctness guarantee if safety requires immediate revocation. Use versioned keys and invalidation, plus an authoritative visibility/deny check for hard restrictions.

## 3. Why it is needed

Popular public queries create repeated expensive fan-out. Coalescing, TTL jitter and bounded refresh reduce stampedes; stale-while-revalidate is useful only when the product permits stale output.

## 4. Example

Store first-page public lexical results for a short negotiated interval. A vector outage response either uses its own degraded-mode contract/key or is not cached as full hybrid. Negative results get a shorter TTL. Expired point-in-time cursor responses are not revived by cache.

On Redis loss, bounded backend fallback, request coalescing and admission control protect the index. A cache outage must not trigger unlimited simultaneous recomputation.

## 5. Trade-offs

Cache improves latency but introduces staleness and invalidation complexity. Eviction/invalidation races, key cardinality and memory quotas matter. Replicated Redis may be appropriate operationally, but a replica is not a substitute for origin correctness.

## 6. Alternatives

CDN for safe public responses, application-local cache for small metadata, or no cache where requests are personalized/unique. Cache keys and isolation must still be complete. For coordination with hard guarantees, use a suitable durable authority rather than assume an expiring lease proves exclusivity.

## 7. Interview answer

“I cache only contract-compatible results with complete keys and explicit freshness. I prevent stampedes and design Redis loss as bounded extra work, not a second outage. Permission and takedown correctness are separate from cache TTL.”

**Follow-ups:** Cache an empty result? Short negative TTL, only after a successful mandatory retrieval. TTL versus invalidation? Both help freshness; neither excuses unsafe authorization. Distributed lock expires mid-work? Use conditional ownership/fencing where writes require it; deduped computation alone may tolerate duplication.
