# System-design answers: understand the flow before memorizing components

**Preparing for your confirmed round-2 HLD?** Start with the [prioritized round-2 pack](rounds/round-2-system-design.md) for reading order, timed practice and follow-ups. This page remains the complete 13-topic reference.

This guide covers **13 design topics**: two complete HLD answers, nine search/distributed-systems topics, notification design and rate-limiter design. Every answer now includes a worked explanation and a detailed left-to-right rendered diagram. These are original practice designs, not Target's internal systems or a prediction of its interview questions.

Diagrams are embedded with each answer and mirrored in the [public diagram gallery](https://github.com/MG11/interview-diagrams/tree/main/target-search-design). Editable SVGs and text companions are included.

| Topic | Detailed answer | Start with this question |
|---|---|---|
| Product search | [Full 60-minute HLD](01-product-search.md#easy-to-understand-walkthrough) | How does a changed product become a correct, fast search result? |
| Ratings and reviews | [Full 60-minute HLD](02-ratings-reviews.md#easy-to-understand-walkthrough) | How do we publish approved reviews without double-counting ratings? |
| Search fundamentals | [T01](questions/T01-search-fundamentals.md#design-walkthrough) | How can we find matching products without scanning everything? |
| Hybrid retrieval | [T02](questions/T02-hybrid-search.md#design-walkthrough) | How do exact matching and meaning-based matching work together? |
| Kafka correctness | [T03](questions/T03-kafka-correctness.md#design-walkthrough) | What happens when a successful write is replayed after a crash? |
| Streams, joins and windows | [T04](questions/T04-kafka-streams.md#design-walkthrough) | How do we continuously compute results from changing events? |
| Consumer lag | [T05](questions/T05-consumer-lag.md#design-walkthrough) | Where is the bottleneck, and how much capacity clears the backlog? |
| Redis caching | [T06](questions/T06-redis.md#design-walkthrough) | How do we save work without leaking or indefinitely serving stale data? |
| Search migration | [T07](questions/T07-search-migration.md#design-walkthrough) | How do we change the read system without losing concurrent writes? |
| Tail latency | [T08](questions/T08-tail-latency.md#design-walkthrough) | Why do a few slow requests matter, and what can safely be skipped? |
| CAP and consistency | [T09](questions/T09-cap.md#design-walkthrough) | What can we still serve when regions cannot communicate? |
| Notifications | [L01: LLD plus production HLD](questions/L01-notifications.md#production-hld-walkthrough) | How do we durably accept an intent and handle uncertain provider outcomes? |
| Rate limiting | [M01: local code plus distributed HLD](questions/M01-rate-limiter.md#distributed-hld-walkthrough) | How do all API servers enforce the same quota? |

## How to read an HLD diagram

Read each lane **left to right**. A box is a responsibility, not automatically a separately deployed microservice. An arrow means the next step in that lane; parallel lanes are separate workflows, not a promise that every box executes sequentially in one request.

Blue lanes explain the main data/request flow. Green lanes explain serving or a second lifecycle. Amber lanes explain recovery, control or failure handling. Storage relationships and cross-lane reuse are explained beneath each diagram. Existing sequence diagrams show the critical transaction boundaries for the two full HLDs.

For each box ask: **What enters it? What leaves it? What state does it own? What happens if it fails?** A design is incomplete if it only answers the first two.

## Plain-language vocabulary

| Term | Simple meaning | Important boundary |
|---|---|---|
| Source of truth / authority | The official record that decides what is correct | A search index or cache is usually a copy, not this authority |
| Projection | A derived view optimized for a particular read | It can lag and must be rebuildable |
| Shard / partition | One slice of the data or work | More slices can add coordination and query fan-out |
| Replica | Another copy used for resilience or reads | Replicas can copy mistakes; they are not backups |
| Idempotency | Retrying the same operation does not repeat its effect | It does not automatically prevent a different older operation overwriting a newer one |
| Version guard | Accept a mutation only under the required version condition | The comparison and write must be one atomic operation |
| Tombstone | A retained marker saying an entity was deleted at a version | Without it, an old replay may recreate deleted data |
| Outbox | A message intent stored in the same transaction as the business change | Publishing still can repeat; consumers need replay safety |
| Eventual consistency | A derived view catches up after the authority changes | Define the allowed lag and exceptions for safety-critical data |
| p99 | The latency below which 99% of measured requests finish | It is not the average and does not describe the worst request |
| Backpressure | Limit incoming/concurrent work when a stage cannot keep up | Unlimited retries are the opposite |
| Fencing | Prevent a former owner from continuing protected writes | A lease expiring alone does not stop an old worker |

## A practical one-hour conversation

Spend about 10 minutes on scope and scale, 15 on data/API/architecture, 15 on one complete flow and correctness, 10 on bottlenecks/recovery, and 10 on trade-offs and follow-ups. The two HLDs retain their more specific 60-minute timing maps and all 15 sections.

For T01-T09, give the existing short concept answer first; use the new walkthrough when the interviewer asks for design depth. L01 and M01 keep their runnable interview contracts: the production HLDs are explicitly **not implemented by the local examples**.

All capacity figures are illustrative assumptions. Design checks are reasoning exercises, not claims of measured production latency, recovery or throughput.
