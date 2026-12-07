# R07. A Twitter-like posting and home-timeline service

> **PUBLIC CANDIDATE REPORT; Medium; UNKNOWN ROUND fallback.**
> [R2-K visible Glassdoor report](https://www.glassdoor.co.in/Interview/Target-Interview-E194-RVW102293867.htm):
> Lead Engineer, design prompt “Design how twitter works.” Report publication
> 16 January 2026; interview/date asked, design round number/team/location/
> duration unknown. Only visible report body read by coordinator 7 December
> 2026; other reports behind sign-in gate were not read. No evidence that this
> was Lead Search Round 2. Features, scale and architecture below are original
> chosen practice assumptions.

**60-minute route:** 0-5 scope; 5-12 capacity/model; 12-20 APIs/storage;
20-35 write/read; 35-48 celebrity/failure; 48-55 recovery/rollout; 55-60 follow-ups.

## 1. Clarifying questions

Post/follow/home feed or also search, media, messaging and recommendations?
Chronological or ranked feed? Public/private accounts, blocks, deletion and
moderation? Maximum fan-out and freshness? What privacy/correctness is stronger
than feed availability?

Assume short text posts, follow graph, reverse-chronological home timeline,
public/private accounts and blocks/deletes. Exclude media, ads and direct messages.
Search is a derived optional extension, not a replacement for feed construction.

## 2. Functional requirements

Create/delete posts, follow/unfollow with private-account approval where needed,
fetch home feed/profile posts by cursor and enforce current access. Support
retry-safe post creation and eventual feed propagation. Preserve accepted posts
durably even when feed fan-out is delayed. Explain home feed versus global text
search as different access patterns.

## 3. Nonfunctional requirements and SLOs

Assume post acceptance p99 <300 ms, feed p99 <200 ms, 99% ordinary posts reach
active followers within five seconds, 99.9% read availability. Feed may lag;
blocked/private/deleted content must not leak via stale cached pointers.
Define current policy enforcement on hydration for hard removals.

No global post order is required; deterministic timestamp/ID tie-breaker is for
display, not strict real-time causal consistency. Bound fan-out work and feed
candidate size under celebrity traffic.

## 4. Capacity estimates with explicit calculations

Assume 10M DAU x 2 posts/day = 20M/day => 231.5 average writes/s; 10x peak =
2,315/s. At 1 KB stored payload = 20 GB/day or 600 GB/30 days before indexes/
replication. Three copies = 1.8 TB.
10M users x 20 feed reads/day = 200M/day => 2,315 reads/s average and 23,150/s
at 10x peak. 10 KB response => 231.5 MB/s peak egress.

At average 200 eligible followers, naive fan-out is 4B feed pointers/day.
At 32 bytes logical pointer => 128 GB/day before index/replication overhead;
20M followers on one celebrity post creates 640 MB logical pointer writes
alone. Skew and write amplification justify hybrid fan-out, not raw post bytes.

## 5. Entities, invariants, state machines, and data model

`Post(id, author, version, body, state, created_at)`;
`Follow(follower, followed, state, graph_version)`;
`Block(actor, subject, policy_version)`;
`FeedEntry(user, post_id, author, sort_key, post_version)`;
`Cursor(snapshot_or_high_water, last_sort_key, scope_hash, expiry)`.

Post: `ACTIVE -> DELETED | MODERATED`; restored content needs explicit newer
authority state, not an old replay. Follow private accounts:
`REQUESTED -> APPROVED -> REMOVED`. Unique `(author, client_post_key)` prevents
duplicate logical posts. Feed entries are pointers, not independent publication
authority. Hydration rechecks current visibility and removes forbidden items.

**Worked example:** post p7 fans out, then author deletes v2. A delayed v1 worker
must not resurrect it. Feed still contains p7 pointer but hydration excludes
deleted authority/tombstone. Blocks similarly defeat old feed/cache entries.
An empty page after filtering may fetch more bounded candidates, not unbounded
scan or unauthorized fallback.

## 6. API design and contracts

`POST /v1/posts` with scoped Idempotency-Key and bounded text returns 201,
post ID/version and durable accepted state. Same key/different content 409.
`DELETE /posts/{id}` author-only conditional state change; repeated delete
idempotent. `PUT /following/{author}` establishes idempotent relationship intent,
subject to private approval.

`GET /home?cursor=...&limit=20` returns hydrated visible posts, next cursor and
freshness/mode if degraded. Cap limit and backfill scan. Cursor binds principal/
policy, generation/high-water and sort keys, expiry. Define snapshot versus
live-feed semantics; new posts appear on refresh, not silently reshuffle frozen
pagination. Unauthorized 403/404, expiry 410, quota 429, mandatory failure 503.

## 7. Database choices, schemas, constraints, and indexes

Transactional post authority by author/post ID with outbox and unique retry key;
indexed `(author, created_at DESC, post_id DESC)`. Graph store uses adjacency
indexes both follower->followed and followed->follower, with authoritative
approval/block state. A relational sharded implementation is adequate initially;
graph database is not required simply because relationships form a graph.

Feed store is a bounded sorted pointer list keyed by recipient, backed durably
or rebuildable from post/graph authority within tested limits. Redis can accelerate
recent feeds but not own posts. Search engine uses analyzed text/exact author/
policy fields and versioned deletes; it remains a separately permission-filtered
derived projection.

## 8. High-level architecture diagram

![Hybrid fan-out timeline architecture](../diagrams/twitter-architecture.svg)

Ordinary-author fan-out and celebrity read-merge are different branches. Current
post/policy hydration is mandatory after pointer selection.

## 9. Explanation of every component

Post API validates auth/idempotency; authority/outbox commits durable truth;
graph service owns follows/private approval/blocks; Kafka buffers fan-out;
fan-out workers write idempotent feed pointers; celebrity classifier selects
read-time merge based on measured follower/activity costs; feed API merges
bounded ordinary pointers and followed-celebrity author streams; hydration service
loads current posts/policy; cache reduces repeated safe reads; delete/repair
workers clean projections but do not replace immediate visibility guards.

JVM worker pools/batches are bounded, recipient fan-out is chunked/checkpointed,
and asynchronous callbacks cannot mutate a completed response.

## 10. Critical request sequence diagram

![Post, fan-out and policy-safe feed read](../diagrams/twitter-sequence.svg)

Post transaction writes content/idempotent response/outbox -> return accepted ->
relay to Kafka -> classify and fan out ordinary posts by recipient chunks with
unique `(recipient, post_id)`. Ack durable chunk progress; retries do not duplicate
logical pointers. Celebrity posts stay on author timeline for read merge.

Feed request authenticates -> load bounded home pointers and followed-celebrity
streams -> merge deterministic order -> hydrate latest post/version/policy ->
filter blocks/private/deleted -> return limited page/cursor.
Deletion commits authority/tombstone and emits cleanup; stale projection pointers
cannot bypass hydration. Feed freshness and post durability are distinct.

## 11. Scaling, partitioning, hot keys, and regional strategy

Post storage shards by author/post; feed by recipient; graph by endpoint with
indexed inverse adjacency. Hot author fan-out is broken into bounded checkpointed
chunks, but celebrity strategy avoids millions of immediate writes. Active-user
fan-out reduces wasted work; inactive feeds reconstruct from recent author streams.

Home region write owner per post/account; regional read projections under policy.
Block/delete/private ACL changes require authoritative visibility or suitably
current deny protocol. During partition, refuse content if required permission
cannot be established. Regional replication is not a license to serve stale
private state.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache pointer pages by user, cursor/high-water, graph/policy scope and feed
generation; cache post bodies by ID/version, then recheck current visibility.
Short fixed TTL and invalidation improve freshness but do not prove takedown.
Coalesce hot post hydration and cap miss concurrency during Redis failure.

Kafka fan-out/delete jobs use stable post/version/recipient-chunk identities.
Bound retries/jitter; prioritize takedowns over optional feed enrichment.
Quarantine malformed jobs with owner and redacted metadata; replay still checks
current post state. A backlog can increase feed lag without invalidating accepted
post durability. Admission/rate limits prevent spam and fan-out abuse.

## 13. Bottlenecks and failure scenarios

Celebrity post: switch hybrid path under explicit thresholds/canary. Duplicate
fan-out: unique pointer identity. Delete races replay: version/tombstone and
hydration. Cache outage: bounded origin load, no unauthorized fallback.
Graph service unavailable: fail closed for protected content, optional safe
public-only contract only if agreed. Hot recipient following many celebrities:
cap sources/candidates or precompute selected cohorts; do not claim infinite
merge fits 200 ms.

Metrics: accepted post p99, fan-out oldest age, timeline freshness, hydration/
policy latency, deleted-content violations, cache miss amplification, celebrity
merge cost and per-cohort success. Tests: retry/delete/block races, private follow
approval, cursor stability, fan-out chunk restart, skew/load/soak and regional
evacuation with synthetic accounts.

## 14. Replication, consistency, availability, and recovery

Authority post/follow/block transitions have strong conditional boundaries;
feed/search are eventual. Accepted-write RPO depends on replication at ack.
Assume derived feed RTO 2 hours only as a target; rebuilding from all history may
not meet it without bounded retention/snapshots and measured capacity.

Fence old region writers, restore post/graph/outbox and tombstones, rebuild recent
feed pointers with replay, verify policy/deletion invariants, warm gradually.
Replicas do not protect from bad deletion logic or corruption; independent
backups and repair scans are needed.

## 15. Trade-offs, alternatives, and future evolution

Fan-out on write optimizes reads but amplifies storage and celebrity work;
fan-out on read reduces writes but worsens read tail latency. Hybrid thresholds
depend on activity, skew and operational cost, not one universal follower count.
Chronological feed is explainable; ranking adds features, experiments and bias/
privacy considerations. Search is a different index and relevance contract.

Use schema-compatible events, shadow feed generation, stable canary cohorts and
rollback gates for visibility leaks/freshness/p99. Keep old generation updated
through rollback. Encrypt content, authorize every resource, rate-limit abuse,
minimize logs and define retention/purge. Costs are fan-out pointers, retention,
hydration and replication.

**Follow-ups:** Does a pointer prove visibility? No; current authority/policy wins.
Global order? Unnecessary for this scope; use deterministic display ties.
Why not Redis only? Durability/recovery and eviction semantics need authority.
Can deleting projection copies enforce immediate takedown? Not alone; lag and
failed cleanup require a current visibility boundary.

**Closing:** “I keep posts and access policy authoritative, with an outbox feeding
rebuildable timelines. Ordinary authors fan out on write; celebrities merge on
read under bounded work. Feed pointers are not publication permission: current
hydration enforces deletion, blocks and private access. I would measure freshness,
fan-out cost and read p99 independently and choose hybrid thresholds from actual
skew rather than assume one strategy serves every user.”
