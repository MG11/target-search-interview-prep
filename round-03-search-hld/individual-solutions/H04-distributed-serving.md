# H04. Distributed serving under one deadline: fan-out, cancellation and partial failure

> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**: this is not a
> reported Target interview question. It was chosen from your relayed recruiter
> guidance ([R3-S01](../sources.md#user-supplied-and-role-evidence)). It also
> reflects the role's multi-system serving under tight deadlines, partial
> degradation and P0 leadership requirements
> ([R3-S02](../sources.md#user-supplied-and-role-evidence)).
>
> - **Adjacent report:** a Senior Bengaluru Round 3 report published 19 May 2024
>   discussed caching and resilience in another product context
>   ([R3-S06](../sources.md#adjacent-round-3-reports-publication-dates-only)).
>   It informs emphasis only.
> - **Dates:** no date asked (original practice).
> - **Supplemental knowledge:** the JVM, gRPC and Elasticsearch behavior here is
>   general engineering knowledge, not material read for this round; verify it
>   against your JDK and library versions.
> - **Assumptions:** every number is an interview assumption.
> - **Related root answers:** [T08 tail latency](../../questions/T08-tail-latency.md)
>   and [J02 JVM concurrency](../../questions/J02-jvm-concurrency.md) cover the
>   fundamentals; this answer is the full system design.

**Practice prompt:** one search request depends on query understanding, 8
lexical shards, 8 ANN shards, a feature store, a reranker, price and stock
hydration and a policy blocklist. It must answer within 200 ms at 10k QPS.
Design deadline propagation, fan-out and merge, JVM cancellation, isolation,
partial versus mandatory failures, cache loss and slow channels. Then explain
how you would lead a P0.

## Prerequisites

Have these ready before the 60-minute route. They are background, not
dependencies: the answer below stands alone. Do the self-check first and open a
link only for a question you can't answer in about a minute.

| Prerequisite | Type | Why this answer needs it |
|---|---|---|
| [H01 Hybrid product search](H01-hybrid-product-search.md) | Earlier answer | The lexical, ANN and reranking calls this answer fans out under one deadline |
| [C8 JVM concurrency and cancellation](../concepts.md#c8-jvm-concurrency-and-cancellation) | Concept | Deadline propagation, cooperative cancellation and bounded executors |
| [C9 Resilience patterns](../concepts.md#c9-resilience-patterns) | Concept | Tail amplification, bulkheads, breakers, retries, hedging and failure classes |
| [T08 p99 doubles: diagnose and degrade](../../questions/T08-tail-latency.md) | Refresher | Tail-latency diagnosis and safe degradation |
| [J02 Executors and CompletableFuture](../../questions/J02-jvm-concurrency.md) | Refresher | How executors and futures shape request latency |
| [T06 Search caching and Redis failure](../../questions/T06-redis.md) | Refresher | Cache loss, stampedes and request coalescing |
| [B03 Production incident](../../questions/B03-incident.md) and [leadership track](../../rounds/leadership.md) | Own experience | Prepare your own real incident for the P0 drill; nothing is invented here |

**Self-check**

1. A request fans out to eight shards, each slow on 1% of calls. Roughly what
   share of requests waits on at least one slow call?
   ([C9](../concepts.md#c9-resilience-patterns))
2. Does `CompletableFuture.cancel(true)` stop the remote work? What actually
   does? ([C8](../concepts.md#c8-jvm-concurrency-and-cancellation))
3. When do you send a hedged request, and what caps its extra load?
   ([C9](../concepts.md#c9-resilience-patterns))

## 60-minute interview route

| Minutes | Sections | Conversation |
|---|---|---|
| 0-5 | 1 | Dependencies, which are mandatory, deadline ownership, runtime |
| 5-12 | 2-4 | Requirements, SLOs, Little's law, tail amplification, merge traffic |
| 12-20 | 5-7 | Request context, branch classes, invariants, contracts and configuration |
| 20-35 | 8-10 | Architecture; normal, slow-shard, cache-loss and slow-client sequences |
| 35-48 | 11-13 | Load shedding, retries and hedges, breakers, failure table |
| 48-55 | 14-15, P0 | Availability, the P0 drill, runtime alternatives |
| 55-60 | Close | Follow-ups and the two-minute summary |

## 1. Clarifying questions

| Question | Assumption if unanswered |
|---|---|
| Who owns the deadline? | The search API owns a 200 ms server-side deadline; callers may pass a shorter one |
| Which dependencies are mandatory? | Section 3 classifies them; product agrees to the degraded modes up front |
| Can partial results be shown? | Yes, labelled, for discovery queries; not for identifier lookups that miss |
| Runtime and RPC? | JVM services in Java 21 and Kotlin, gRPC internally, Netty at the edge |
| Traffic shape? | 10k peak QPS, 3k average; sale peaks arrive within minutes |
| Who is on call? | Search platform on-call; the Lead is the incident commander for P0s |

## 2. Functional requirements

1. Create **one** deadline per request and propagate the remaining time to
   every downstream call.
2. Fan out in parallel with a per-branch budget; merge a global top-K
   deterministically.
3. Classify each dependency as mandatory, degradable or optional, and return an
   explicit `mode` with a `degraded` list.
4. Cancel abandoned work end to end, at the transport level, not just in the
   caller.
5. Isolate dependencies with bulkheads, circuit breakers and outlier ejection.
6. Shed load by priority and expose kill switches for optional branches.
7. Emit per-branch telemetry, so an incident commander can see which dependency
   is hurting the request.

## 3. Nonfunctional requirements and SLOs

| Property | Target (assumption) |
|---|---|
| Latency | p99 ≤ 200 ms and p50 ≤ 80 ms at the search API |
| Availability | 99.95% of requests return useful results; labelled degraded results count |
| Wasted work | < 1% of downstream CPU spent after the caller gave up |
| Hedge overhead | ≤ 5% extra shard requests |
| Detection | P0 conditions page within 2 minutes |
| Recovery | P0 mitigated within 30 minutes (target, not a guarantee) |

**Dependency classes:**

| Dependency | Class | Behavior when it fails or misses its budget |
|---|---|---|
| Index eligibility clause | Mandatory | It's part of every shard query, so it can't be skipped |
| Lexical retrieval | Mandatory for identifier queries; one of two branches for discovery | An identifier missing from available shards returns `503`, never "not found" |
| ANN retrieval | Optional when lexical succeeded | `lexical_only` |
| Query understanding and spelling | Optional | Raw query, `qu_skipped` |
| Query encoder | Optional | `lexical_only` |
| Feature store and reranker | Optional | `fused_order` |
| Price and stock hydration | Degradable | Indexed values with a freshness label; checkout revalidates |
| Policy blocklist (recalls) | Mandatory | Local replicated snapshot; stale beyond 10 min alerts; missing fails closed |
| Facets beyond the top 5 | Optional | Omitted under load |

## 4. Capacity estimates

**Assumptions:** 10k peak QPS, a 30% result-cache hit rate (7,000 retrieval
QPS), 60 API pods per region, and the H01 shard layout (8 shards × 11 copies).

| Quantity | Calculation | Result |
|---|---|---|
| Requests in flight, worst case | Little's law: 10,000 × 0.2 s | 2,000 per region |
| Requests in flight, typical | 10,000 × 0.08 s | 800 |
| API pods | 10,000 / 250 QPS per pod × 1.5 headroom | 60 pods |
| Shard RPCs | 7,000 × 8 shards × 2 branches | 112,000/s |
| Other RPCs | Encoder 1,120 + features 7,000 + reranker 7,000 + hydration 10,000 + QU 7,000 | about 32,000/s |
| **Total downstream RPCs** | | **about 144,000/s** |
| Chance at least one of 8 shards exceeds its p99 | 1 − 0.99^8 | **7.7%** |
| Same for 16 shard calls (both branches) | 1 − 0.99^16 | **14.9%** |
| Per-call tail needed for a 1% request tail over 16 calls | 1 − 0.99^(1/16) | 0.063%, about each shard's p99.94 |
| Hedge budget | 5% × 112,000 | 5,600 extra shard RPCs/s |
| ANN in-flight per pod | (7,000 / 60) × 8 × 0.05 s | about 47; bulkhead limit 96 |
| Merge payload with per-shard top 300 + 200 | 4,000 candidates × 32 B | 128 KB per request; 896 MB/s (about 7.2 Gbps) |
| Merge payload with per-shard k' = 72 + 56 | 1,024 × 32 B | 32.8 KB per request; 229 MB/s |
| Retrieval load if the result cache is lost | 10,000 / 7,000 | +43%, as in H01 |

**When per-shard k' = 72 is safe for a global top 300:** suppose the merged
units are placed on shards independently of their scores. Then each global
top-300 unit lands on a given shard with probability 1/8, and the per-shard
count is Binomial(300, 1/8): mean 37.5, standard deviation 5.7.

- **Lexical:** the chance that any of the 8 shards holds more than 72 of the
  global top 300 is about 1.2 × 10⁻⁷ per request.
- **ANN:** for a global top 200 with k' = 56, it's about 1.1 × 10⁻⁸.

That cuts merge traffic about 3.9× for a negligible, quantified loss.

**The caveat matters here:** H01 routes by `parent_id`, so all variants of one
parent sit on the same shard. If shards return variants, several top hits can
arrive from one shard together and the binomial bound is too optimistic. Two
honest options:

1. Collapse to one hit per parent inside each shard (routing makes that
   correct), so the merged units are parents.
2. Log the per-shard count of the global top-K in production and set k' at its
   observed p99.99 plus a margin.

H01's exact per-shard top 300 remains the simple default; this is the
optimization to reach for when merge bandwidth or serialization shows up in
profiles.

## 5. Entities, invariants and data model

| Entity | Fields |
|---|---|
| `RequestContext` | `request_id`, monotonic `deadline_nanos`, `priority`, `mode`, `degraded` set, cancellation handle |
| `BranchSpec` | `name`, `class` (mandatory, degradable, optional), `budget_ms`, `min_useful_ms`, bulkhead, breaker, hedge policy, fallback |
| `BranchResult` | `status` (ok, timeout, rejected, breaker_open, error), payload, latency, replica |
| `ShardHit` | `id`, `score`, `sort_keys`, `shard`, `generation` |

**Invariants:**

- **D1, one deadline:** each call receives `min(branch budget, remaining − reserve)`.
  A call isn't started if that is below `min_useful_ms`.
- **D2, no orphan work:** when a branch deadline passes or the response is
  written, every outstanding call is cancelled at the transport level.
- **D3, mandatory or explicit failure:** a mandatory failure never turns into a
  silently wrong answer, such as "no results" for an unreachable shard.
- **D4, bounded extra load:** hedges ≤ 5% of shard calls; at most one retry, only
  for idempotent reads, only within budget; a retry budget caps retries at 10%
  of calls.
- **D5, isolation:** each dependency has its own bulkhead and connection pool,
  so one slow dependency can't starve another.
- **D6, honest caching:** partial responses are cached only with their mode, for
  10 s, and never as `full`.

## 6. API design and contracts

**External response metadata:**

```json
{
  "request_id": "r-7f3a",
  "mode": "partial",
  "degraded": ["ann_shard_5", "reranker"],
  "coverage": {"lexical": "8/8", "ann": "7/8"},
  "results": ["..."]
}
```

**Internal shard contract (gRPC):**

```text
rpc Query(ShardRequest) returns (ShardResponse)
ShardRequest  { query, filter_ast, k, index_generation, request_id }   deadline: grpc-timeout
ShardResponse { hits[(id, score, sort_keys)], shard_id, replica_id, timed_out, examined }
```

- The deadline travels as a **relative** timeout (`grpc-timeout`), not an
  absolute wall-clock time, so clock skew between hosts doesn't matter.
- Shards check cancellation inside scoring loops, for example every 1,024
  documents, and return their best partial top-k with `timed_out=true` when the
  deadline is close. Elasticsearch's search `timeout` is a documented example of
  this best-effort behavior.

**Deadline propagation and cancellation in Java (gRPC futures stub):**

```java
long budgetMs = Math.min(spec.budgetMs(), ctx.remainingMillis() - RESERVE_MS);
if (budgetMs < spec.minUsefulMs()) {
    return BranchResult.skipped(spec.name());
}
ListenableFuture<ShardResponse> call = annStub
        .withDeadlineAfter(budgetMs, TimeUnit.MILLISECONDS)
        .query(request);
ctx.onComplete(() -> call.cancel(true));   // cancel(true) makes gRPC's future cancel the ClientCall
```

**Branch configuration** (versioned and pushed; changing it is a deploy):

```yaml
branches:
  ann:
    class: optional
    budget_ms: 60
    min_useful_ms: 15
    hedge_after: observed_p95      # about 25 ms
    hedge_budget_pct: 5
    bulkhead_max_in_flight: 96
    breaker: {failure_rate_pct: 50, slow_call_ms: 60, slow_rate_pct: 50, window_s: 10, open_s: 5}
  reranker:
    class: optional
    budget_ms: 30
    min_useful_ms: 10
    fallback: fused_order
```

## 7. Storage, schemas and indexes

Serving is stateless per request; state lives in these places:

| State | Where | Why |
|---|---|---|
| Branch specs, budgets, kill switches | Versioned config service; a local snapshot on each pod | A config outage can't stop serving |
| Breaker and adaptive-limit state | Per pod, in memory | Local decisions within milliseconds; no shared dependency |
| Result and cursor caches | Redis cluster (H01), plus an in-process L1 for about 10k head queries | L1 survives a Redis loss |
| Policy blocklist | Local replicated snapshot with a watermark | Mandatory, so it can't be a remote call on the hot path |
| Telemetry | Kafka → metrics and traces | Per-branch latency, status and coverage |

## 8. High-level architecture

![Distributed serving architecture, left to right](../diagrams/h04-distributed-serving-architecture.png)

[Editable SVG](../diagrams/h04-distributed-serving-architecture.svg) ·
[text companion](../diagrams/text-diagrams.md#h04-distributed-serving-architecture)

- **Request lane:** clients → global load balancer → edge with admission
  control and priority classes → search API.
  - The API holds the deadline manager, per-dependency clients and the merger.
  - Each client has a bulkhead, a breaker, outlier detection and a hedge policy.
- **Dependency lane:** query understanding and encoder, lexical shard groups,
  ANN shard groups, feature store and reranker, hydration, the local policy
  snapshot.
- **Response lane:** merger and degrade policy → response writer, which
  respects Netty channel writability for slow clients.
- **Operations lane:** SLO burn alerts, per-branch dashboards, kill switches,
  game-day fault injection and the incident runbook.

## 9. Component responsibilities

| Component | Responsibility | Key detail |
|---|---|---|
| Admission control | Reject or queue by priority before work starts | Adaptive concurrency limit per pod; bots and deep pages shed first |
| Deadline manager | Monotonic deadline; computes each branch budget | Uses `System.nanoTime`, never wall-clock time |
| Fan-out executor | Starts branches in parallel and collects results | Async gRPC stubs or virtual threads; never blocks Netty event loops |
| Dependency client | Bulkhead, breaker, outlier ejection, hedge, cancellation | Separate connection pools per dependency |
| Merger | k-way heap merge of shard top-k; ties by (score desc, id asc) | O(S × k' × log S); deterministic output |
| Degrade policy | Applies the class table; sets `mode`, `degraded`, `coverage` | Product-approved; tested like code |
| Response writer | Streams the response; honours writability | Bounded outbound buffer; write timeout |
| Kill switches | Disable ANN, reranker, facets or personalization within seconds | Pre-approved, audited, scoped by percentage |

**JVM cancellation facts that shape the design:**

- **`CompletableFuture.cancel(true)` doesn't interrupt anything.** Its Javadoc
  says the flag has no effect. It completes the future, and the socket and CPU
  work continue.
  - `orTimeout` and `completeOnTimeout` behave the same way.
  - Use the RPC library's own cancellation: gRPC deadlines,
    `Context.CancellableContext`, or cancelling the gRPC future, which cancels
    the `ClientCall`.
- **Kotlin coroutines cancel cooperatively.**
  - `withTimeout` cancels suspension points, but a blocking call inside keeps
    running unless wrapped in `runInterruptible` or given its own client
    deadline.
  - Use `supervisorScope` so an optional child's failure doesn't cancel
    siblings.
  - Never swallow `CancellationException`.
- **Virtual threads** (Java 21) make blocking cheap, but they don't add
  cancellation; deadlines are still required.
  - On JDK 21 to 23, blocking inside `synchronized` pins the carrier thread.
    JDK 24 removed most of that pinning.
- **Structured concurrency** (`StructuredTaskScope`) was still a preview API in
  the JDK releases I know, through JDK 25. Check its status in your JDK before
  depending on it.
- **Never block a Netty event-loop thread.** Blocking clients run on bounded,
  per-dependency executors.

## 10. Critical request sequence

![Distributed serving sequence, left to right](../diagrams/h04-distributed-serving-sequence.png)

[Editable SVG](../diagrams/h04-distributed-serving-sequence.svg) ·
[text companion](../diagrams/text-diagrams.md#h04-distributed-serving-sequence)

### A. Normal request (times relative to arrival)

| Time (ms) | Step |
|---|---|
| 0 | Edge admits the request (priority interactive). Deadline = now + 200 ms |
| 0-10 | Parse, authorize, check caches: miss |
| 10-25 | Query understanding and encoding in parallel |
| 25-85 | 16 shard calls in parallel, each with `grpc-timeout` ≈ 50 ms. At t = 50 ANN shard 5's primary still hasn't answered, past its observed p95 of about 25 ms, so a hedge goes to another replica with the remaining branch time |
| 60 | The hedge answers first. The primary call is cancelled: the server sees `Context.isCancelled()` and stops scoring |
| 85-90 | Merge 4,000 candidates; fusion and collapse |
| 90-120 | Features and rerank |
| 120-150 | Hydrate the visible page |
| 150-170 | Serialize and write. 30 ms of reserve remains unused |

### B. ANN shard 5 slow on every replica

1. Both the primary and the hedge are slow. At the branch deadline the API stops
   waiting and cancels both calls (D2).
2. ANN is optional and lexical succeeded, so the response is
   `mode=partial`, `coverage.ann = 7/8`, with `degraded: ["ann_shard_5"]`.
3. The breaker for that shard group trips after the slow-call rate passes 50%
   over 10 s. Later requests skip it immediately and spend no wasted budget.
4. The partial response is cached for 10 s with its mode (D6).

### C. Redis result cache lost

1. Hit rate drops to 0 and retrieval rises from 7,000 to 10,000 QPS (+43%).
2. L1 in-process caches keep the head queries served.
3. Single-flight coalescing allows one computation per cache key per pod.
4. Admission control sheds bots and deep pages first if shard p99 climbs.
5. If a zone is also lost, kill switches drop ANN for head queries and facets
   beyond the top 5 (H01, section 13).

### D. Slow channels

- **Slow downstream channel:** one replica's connection suffers packet loss. Its
  HTTP/2 connection stalls every multiplexed stream.
  - Outlier detection ejects that replica after 5 consecutive failures or a
    p99 three times its peers, for 30 s, with at most 20% of replicas ejected.
  - Using 2 connections per backend limits the blast radius of one stalled
    connection.
- **Slow client channel:** a mobile client reads slowly, so Netty reports the
  channel unwritable.
  - The writer stops producing until it's writable again, under a bounded
    high-water mark.
  - A write timeout closes connections idle for more than 10 s.
  - The slow client never holds a request thread or unbounded memory.

## 11. Scaling, partitioning, hot keys and regions

- **Stateless API:** scale on concurrency, not CPU alone. Adaptive concurrency
  limits per pod (gradient-style) find the knee of the latency curve and reject
  above it.
- **Priority classes:**
  1. Interactive search
  2. Autocomplete
  3. Internal batch
  4. Bots and crawlers
- **Fan-out width:** past about 32 shards, add a merge tier so each node merges
  ≤ 8 children. That bounds per-request connections and the tail of the max.
- **Hot keys:** head queries are served from L1 and Redis; single-flight per key
  prevents stampedes.
- **Regions:** active-active with each region sized for 100% of traffic (H01).
  Global load balancing fails a region out on SLO burn, and requests never
  cross regions mid-flight.

## 12. Caching, queues, retries, backpressure and DLQs

| Mechanism | Policy | Reason |
|---|---|---|
| Hedging | Only for idempotent shard reads; after the observed p95; token-bucket budget of 5% | Cuts the tail without doubling load |
| Retries | At most one, only if remaining > 2 × the dependency's p50; global retry budget 10% | Prevents retry storms during an outage |
| Backoff | Not used inside a 200 ms request; used by async callers with jitter | A sleep inside the deadline only wastes budget |
| Bulkheads | Semaphore per dependency for async calls; bounded pools for blocking clients | A full bulkhead fails fast into the fallback |
| Breakers | Failure-rate and slow-call-rate windows; half-open probes | Stops spending budget on a known-bad dependency |
| Client-side throttling | Reject locally when the backend's accept ratio falls | Saves backend capacity during overload |
| Caches | L1 + Redis; partial results 10 s; stale-while-revalidate for head queries | Survives cache loss and spikes |
| Queues | None on the request path; telemetry is async and drops overflow with a counter | Queues add latency |
| DLQ | None on the read path | Nothing durable to retry |

## 13. Bottlenecks and failure scenarios

| Failure | Detection | Behavior | Recovery |
|---|---|---|---|
| One slow replica | Per-replica p99 | Hedge, then outlier ejection | Replace the node |
| A whole shard down | No healthy replica | Discovery: `partial`; identifier miss: `503` | Restore from snapshot |
| Encoder down | Error rate, breaker | `lexical_only` | Roll back or scale |
| Feature store slow | Slow-call rate | `fused_order` | Breaker; investigate hot keys ([H06](H06-ranking-feature-store.md)) |
| API GC pauses | GC logs, pause histograms | Hedges and the reserve absorb short pauses | Tune heap and allocation; ZGC or G1 |
| Event-loop blocking | Event-loop lag metric | Latency for every request on that loop | Move blocking calls to bounded executors |
| Retry storm | Retry-budget exhaustion | Retries stop; fallbacks apply | Fix the root cause first |
| Redis lost | Hit rate | L1 + single-flight + shedding (sequence C) | Rebuild the cluster; warm gradually |
| Slow client channels | Pending outbound bytes | Writability backpressure, write timeouts | None needed |
| Bad deploy or config | Canary SLO comparison | Automatic rollback | Postmortem |
| 2× traffic surge | Concurrency limit hits | Shed low priority first; kill switches for optional work | Scale out; pre-scale for known sales |
| Region outage | Health checks, SLO burn | Global failover | Pre-sized regions |

### P0 drill: leading the incident

**Severity:** P0 is declared when any of these hold:

- Search success < 95% for 5 minutes.
- p99 > 1 s for 5 minutes.
- Any ineligible item, such as a recalled product, is shown.

**Detection:** multi-window SLO burn-rate alerts. For example, burning 2% of
the monthly error budget in 1 hour pages immediately.

**Roles:**

- **Incident commander (the Lead):** decides; doesn't debug.
- **Operations lead:** runs the mitigations.
- **Communications lead:** posts updates every 15 to 30 minutes.
- **Scribe:** keeps the timeline.
- **Subject-matter experts:** paged as needed.

**First 30 minutes:**

| Time | Action |
|---|---|
| T+0 | Acknowledge the page; open the incident channel; declare severity |
| T+5 | Assign roles; snapshot dashboards; ask "what changed?" (deploys, config, traffic, dependencies) |
| T+10 | **Mitigate before diagnosing:** roll back the last change if correlated; use kill switches for optional branches; shed bots; fail over the region if the fault is regional |
| T+15 | First stakeholder update: impact, mitigation in progress, next update time |
| T+30 | Verify recovery on SLOs, not just on one graph; keep mitigations until stable |
| After | Blameless postmortem within 48 h; action items with owners and dates; runbook updates |

**Game-day drill** (in staging, or a controlled production canary with
pre-approval):

1. Inject +300 ms latency into ANN shard 5's replicas.
2. At the same time, flush 50% of the result cache.
3. **Expected:** hedges fire, the breaker opens, affected traffic is
   `partial` or `lexical_only`, p99 stays ≤ 250 ms, and alerts fire within 2
   minutes. The on-call follows the runbook without help.
4. **Abort:** stop the drill if user-facing success falls below 99%.
5. **Score it:** detection time, mitigation time, wrong turns, runbook gaps.

For a real-story version, prepare your own incident with
[B03](../../questions/B03-incident.md) and the
[leadership track](../../rounds/leadership.md). Don't borrow this scenario as
personal experience.

## 14. Replication, consistency, availability and recovery

- **Reads only:** serving has no writes to make consistent. Each request pins
  one index generation (H01), so partial results are still from one consistent
  index view.
- **Explicit degradation:** consumers see `mode` and `coverage`. Analytics
  excludes degraded responses from relevance metrics
  ([H08](H08-relevance-evaluation.md)).
- **Availability:** each shard has 11 copies over 3 zones, so the realistic
  risks are correlated: deploys, configuration, hot data, dependency overload.
  They are controlled by canaries, kill switches and bulkheads, not by more
  replicas.
- **Recovery:** RTO for a region is minutes (pre-sized failover). A dependency
  recovers through half-open breaker probes, so it isn't flooded on return.

## 15. Trade-offs, alternatives and future evolution

| Choice | Alternative | When the alternative wins |
|---|---|---|
| Async gRPC stubs or virtual threads | Reactive (Reactor) end to end | Very high fan-out with streaming; the team already runs reactive well |
| Kotlin coroutines for orchestration | Java `CompletableFuture` composition | Java-only codebase; careful transport-level cancellation either way |
| Hedging | Plain retries | Hedging only helps idempotent reads; retries suit async work |
| Partial results with labels | Fail the whole request | Correctness-critical queries, such as identifier lookups |
| Exact per-shard top-k | Binomial k' (section 4) | Merge bandwidth or serialization dominates |
| In-library resilience | Service mesh (Envoy) for outlier detection and retries | Many languages; uniform policy; at the cost of less request-aware fallbacks |
| Static budgets | Adaptive budgets from live per-branch latency | Very variable dependencies; needs careful guardrails |

**Evolution:** per-query cost models that decide fan-out width; tiered shards
for head and tail documents; learned admission control; budget-aware rerankers
that score fewer candidates when time is short.

## Cross-cutting concerns

- **Security:** authentication at the edge; mTLS between services; per-caller
  quotas, so an internal batch job can't starve interactive search; request ids
  in logs, never user PII.
- **Idempotency:** every downstream call is a read, so hedges and retries are
  safe. Writes (telemetry) are fire-and-forget and deduplicated downstream by
  event id.
- **Observability:**
  - Per-branch latency histograms
  - Status counts (ok, timeout, rejected, open)
  - Coverage distribution
  - Mode mix
  - Hedge rate
  - Retry-budget usage
  - Wasted work after cancellation
  - Event-loop lag
  - GC pauses
  - Per-replica outliers
  - One trace per request across every branch
- **Testing:**
  - Unit tests for the degrade policy table.
  - Fault-injection tests per dependency: slow, error and hang.
  - Cancellation tests asserting the server stops work.
  - Load tests at 2× peak.
  - Soak tests for leaks.
  - Chaos and game days as above.
- **Deployment and rollback:** canary with SLO comparison and automatic
  rollback. Branch configuration is versioned and rolled out like code.
- **Cost:** hedges cost ≤ 5% more shard work. The binomial k' halves merge
  CPU and network. The 30 ms reserve is cheaper than adding replicas for tail
  events.

## Interviewer follow-ups

1. **"How do you set per-branch budgets?"** Start from the 200 ms budget, give
   parallel stages the same window, keep a 30 ms reserve, and derive each
   branch's limit from its measured p99 under load. Then validate end-to-end p99
   with load tests, because branch p99s don't add.
2. **"What happens to a timed-out call?"** It must be cancelled at the
   transport. `CompletableFuture.cancel(true)` doesn't interrupt anything, so I
   rely on gRPC deadlines and cancelling the gRPC call, and servers check
   cancellation in their scoring loops.
3. **"Why hedge instead of retry?"** A hedge starts a second identical read
   while the first is still running, so it cuts tail latency without waiting
   for a failure. The 5% budget bounds the extra load.
4. **"When do you fail instead of degrade?"** When a mandatory dependency fails:
   eligibility can't be skipped, and an identifier lookup with a missing shard
   returns `503` instead of "not found".
5. **"How do you avoid a retry storm during an outage?"** Retry budgets,
   breakers, client-side throttling, and no retries for anything past its
   budget.
6. **"The result cache dies at peak. What happens?"** Load rises 43%. L1,
   single-flight and priority shedding hold the line, and kill switches remove
   optional work if a zone is also down.
7. **"How do you lead a P0?"** I take the incident commander role, assign
   operations, communications and scribe roles, mitigate first by rollback,
   kill switches and failover, communicate on a fixed cadence, and run a
   blameless postmortem with owned actions.
8. **"Why not structured concurrency?"** It's the cleanest model for
   cancelling sibling tasks, but `StructuredTaskScope` was a preview API
   through JDK 25. I'd confirm its status in our JDK before adopting it; the
   same discipline works with coroutines or gRPC contexts today.

## Two-minute spoken close

"Every request gets one monotonic 200 ms deadline, and each downstream call
receives the minimum of its branch budget and the remaining time, minus a 30
ms reserve. With 16 parallel shard calls, even a per-shard p99 means about 15%
of requests hit some tail. So I hedge idempotent shard reads after their p95,
capped at 5%, eject outlier replicas, and cancel everything we stop waiting
for at the transport level. In Java that means gRPC deadlines and call
cancellation, because `CompletableFuture.cancel` doesn't interrupt. In Kotlin,
cancellation is cooperative.

Each dependency has its own bulkhead and breaker, and a product-approved class.
Eligibility and identifier resolution are mandatory. ANN, reranking and facets
are optional and degrade to labelled modes, never to silent wrong answers.

Cache loss means 43% more retrieval, absorbed by L1, single-flight and
priority shedding. Slow channels are handled by outlier detection downstream
and writability backpressure towards clients.

In a P0 I act as incident commander: assign roles, mitigate first with
rollback, kill switches or failover, communicate every 15 to 30 minutes, then
run a blameless postmortem. We rehearse it with game days."
