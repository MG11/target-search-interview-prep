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

### Design walkthrough

![Policy-safe cache lookup, invalidation and bounded outage fallback](../diagrams/redis-cache-detailed.png)

[Editable diagram](../diagrams/redis-cache-detailed.svg).

**Mental model: keep a photocopy of a frequently requested answer.** The copy saves computation, but it is not the official permission record and may become outdated.

The first lane handles a request. Authenticate/resolve scope and generation, build a complete key, then look up Redis. A compatible hit still passes required current visibility checks. On a miss, equivalent requests coalesce, one bounded computation queries the origin, and an eligible result is cached with a fixed expiry. Personalized or private responses need separate complete scopes, or no shared caching.

Example key dimensions are normalized query, market, locale, filters, sort, page/snapshot, generation, model/experiment and authorization scope. Omitting market can return another market's products. Omitting experiment/model can contaminate evaluation. Equivalent query normalization must preserve meaning; it is not arbitrary removal of punctuation from an exact identifier.

The second lane handles data changes. Authority commits a versioned mutation, projections catch up, and an invalidation or generation change prevents unintended cache reuse. A fixed TTL limits intended entry lifetime even when invalidation is missed; it does not guarantee freshness relative to authority if the origin used for refill is stale.

**Race example:** a request reads old index version 41. Product version 42 commits and invalidates the cache. The old request then writes its version-41 result after invalidation. Invalidate-on-change alone did not prevent stale refill. Generation/version-aware population can reject incompatible writes where practical; an agreed short TTL handles advisory staleness, while a hard takedown uses current authoritative visibility/deny checks.

The third lane handles Redis failure. Use a small deadline to stop repeated slow cache calls. Coalesce equivalent misses and bound origin concurrency; admission control sheds excess work rather than overwhelming search. Return an explicit unavailable response when no safe capacity/result remains. Stale fallback is allowed only under the negotiated data/visibility contract.

**Capacity intuition:** at 10,000 QPS and 90% hits, the origin sees roughly 1,000 QPS. Losing the cache can expose 10,000 QPS: a tenfold increase, not a minor latency change. At 100,000 cached responses of 15 KB, raw values alone use 1.5 GB; keys, allocator overhead, replicas and working headroom are extra.

Set short negative-cache TTLs only for genuine successful empty searches. Do not cache mandatory backend failure as "no products". Likewise, never populate a hybrid cache entry with an undisclosed lexical-only response.

**Check the design:** public/private keys cannot collide; failed invalidation does not claim immediate revocation; a stale refill is covered by the chosen policy; cache loss cannot create unbounded origin work; snapshot expiry still applies on hits.

Store first-page public lexical results for a short negotiated interval. A vector outage response either uses its own degraded-mode contract/key or is not cached as full hybrid. Negative results get a shorter TTL. Expired point-in-time cursor responses are not revived by cache.

On Redis loss, bounded backend fallback, request coalescing and admission control protect the index. A cache outage must not trigger unlimited simultaneous recomputation.

## 5. Trade-offs

Cache improves latency but introduces staleness and invalidation complexity. Eviction/invalidation races, key cardinality and memory quotas matter. Replicated Redis may be appropriate operationally, but a replica is not a substitute for origin correctness.

## 6. Alternatives

CDN for safe public responses, application-local cache for small metadata, or no cache where requests are personalized/unique. Cache keys and isolation must still be complete. For coordination with hard guarantees, use a suitable durable authority rather than assume an expiring lease proves exclusivity.

## 7. Interview answer

“I cache only contract-compatible results with complete keys and explicit freshness. I prevent stampedes and design Redis loss as bounded extra work, not a second outage. Permission and takedown correctness are separate from cache TTL.”

**Follow-ups:** Cache an empty result? Short negative TTL, only after a successful mandatory retrieval. TTL versus invalidation? Both help freshness; neither excuses unsafe authorization. Distributed lock expires mid-work? Use conditional ownership/fencing where writes require it; deduped computation alone may tolerate duplication.
