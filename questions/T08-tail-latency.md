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

### Design walkthrough

![Deadline-aware search, stage diagnosis and policy-safe mitigation](../diagrams/tail-latency-detailed.png)

[Editable diagram](../diagrams/tail-latency-detailed.svg).

**Mental model: a group meal finishes when the last required dish arrives.** Parallel work saves time, but one slow required branch can still hold up the entire request.

The first lane is the deadline-aware request. The gateway establishes one monotonic end-to-end deadline, authorizes and resolves a compatible cache entry. On misses, lexical/vector calls run in parallel. They receive only their allocated remaining time, not a fresh full request deadline. Fusion/ranking and response assembly have reserved time after retrieval.

The second lane diagnoses a regression. Start with affected users/cohorts and error-budget burn. Traces separate queue wait from active processing. Compare cache hits, branch timeouts, shard skew, reranker cost, CPU/GC and connection pools against the previous deployment. A slow dependency and an overloaded caller queue can produce similar total durations but require different fixes.

The third lane restores service. Roll back a causal change if safe, bound admission and shed only product-approved optional work. Reduce reranking/vector work when allowed; preserve mandatory lexical/authorization boundaries. Verify genuine success, explicit degraded modes, relevance and freshness alongside latency.

**Quantile intuition:** if a request waits for ten independent required branches and each has probability 0.99 of completing within a chosen time, the probability all finish within that time is `0.99^10`, about 90.4%, not 99%. Real branch delays may be correlated, so this illustration is not a prediction; it shows why individual backend p99s do not establish request p99.

For the illustrative 200 ms budget, gateway takes 20, parallel retrieval up to 100, ranking 40, response 20 and reserve 20. Lexical at 60 ms and vector at 90 ms consume roughly 90 ms of parallel waiting, not 150. If vector exceeds its branch deadline, stop waiting and return lexical-only only if lexical and required checks succeeded.

Cancel/ignore late results, but also configure underlying client deadlines. Cancelling a future alone may leave its socket/CPU work running. Unbounded abandoned work can exhaust resources even while user responses look fast.

**Queueing intuition:** at 10,000 QPS and assumed mean residence 100 ms, Little's Law gives about 1,000 in-flight requests. If mean residence rises to 300 ms at the same throughput, that becomes about 3,000. More threads can enlarge the queue rather than fix a saturated index.

**Check the design:** optional timeout has a truthful mode; mandatory failure is explicit; late work does not consume unbounded resources; retries fit the remaining budget; recovery is measured by user-visible outcomes, not merely lower average latency.

An illustrative 200 ms budget reserves 20 ms gateway, 100 ms parallel retrieval, 40 ms ranking, 20 ms response and 20 ms margin. If vector retrieval exceeds its share, lexical-only is allowed only by product contract. Authorization and required lexical retrieval are not optional.

Restore by safe rollback, admission control or shedding permitted expensive work. Communicate impact/status and mitigation owner. After restoration, reproduce, identify cause and add regression/load/canary guardrails.

## 5. Trade-offs

Circuit breakers/bulkheads prevent contagion but reduce successful coverage. Hedging can reduce tails but increases cost/load; use only with measurements and bounded cancellation. Stale fallback cannot bypass visibility or permission restrictions.

## 6. Alternatives

Optimize query/facets, choose better shard routing, improve caching, reduce reranking or scale the measured bottleneck. Horizontal scaling is useful when the resource really is parallelizable.

## 7. Interview answer

“I separate restoration from diagnosis, use stage traces and saturation to find the bottleneck, and enforce end-to-end deadlines with bounded pools. Degradation is explicit and policy-safe; I do not turn failed mandatory sources into empty successful results.”

**Follow-ups:** p95 okay, p99 bad? Examine rare cohorts, retries, skew and GC. More threads? Often worsens saturation. Success metric? Latency, genuine success/degraded mode, relevance, freshness and correctness, not just HTTP 200.
