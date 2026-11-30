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

Expected O(1) `allow`, O(K) `prune` and O(K) memory for retained keys. One lock limits very high local concurrency; stripe locks only if measurements justify complexity.

Fixed windows are simpler but allow boundary bursts; sliding logs are exact but retain request timestamps. Token buckets allow bounded bursts with a sustained rate. A distributed Redis script can make one key's update atomic, but failover/replication, time source and regional limits still require a contract. This local limiter's quota multiplies across processes and resets on restart.

**Spoken:** “I atomically refill and consume tokens under a lock using monotonic time. I also protect the less obvious invariant: cleanup cannot reset an active client's exhausted quota.”
