# J02. How do executors and CompletableFuture affect request latency?

**Role-based synthesis, S01.**

## 1. Definition

An executor runs tasks under a scheduling/resource policy. CompletableFuture composes asynchronous completion; it does not automatically make blocking calls nonblocking or propagate request context/deadlines.

## 2. How it works

Use bounded pools/queues and explicit rejection/backpressure for blocking dependencies. Separate unrelated providers so one slow service cannot exhaust all workers/connections. Give every external call a client-level timeout based on the remaining request deadline.

Non-async callbacks may run on the completing thread; async variants use an executor/default facility. Do not assume every continuation runs on a dedicated safe thread. Default common-pool use for blocking I/O can create contention; use deliberate execution policies.

`allOf` completes after all inputs finish; it is not a partial-result/deadline policy by itself. `join` can block and wrap failures. A future timeout/exception does not guarantee the underlying network call stopped. Cancellation behavior depends on the task/client.

Memory visibility, race freedom and atomicity are distinct. `volatile` helps visibility/order but `counter++` is still read-modify-write; atomics or locks protect that operation. Atomic references do not automatically make a whole multi-object invariant atomic.

## 3. Why it is needed

Search fan-out can consume thousands of pending tasks under load. Unlimited queues hide saturation until p99 and memory collapse.

## 4. Example

Call lexical and vector retrieval concurrently. Wait only until their allocated cutoffs, require lexical success, and optionally omit vector. Return actual mode; cancellation/late completion must not mutate an already returned response or populate a full-response cache incorrectly.

## 5. Trade-offs

Concurrency improves overlapping I/O but increases resource use and failure combinations. Bigger pools may overload downstream rather than improve throughput. Virtual threads are not a Java 17 feature and do not remove downstream quotas.

## 6. Alternatives

Use synchronous code at modest traffic when adequate, or a properly supported reactive/nonblocking stack. Kotlin coroutines offer structured suspension/cancellation; blocking I/O still needs appropriate dispatch/resources and cooperative cancellation.

## 7. Interview answer

“I use explicit bounded executors and client deadlines, isolate dependencies, and design partial-result behavior. CompletableFuture is a composition mechanism, not a guarantee of nonblocking I/O, request cancellation or unlimited throughput.”

**Follow-ups:** Thread dump shows waiting? Identify pool/lock/connection waits and correlate traces. Kotlin null safety? Nullable types express possible nulls; `!!` can still throw. Coroutine suspend? Suspension is not necessarily a dedicated thread or parallel execution.
