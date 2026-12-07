# Answered technical follow-ups

Source basis: [R2-A/F/C/M3](sources.md) reported Senior themes; R2-N lower-level
AI/R3 debugging context and S01 role requirements. The mechanisms, examples and
recommended choices below are **original engineering answers**, not source
solutions or Target implementation facts. Interview dates remain those in the
ledger; this is a thematic follow-up guide, not a chronological question index.

## Database isolation and choice

**What isolation protects a business invariant?** State the invariant and actual
anomaly first. A read-modify-write counter can lose updates; use an atomic SQL
update/row CAS. Two transactions can each observe another doctor on call and
both go off call under snapshot isolation: write skew spans rows. A suitable
lock protocol or serializable transaction with retry protects that invariant.
Do not treat “repeatable read” as identical on all engines or universally
serializable. Use representative concurrent integration tests on the chosen DB.

**Where is the transaction boundary?** In one DB, commit entity state, scoped
idempotency response and outbox together. Do not hold locks while calling a
payment/tool provider. If its call times out after possible dispatch, preserve
UNKNOWN and reconcile. Retrying a serialization failure must not repeat an
already committed external effect.

**SQL or NoSQL?** SQL fits uniqueness, joins, conditional state and transactions.
Wide-column/document/KV choices fit measured key access, throughput, flexible
documents or operational constraints. They do not eliminate schema, consistency
or uniqueness requirements. Search engine fits token retrieval/ranking/facets;
it remains a derived projection, not stock/payment/permission authority.

**What does a DB index actually do?** B+tree ordered keys support equality,
range scans and compatible ordering, with logarithmic lookup plus result traversal.
Composite `(tenant, status, created_at)` benefits matching leading equality
prefixes and bounded ordered ranges; column order follows queries/selectivity.
A hash index suits exact equality but not ordered ranges. Search inverted indexes
map terms to postings, not a universal substitute for relational indexes.
Covering/index-only reads can reduce fetches under engine-specific visibility
rules. Every index adds write/storage/maintenance cost; inspect execution plans,
actual cardinality, buffer misses and lock waits before adding one.

**CAP and quorum?** During a partition, require one consistent authoritative
history or allow divergence under explicit semantics. Safe stale public search
can stay available; current permission/stock CAS may reject. Quorum overlap
alone is insufficient: read/write protocol, epochs, fencing and concurrent
operations determine linearizability. A replica is not a backup.

## Kafka and external DB consistency

**Topics, partitions, groups?** A partition is an ordered log; a group assigns
each partition to at most one active consumer in that group, subject to ownership
transitions/in-flight work. Separate groups independently consume the same data.
Adding consumers beyond partitions/tasks gives no parallelism. Kafka Streams
stateful operators may repartition and restore changelogged state; not every
operator is an independent freely scalable worker.

**Consumer crashes after DB write?** For a full-state projection, atomically
accept only newer authority versions and acknowledge progress after durable
outcome. For a noncommutative delta, use a unique event/inbox identity and apply
business effect plus inbox marker in one DB transaction. A repeated event then
cannot add twice. Source order/sequence still matters when different events are
noncommutative. An event-ID set does not automatically order them.

**Consistency across consumer nodes?** Per-partition ownership helps ordering,
but rebalances leave old in-flight calls. Use source-version/CAS invariants or
fenced ownership at the effect boundary as appropriate. Never read a version in
one call then blind-write in another. Shard-local unique constraints do not
become global simply because all services use Kafka.

**Can offsets commit out of order?** A higher finished offset cannot authorize
skipping lower delivered unfinished records. Track the delivered sequence and
completed prefix, including actual Kafka offset gaps caused by control/aborted/
filtered records under the client contract. Commit the next safe position.
On reassignment, stale epoch completions cannot advance the new owner. The
[Python progress model](../practice/partition_progress.py) demonstrates this
local rule; it is not a Kafka client or durable ownership implementation.

**Kafka Streams exactly once?** Supported Kafka/state transactions coordinate
Kafka outputs/offsets and state under configured version/guarantee. Arbitrary
Elasticsearch/REST/SQL side effects are outside that transaction. KStream is an
event stream; KTable is keyed changelog state. Stream-table join enriches arriving
stream records with applicable table state, not automatic retroactive rejoin
of all prior events. Event-time windows/grace/retention and late corrections
must match the deployed operator/version.

**Topic disk is full?** Locate broker/partition/retention and producer/consumer
impact, protect acknowledged data, throttle optional/producer work, expand or
recover capacity and alert owners. Do not casually reduce retention below replay
or tombstone obligations. Compaction retains latest keyed state under its rules;
it is neither immediate deletion nor infinite history. Report freshness impact.

**How diagnose a stale product?** Trace source commit/version -> CDC/outbox ->
partition/offset -> validation/quarantine -> sink per-item result -> refresh/
visibility -> cache/policy/generation. Zero consumer lag cannot prove a product
is searchable, correct, or not incorrectly quarantined.

## HTTP errors and cache contracts

**REST/HTTP design?** Resources have stable identities and explicit method/status
semantics. GET is safe; PUT/DELETE have idempotent semantics when designed
accordingly; POST can be made retry-safe with scoped keys/request hashes.
Use 201/Location for new durable resources, 202 for genuinely pending work,
409/412 for key/version conflict, 422 invalid contract, 429 quota and 503 required
dependency failure. Do not treat 200 plus an empty array as an outage strategy.
ETag/If-Match protects lost updates only if applied atomically.

**Exception handling?** Distinguish invalid input, authorization, conflict,
transient unavailable, permanent rejection and ambiguous external outcome.
Map typed errors at the API boundary, preserve cancellation/cleanup, emit
correlated redacted diagnostics and do not broad-catch into success-shaped defaults.
If a Java future fails, inspect the cause rather than masking every exception.

**Cache aside and staleness?** Read cache; on miss compute under bounded admission;
populate only valid contract-compatible output. Keys bind query/filter/page,
market/locale, generation/model/experiment and identity/policy where relevant.
Fixed TTL controls intended age; sliding TTL can perpetuate stale hot content.
Invalidation can fail; hard revocation requires a current safety boundary.

**Redis or memcached?** Both can accelerate disposable data. Choose features,
memory/cost/operability, not authority semantics by branding. Redis structures/
atomic operations do not make a local expiring lease a fenced distributed
business transaction. Cache loss must invoke coalescing/admission, not an
unlimited backend flood. Keep degraded/full mode separate.

## Distributed transactions and CQRS

**Saga versus 2PC?** A saga coordinates local commits and explicit compensations,
which can fail and may be semantically imperfect. A refund is not erasing a
captured payment. 2PC coordinates participants that actually implement the
protocol, increasing blocking/availability/operational cost; arbitrary external
suppliers do not join our DB transaction. Use it only with justified compatible
boundaries, not as a universal distributed-system answer.

**CQRS and outbox?** CQRS separates command authority from read projection.
It can simplify search/analytics scaling but adds lag/rebuild/version/observability
work. Outbox records committed publication intent with state; relay and consumer
still handle duplicates. This is not a magic global transaction.

**Aggregator and API gateway?** Gateway handles cross-cutting identity, routing,
quotas and request limits. Domain aggregator performs typed bounded multi-source
composition with explicit required/optional behavior. Avoid placing all business
logic in a global gateway or making it an unbounded shared failure domain.
[P03](individual-solutions/P03-serving-aggregation.md) gives complete budgets/
schemas/failure behavior.

**Thousands of requests per second?** Ask payload, CPU/service time, fan-out and
skew. 5k requests/s x 80 ms mean = 400 mean in-flight, not a thread prescription.
Measure pool queueing/DB limits; batch, cache safely and scale the actual bottleneck.
More pods with a fixed saturated DB can worsen p99.

## Delivery and observability

**Docker/Kubernetes?** Container image packages versioned application/runtime;
Kubernetes schedules/restarts/routes it but does not guarantee application
correctness or exactly-once work. Readiness means safe to receive this traffic,
liveness must not cause cascading restart under dependency overload. Set
requests/limits from measurements, watch OOM/native memory/GC, drain gracefully,
respect shutdown deadlines and handle Kafka reassignment.

**CI/CD?** Build immutable artifacts, run unit/contract/integration checks, use
expand-contract schemas, shadow or sandbox where safe, canary stable cohorts
and compare correctness/latency/freshness/cost. Rollback includes config/runtime/
schema compatibility and a **current** old projection. Do not co-deploy an
irreversible schema change and call rollback trivial.

**Prometheus/Grafana?** Metrics collection/query/alerting and dashboards,
respectively, not proofs of correctness. Track request rate/errors/duration,
saturation, per-stage queue wait, source-to-visible age, oldest poison item,
rejections and invariant violations. Avoid unbounded user/product labels.
Traces identify branch/deadline/queue delays; structured redacted logs correlate
specific failures. Alert on user impact/SLO burn and correctness, not every blip.

**Resilience4j/Hystrix?** Circuit breakers, bulkheads, rate limits and bounded
retries are patterns; validate maintained/version-compatible libraries for the
actual JVM stack. Hystrix appears in an older report, not a recommendation to
adopt a legacy dependency. Breakers are not timeouts; future cancellation may
not stop client I/O. Kotlin coroutines still need scoped identity, cooperative
cancellation and bounded downstream concurrency.

## Vector retrieval and model trade-offs

**Inverted index vs vector ANN?** Inverted postings/BM25 suit exact terms,
identifiers and lexical relevance. Vectors capture some semantic similarity;
ANN uses structures such as graph/partition/quantization indexes to trade recall,
latency and memory. HNSW commonly stores graph neighborhoods; query explores
candidate nodes rather than exhaustively comparing every vector. Index build/
update cost, filters, dimensions and memory must be measured, not inferred from
vector payload alone.

**Choose index/model?** Establish exact-neighbor recall baseline on samples,
labeled domain query cohorts, NDCG/recall, filter selectivity, update/freshness
and p99/cost. Apply mandatory eligibility within retrieval as supported and
recheck; post-filtering a tiny ANN set can leave no eligible results. Fuse ranks
or calibrated signals, not raw BM25 plus cosine.

**Embeddings/transformers?** Embeddings encode inputs as vectors; model/version/
preprocessing determines meaning and compatibility. Transformers use attention
to contextualize representations; an embedding model is not necessarily a
generative chat model. Generation cost includes input/output tokens, context
size, repeated calls, latency and cache policy, not only parameter count.
Do not promise a smaller model preserves quality without evaluation.

**Rollout/latency?** Tag vectors with source/model version; reject slow stale
enrichment. Different dimensions/model => compatible new generation/backfill/
catch-up/evaluate/canary, current rollback target. Use bounded candidate retrieval
and rerank; optional semantic failure may degrade lexically under contract.
Private retrieval/cache keys bind tenant/ACL and retention; never share sensitive
context merely because two queries are textually identical.

## Production lag drill

R2-N is a **different-role R3** report: DB-read/write Kafka processing works at
100k events/s but lags at 500k. Those are reported scenario rates, not verified
Target Search traffic or a benchmark of these examples.

**First response:** identify freshness/user impact, correctness and recent
changes; appoint incident commander and update cadence. Inspect arrival and
service rate by partition, oldest age, sink/DB p99, query plans, lock/connection
waits, CPU/GC, retries/rebalances, broker storage and cache misses. Mitigate safely
before a speculative rewrite: pause optional backfill/enrichment, roll back bad
query/config, bound concurrency/retries, preserve replayable work.

**Worked math:** if input 500k/s and processing 300k/s for 60 s, backlog grows
12M. To drain in 120 s while input stays 500k/s needs 600k/s sustained processing.
Adding consumers only helps if partitions/tasks and DB/sink capacity support it.
At 500k/s and 4 KB read+write payload, application payload alone is 2 GB/s;
network/index/replication overhead is extra. This sanity check challenges a
casual “one more index fixes it” claim.

**Choose correction from evidence:** fix inefficient query/index first if plans/
I/O show it; batch writes and eliminate redundant reads only if version/invariant
contracts remain correct; use conditional full-state upserts where appropriate;
cache read-mostly safe reference data with complete keys; isolate hot keys;
shard only when authority/uniqueness/transaction boundaries are designed. Never
cache a stale version then blind-write.

**Verify restoration:** source-to-visible age decreases at predicted drain rate,
sink per-item outcomes are healthy, source/index samples and deletes reconcile,
and p99/quality/cache behavior remain safe. Follow with deterministic replay/
load regression, canary guardrails, runbook, repair owner and a blameless review.
Do not confuse a green offset chart with complete data correctness.
