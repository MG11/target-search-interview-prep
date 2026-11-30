# J01. Explain Java collections, equals/hashCode and immutable keys

**Role-based synthesis, S01.** JVM concepts are intentionally discussed in JVM terms; runnable programming practice remains Python 3.

## 1. Definition

Collections represent lists, sets, maps and queues. `equals` defines logical equality; `hashCode` supports hash lookup and must agree with equality. Thread-safe containers do not make arbitrary workflows atomic.

## 2. How it works

ArrayList gives amortized constant append and constant indexed access, but middle insert/remove shifts elements. HashMap expected lookup is constant with sensible hashes; collisions and resizing affect actual cost. TreeMap gives ordered log-time operations. ArrayDeque fits queues/stacks without linked-node overhead.

Equal objects must have equal hashes; unequal objects may collide. Mutating fields used in a key's equality/hash after insertion can make the key unfindable. Prefer stable immutable keys. Strings are immutable; a final reference does not make its referenced object deeply immutable.

ConcurrentHashMap supports concurrent access and atomic per-key operations such as `putIfAbsent`, `compute` and `merge`. `containsKey` followed by `put` remains a race. A `compute` callback should stay short and must not contain slow network I/O.

## 3. Why it is needed

Correct container choice affects throughput, predictable behavior and concurrent correctness. Bad keys can corrupt logical lookup without any network issue.

## 4. Example

For per-product counters, use an appropriate atomic update rather than “get count, increment, put.” A compound invariant across multiple keys still needs a suitable lock/transaction, not merely ConcurrentHashMap.

## 5. Trade-offs

Immutable values reduce defensive/concurrency complexity but may allocate more. Concurrent collections cost coordination. ConcurrentHashMap does not allow null keys/values; do not transfer ordinary HashMap assumptions blindly.

## 6. Alternatives

Use confined ordinary collections for single-thread ownership; locks for multi-step invariants; durable database transactions for cross-process state. In Python, a lock-based simulation is not equivalent to JVM/distributed guarantees.

## 7. Interview answer

“I choose collections by access pattern, keep hash keys stable, and distinguish thread-safe methods from atomic business operations. Equality/hash consistency is essential, and I use a lock or transaction when an invariant spans more than one atomic map operation.”

**Follow-ups:** Why immutable DTOs? Stable state and easier reasoning. Read-only wrapper? It may still reflect mutations to the underlying collection; copy where needed. Generics? Compile-time type constraints; type erasure means not every runtime generic type check is possible.
