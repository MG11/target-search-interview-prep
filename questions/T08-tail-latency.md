# T08. Search p99 doubles. How do you diagnose and degrade safely?

**Role-based hypothetical, S01.** Not a personal incident story or Target architecture.

## 1. Definition

Tail latency is the slow portion of response distribution. Fan-out, queueing and stragglers amplify it; average latency can look healthy while users suffer.

## 2. How it works

Start with user impact, affected cohorts and SLO burn. Trace gateway/auth, queue wait, cache, each retrieval branch, fusion/ranking and serialization. Compare recent changes and resource saturation: thread/connection pools, GC, shards, CPU, rejected work and dependency timeouts.

Propagate a monotonic remaining deadline. Bound parallel branches and candidate counts; reserve response/cleanup time. Branch p99s do not simply add to end-to-end p99. A fan-out waits on the slowest required result, and correlated failures matter.

## 3. Why it is needed

Blind retries or adding threads can amplify queueing. Cancellation of a future may not cancel the underlying network operation; use client-level deadlines and isolated bounded resources.

## 4. Example

An illustrative 200 ms budget reserves 20 ms gateway, 100 ms parallel retrieval, 40 ms ranking, 20 ms response and 20 ms margin. If vector retrieval exceeds its share, lexical-only is allowed only by product contract. Authorization and required lexical retrieval are not optional.

Restore by safe rollback, admission control or shedding permitted expensive work. Communicate impact/status and mitigation owner. After restoration, reproduce, identify cause and add regression/load/canary guardrails.

## 5. Trade-offs

Circuit breakers/bulkheads prevent contagion but reduce successful coverage. Hedging can reduce tails but increases cost/load; use only with measurements and bounded cancellation. Stale fallback cannot bypass visibility or permission restrictions.

## 6. Alternatives

Optimize query/facets, choose better shard routing, improve caching, reduce reranking or scale the measured bottleneck. Horizontal scaling is useful when the resource really is parallelizable.

## 7. Interview answer

“I separate restoration from diagnosis, use stage traces and saturation to find the bottleneck, and enforce end-to-end deadlines with bounded pools. Degradation is explicit and policy-safe; I do not turn failed mandatory sources into empty successful results.”

**Follow-ups:** p95 okay, p99 bad? Examine rare cohorts, retries, skew and GC. More threads? Often worsens saturation. Success metric? Latency, genuine success/degraded mode, relevance, freshness and correctness, not just HTTP 200.
