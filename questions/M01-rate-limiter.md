# M01. Implement an in-memory rate limiter

**Engineering synthesis, not a reported question.** Lean Python 3 machine coding; 60 minutes.

## 1. Clarify requirements

Per-key token bucket, configurable positive capacity/refill rate, initial full bucket, integer weighted request cost, monotonic clock and thread-safe per-process decisions. Reject invalid arguments. Bound key count without evicting active keys to reset their quota.

No distributed/global limit, persistence or HTTP server. Clock injection makes tests deterministic.

## 2. Entities and responsibilities

`Bucket(tokens:float, updated_at:float, last_seen:float)` holds mutable local quota state. `LimiterCapacityError` signals exhausted key storage, not an allowed request. `TokenBucketLimiter` owns capacity:int, refill_per_second:float, max_keys:int=10_000, _clock:Callable[[],float], _buckets:dict[str,Bucket], _lock:Lock and _last_time:float or None.

## 3. Interfaces and contracts

`__init__(capacity:int,refill_per_second:float,max_keys:int=10_000,clock=monotonic)->None` validates finite positive configuration.

`allow(key:str,cost:int=1)->bool`: refill up to capacity, then atomically consume cost if enough tokens; denial consumes none. `prune()->int`: remove only keys idle long enough that their bucket would be completely full anyway. `_now()->float`: under lock, reject nonfinite or backward clock values. Constructor and methods raise explicit errors for invalid input/capacity.

## 4. Data structures

Hash map for expected O(1) per-key lookup; lock across read/refill/check/consume. Thread-safe dict operations alone cannot make that compound decision atomic.

## 5. Working implementation

Complete source/imports/models: [practice/rate_limiter.py](../practice/rate_limiter.py). Runnable demo: [practice/demo.py](../practice/demo.py). Tests: [practice/test_practice.py](../practice/test_practice.py).

```python
from practice.rate_limiter import TokenBucketLimiter

now = [0.0]
limiter = TokenBucketLimiter(2, 1.0, clock=lambda: now[0])
print(limiter.allow("client"))  # True
print(limiter.allow("client"))  # True
print(limiter.allow("client"))  # False
now[0] = 1.0
print(limiter.allow("client"))  # True
```

Invariant: `0 <= tokens <= capacity`, and an accepted request subtracts its cost in the same critical section as refill. Idle time generates `elapsed × rate`, capped at capacity.

## 6. Validation and edge cases

Reject empty key, bool/noninteger capacity/cost, cost>capacity, nonfinite/nonpositive refill, backward/nonfinite clock and nonpositive max_keys. Burst capacity and long idle refill work normally.

Do not delete recently denied/empty buckets to reclaim memory: re-creation would grant a fresh burst. Safe pruning waits capacity/refill seconds since last use; this is conservative and does not reset unavailable quota. At key capacity, expose a capacity error; a caller must choose HTTP overload policy, not disguise it as rate-limit success.

## 7. Unit tests

Fractional refill, long idle cap, independent keys, weighted requests, concurrent callers, max-key refusal, safe versus unsafe prune and invalid clock/configuration. Concurrency test uses fixed clock and asserts exactly capacity accepted attempts.

`python3 -m unittest practice.test_practice.LimiterTests`

## 8. Demonstrate execution

`python3 -m practice.demo limiter` -> `True`, `True`, `False`, `True`.

No sleeps or external calls. Python 3.10+ is required by the union-type syntax used across the package.

## 9. Complexity and trade-offs

### Distributed HLD walkthrough

**This is a production design extension. The runnable limiter remains single-process and in-memory.** Use a one-hour HLD conversation: 10 minutes requirements/scale, 15 model/API/architecture, 15 atomic decisions, 10 failure/recovery and 10 alternatives.

**Mental model: tokens are permission tickets.** A bucket holds a bounded burst of tickets and refills steadily. A request must atomically take enough tickets before it enters the protected service. Several servers cannot safely each hand out a full copy of the same global quota.

![Distributed token-bucket admission, atomic state and failure policy](../diagrams/rate-limiter-detailed.png)

[Editable diagram](../diagrams/rate-limiter-detailed.svg).

#### 1. Clarify scope

Assume server-side limits per authenticated tenant/user/route, weighted request cost, configurable burst capacity and sustained refill. Ask whether limits are strict financial/security constraints or best-effort overload protection, whether quotas span regions, and what happens if the decision store is unavailable. Do not silently choose fail-open.

#### 2. Functional requirements

Resolve trusted identity/rule, atomically refill/check/consume, return allow/deny plus wait information, and protect origin work. Reload versioned rules without unintentionally resetting quota. Anonymous limits need an explicitly trusted IP/proxy policy; caller-supplied user headers are not authoritative identities.

#### 3. Non-functional requirements

Illustrative workload: 100,000 admission checks/s with p99 decision overhead below 5 ms in-region. These require measurement. No negative bucket balance under one active decision authority is a correctness invariant. Strict durability across failover is a separate promise; ordinary asynchronous Redis replication may not provide it.

#### 4. Capacity estimates

Assume 1M active buckets and 100 bytes raw state/key estimate: about 100 MB before actual Redis object/key overhead, replicas and headroom. Every request consumes a store operation; at 100,000 checks/s, a "small limiter" can be a high-throughput service. Ten balanced shards average 10,000 checks/s each, but a hot shared quota does not distribute merely by adding shards.

#### 5. Entities and rule model

`Rule` contains logical rule ID/version, scope, capacity, refill rate and cost policy. `Bucket` contains tokens, last refill time and applied rule metadata. The key includes trusted tenant/principal, route class and logical rule identity.

Do not blindly include each new rule version in a fresh bucket key: that can grant a fresh burst during every rollout. Atomically migrate/cap existing state or explicitly define the reset policy.

#### 6. Decision interface

An internal `check(scope, rule_id, cost)` returns `{allowed, remaining, retry_after_ms, rule_version}`. Only an allow forwards origin work. A denied public request returns 429 with an appropriate `Retry-After`; a decision-store outage returns the chosen explicit unavailable/degraded policy, not a success-shaped denial with invented tokens.

Validate impossible costs (`cost > capacity`), unsupported rules and identities explicitly. A request should not trust caller-provided cost; derive it from the protected operation.

#### 7. Storage choice

Redis can implement one bucket decision atomically with a short Lua script/function. Keep state for a bucket on one shard; multiple keys in a Redis Cluster script require compatible slots and a bounded scope. A consensus-backed authority may be necessary for strict quotas that cannot tolerate lost admissions or split ownership.

Use a consistent chosen time source for distributed decisions, such as supported authority-side time, with rollback/skew handling. A process-local monotonic clock is appropriate for the existing local code, but cannot directly compare timestamps across unrelated servers.

#### 8. Architecture

The first lane routes a request through identity/rule resolution to the limiter decision, then forwards allowed work or returns denial. The second lane expands the atomic decision: load state/time, refill, compare cost, conditionally debit and store. The third lane addresses rule rollout, state ownership/failover and overload policy.

The atomic lane executes inside the chosen bucket authority, not as four separate network writes. A stateless limiter adapter or gateway can call it; a separate limiter microservice is optional.

#### 9. Component responsibilities

Identity establishes who is limited; rule distribution defines policy; the authority serializes a key's decisions; the adapter maps decisions/errors to API behavior; monitoring exposes denied traffic, latency and degraded mode. Rate limiting is distinct from concurrency limiting: a legal request rate can still overwhelm a slow origin, so bounded in-flight work may also be needed.

#### 10. Atomic algorithm and example

Within one atomic operation calculate:

`available = min(capacity, old_tokens + max(0, now - last_refill) * rate)`.

If `available >= cost`, subtract cost and allow; otherwise retain the available balance and deny. Store the updated balance/time in either case. For a feasible denied cost, estimated wait is `(cost - available) / rate`; it is advisory because other requests can consume intervening tokens.

With capacity 5 and rate 2/s, five immediate cost-1 requests succeed and the sixth is denied. After 250 ms only 0.5 tokens exist, so another cost-1 request is denied. After another 250 ms one token exists and one request may succeed. Two servers racing for that final token cannot both consume it under one atomic authority.

If four app processes each run the local capacity-5 limiter independently, they permit up to 20 immediate requests for the same supposed global key. Local correctness is not global enforcement.

#### 11. Scaling and global limits

Shard independent keys and constrain hot keys. Per-region buckets multiply a global quota unless budgets are explicitly divided. A single owning region preserves one serialized budget but adds latency/partition dependence.

For strict global budgets, preallocate bounded token grants and debit centrally before local spending; unused grants reduce utilization. Partitioned regions cannot independently mint replacement grants. Loose best-effort limits may instead accept bounded overshoot, but that is a different contract.

#### 12. Expiration and caching

Expire idle state only when recreating a full bucket cannot grant unavailable quota. Waiting at least `capacity/refill_rate` after last activity is conservative for a stable rule. Rule changes require compatible cleanup semantics. Arbitrary eviction of depleted active keys resets limits and defeats enforcement.

Cache rules with a defined rollout/expiry protocol; do not cache allow decisions for unrelated requests. A Redis deployment allowing arbitrary bucket eviction undermines strict enforcement, so capacity pressure needs an explicit overload policy.

#### 13. Failures, ambiguity and tests

If the store applies a debit but the reply is lost, a naive retry can debit twice. For coarse abuse protection, a conservative extra charge may be accepted. If one logical admission must not be charged twice, use a bounded atomically checked decision ID/result ledger, with a carefully scoped contract so the same grant cannot authorize multiple forwarded requests.

Test concurrent last-token requests, time rollback, fractional refill, weighted cost, key cleanup, rule rollout, key exhaustion, failover and decision timeout. Monitor decision p99, 429s by scope, state capacity, store saturation and fail-open/degraded events. Avoid high-cardinality principal IDs or PII in metric labels.

#### 14. Replication and recovery

Redis atomicity protects a decision on its active authority; it does not prove linearizable durability across asynchronous failover. A lost debit can allow overshoot. Fence ownership and use replication/consensus matching the promised strictness, or explicitly document that enforcement is approximate across failover/restart.

During outage, strict sensitive endpoints fail closed/unavailable. Best-effort endpoints may use conservative local protection with a disclosed approximate limit. Neither policy is universally correct. Reopening must consider restored bucket state, rule compatibility and outstanding grants.

#### 15. Trade-offs and follow-ups

Token buckets permit a controlled burst with steady refill. Fixed windows are simpler but permit boundary bursts; sliding logs retain per-request timestamps; sliding counters approximate rolling windows. Choose by the requested quota semantics.

**Why not local locks?** They serialize only one process. **Why not Redis for every strict quota?** Single-key atomicity is not a guarantee against failover loss or regional split ownership. **MVP first?** In-region per-key authority, measured overhead, explicit failure policy and safe cleanup; multi-region grants and complex rule combinations only when required.

Expected O(1) `allow`, O(K) `prune` and O(K) memory for retained keys. One lock limits very high local concurrency; stripe locks only if measurements justify complexity.

Fixed windows are simpler but allow boundary bursts; sliding logs are exact but retain request timestamps. Token buckets allow bounded bursts with a sustained rate. A distributed Redis script can make one key's update atomic, but failover/replication, time source and regional limits still require a contract. This local limiter's quota multiplies across processes and resets on restart.

**Spoken:** “I atomically refill and consume tokens under a lock using monotonic time. I also protect the less obvious invariant: cleanup cannot reset an active client's exhausted quota.”
