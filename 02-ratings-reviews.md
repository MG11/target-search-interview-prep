# HLD 02: product ratings, reviews and owner feedback

**Evidence:** one anonymous Lead Engineer candidate with 8.5 years' experience reports a first-round HLD interview on 4 May 2026. The prompt involved reviews/ratings for purchased products, feedback to product owners and delivery/team estimates. The report does not identify the Search Team or location.

Everything below is an **original proposed answer**, not the candidate's solution or Target's internal architecture. Capacity, policy, SLO, recovery and delivery numbers are interview assumptions.

## Interview timing and opening

| Minutes | Conversation |
|---|---|
| 0-5 | Purchase eligibility, review policy, scope and requirements |
| 5-10 | Scale, entities, lifecycle and invariants |
| 10-17 | API contracts, relational authority and indexes |
| 17-25 | Architecture and component decisions |
| 25-38 | Submission/moderation flow and aggregate correctness |
| 38-48 | Read scale, queue/cache behavior, failures and security |
| 48-55 | Recovery, delivery/team estimate and trade-offs |
| 55-60 | Interviewer-selected follow-ups and two-minute closing |

Opening: “I will keep verified-purchase checks and review ownership correct, use moderation to control public visibility, and decouple owner analytics through durable events. I will separate accepting a review from publishing it, and finish with an assumption-based delivery plan.”

## 1. Clarifying questions

- Are reviews limited to verified purchasers? What is qualifying purchase: paid, fulfilled or delivered?
- One review per customer/product, per variant, or per order line? Can a customer edit/delete/re-submit?
- Are rating and text moderated together? Are new edits visible before moderation?
- Should rejected reviews retain an appeal/audit trail? How long?
- Does product-owner feedback mean summary dashboards, sentiment topics, alerts or compensation decisions?
- Do products and owners change? What historical ownership should analytics use?
- What languages, peak traffic, availability and publication freshness are required?
- Are reviews public? Who can see customer identity or unpublished content?

**Chosen scope:** one logical review per customer/product for a qualifying delivered purchase; customers can revise/delete. Text and rating remain unpublished until moderation. An edit hides the old version until the new one is approved: a conservative explicit policy, not the only valid policy.

Provide public listings, rating count/average/histogram and product-owner aggregate insights. Exclude automated financial incentives, appeals tooling and sophisticated ML moderation from MVP unless requested. Incentive decisions need separate governance and anti-gaming analysis.

Purchase eligibility comes from an authoritative orders/eligibility service. The policy for refunds/returns must be explicit: assume later ordinary returns do not automatically revoke an already valid review, while fraud/moderation can remove it. A different business rule changes processing.

**Checkpoint:** “Can I assume delivered purchases, one review per customer/product, and asynchronous moderation with edited reviews temporarily hidden?”

## 2. Functional requirements

1. Submit rating 1-5 and bounded text after verified eligibility.
2. Edit/delete only one's own review with concurrency control.
3. Moderate the exact submitted content revision; publish/reject it.
4. List only current published reviews using an opaque cursor.
5. Show public count, average and rating distribution.
6. Provide authorized product owners with aggregate trends and actionable feedback.
7. Track acceptance, moderation backlog, publication and rejected/deleted state.
8. Support retry-safe submissions and event processing.

Accepting a request means durably storing a pending review, **not** promising that it is already public or that an external moderation provider has completed work.

## 3. Non-functional requirements

Illustrative assumptions:

| Requirement | Target / contract |
|---|---|
| Public read latency | p99 below 200 ms under the agreed workload |
| Submission latency | p99 below 500 ms if eligibility source responds within its allocated deadline |
| Availability | 99.9% reads; writes fail explicitly when required eligibility/authority is unavailable |
| Publication freshness | 99% of ordinarily approvable submissions processed within five minutes |
| Summary freshness | 99% of publication changes reflected in aggregates within one minute |
| Correctness | Unique logical review, author-only updates, revision-safe moderation, no unpublished body disclosure |
| Privacy/abuse | Minimize PII, sanitize content, enforce authorization and rate limits |

Publication and summary lag are different metrics. When moderation is backlogged, return the true pending state; do not violate policy to keep an artificial success metric green.

Read pages and summary projections may temporarily disagree within the agreed freshness contract. If precise same-snapshot display is required, use a shared materialized view version or stronger read model at added complexity.

## 4. Capacity estimation

Use decimal units. Assume 10M submissions/edits/day, 2 KB average stored revision payload, 10x peak write factor, 10,000 peak public read requests/s, 20 reviews/page and 20 KB/page response.

| Calculation | Result | Implication |
|---|---|---|
| 10M / 86,400 | About 115.7 average mutations/s | A modest baseline, despite large annual storage |
| 115.7 × 10 | About 1,157 peak mutations/s | Benchmark DB, eligibility and moderation separately |
| 10M × 2 KB | 20 GB raw revision payload/day | Edits/retention policy affect history growth |
| 20 GB × 365 | 7.3 TB/year before indexes/replicas | Partition archival history and minimize retained PII |
| 7.3 TB × 3 copies | 21.9 TB raw replicated payload/year | Index/backups/overhead additional, not a full budget |
| 10,000 reads/s × 20 KB | 200 MB/s peak response payload | Cache/CDN and serialization matter |
| 115.7/s × assumed 0.5 s mean moderation task | About 58 tasks in progress at average load | Little's Law uses mean; backlog and quotas need headroom |
| 1,157/s × 0.5 s | About 579 concurrent task equivalents at peak | Async batching/provider quotas may be necessary |

The assumed high review volume is a stress-planning scenario, not Target data. Ask the interviewer whether to scale down; start with manageable relational shards/partitions rather than inventing a planet-scale service.

If one day's events are 1 KB each, 10M/day produces 10 GB/day raw event payload, plus moderation/publication state events. Provision retention from the actual number of transitions, not merely the submission count.

A hot product may dominate writes even when global QPS is manageable. Aggregate updates and public listing access need skewed load tests.

## 5. Entities and data model

| Entity | Fields and responsibilities |
|---|---|
| Review | review_id, customer_id, product_id, current_revision, state_version, status, purchase_ref, created/updated times |
| ReviewRevision | review_id, revision, rating, body, body_hash, language, created_at; immutable content |
| EligibilityEvidence | qualifying order reference, policy version, checked_at; no unnecessary order/customer PII |
| ModerationResult | review_id, content_revision, decision, policy/provider version, reason, request reference |
| ReviewStateEvent | event_id, review_id, product_id, state_version, public contribution and transition time |
| ContributionState | review_id, last_state_version, product_id, published_rating or null |
| ProductSummary | product_id, count, sum, histogram buckets, summary version/update time |
| OwnerInsight | product_id, owner mapping/version, time window, aggregate trends, provenance/quality |

Two versions serve different purposes:

- **Content revision** identifies the exact immutable body/rating being moderated.
- **State version** increments on edits, deletion, publication or rejection and orders emitted state changes.

Lifecycle:

`PENDING -> PUBLISHED | REJECTED`.

`PUBLISHED | REJECTED -> PENDING` on a new revision.

`PENDING | PUBLISHED | REJECTED -> DELETED`.

A re-submission under the one-logical-review policy reuses the retained identity and requires valid eligibility; old jobs cannot resurrect it because revision/state checks still apply.

**Invariants:**

- A customer/product has at most one logical review identity under this policy.
- Only the author updates/deletes it; ownership comes from authenticated identity.
- Public content is the current published revision only.
- Moderation can publish only the current pending content revision.
- Aggregates include each review's current published contribution once, despite duplicate/reordered events.
- Product-owner access uses authorized ownership, not a caller-supplied product ID alone.

## 6. API design and contracts

```http
POST /v1/products/p123/reviews
Authorization: ...
Idempotency-Key: stable-client-key
Content-Type: application/json
```

```json
{"rating": 4, "body": "Example review text", "purchase_ref": "order-line-reference"}
```

```json
{"review_id": "r123", "revision": 1, "state_version": 1, "status": "PENDING"}
```

Return 201 for a newly stored pending resource, with Location/ETag; idempotent retries return the recorded contract. Do not conflate PENDING with externally published.

| Endpoint | Contract |
|---|---|
| `PATCH /v1/reviews/{id}` | Author-only, `If-Match` state version; append revision, set pending |
| `DELETE /v1/reviews/{id}` | Author-only conditional logical delete; emit removal state |
| `GET /v1/reviews/{id}/status` | Owner can see pending/rejected; outsiders cannot |
| `GET /v1/products/{id}/reviews?cursor=...` | Current published content only, deterministic ordering |
| `GET /v1/products/{id}/rating-summary` | Count/sum-derived average/histogram, freshness metadata |
| `GET /v1/owner/products/{id}/insights?window=...` | Owner authorization, bounded windows, aggregate feedback |

400/422 for invalid rating/text/unsupported fields; 403 for unauthorized ownership or ineligible purchase; 409/412 for logical uniqueness/conditional-version conflict; 429 for quota; 503 for mandatory dependency failure. Define privacy-preserving 404 behavior where revealing existence would leak information.

Idempotency key scoped to authenticated customer and operation. Store request hash, resource/result and expiry under a uniqueness constraint. Same key/different payload is a conflict. Concurrent same-key requests must resolve atomically.

For already completed idempotent retries, retrieve the existing response before starting new eligibility work, after authenticating/scoping the caller. The key retention window must be documented; logical uniqueness remains protection after expiry.

## 7. Database selection, schema and indexes

Start with PostgreSQL or an equivalent transactional relational database. Review ownership, uniqueness, revision append, state changes, outbox and idempotency benefit from one transaction.

Illustrative schema:

```sql
CREATE TABLE reviews (
    review_id UUID PRIMARY KEY,
    customer_id TEXT NOT NULL,
    product_id TEXT NOT NULL,
    current_revision BIGINT NOT NULL,
    state_version BIGINT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('PENDING','PUBLISHED','REJECTED','DELETED')),
    purchase_ref TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL,
    UNIQUE (customer_id, product_id)
);
CREATE TABLE review_revisions (
    review_id UUID NOT NULL REFERENCES reviews(review_id),
    revision BIGINT NOT NULL,
    rating SMALLINT NOT NULL CHECK (rating BETWEEN 1 AND 5),
    body TEXT NOT NULL,
    body_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (review_id, revision)
);
CREATE INDEX published_reviews_idx
    ON reviews (product_id, created_at DESC, review_id DESC)
    WHERE status = 'PUBLISHED';
CREATE TABLE review_outbox (
    event_id UUID PRIMARY KEY,
    review_id UUID NOT NULL,
    state_version BIGINT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    UNIQUE (review_id, state_version)
);
CREATE TABLE review_contributions (
    review_id UUID PRIMARY KEY,
    product_id TEXT NOT NULL,
    last_state_version BIGINT NOT NULL,
    published_rating SMALLINT CHECK (published_rating BETWEEN 1 AND 5)
);
CREATE TABLE product_summaries (
    product_id TEXT PRIMARY KEY,
    rating_count BIGINT NOT NULL CHECK (rating_count >= 0),
    rating_sum BIGINT NOT NULL CHECK (rating_sum >= 0),
    star_1 BIGINT NOT NULL CHECK (star_1 >= 0),
    star_2 BIGINT NOT NULL CHECK (star_2 >= 0),
    star_3 BIGINT NOT NULL CHECK (star_3 >= 0),
    star_4 BIGINT NOT NULL CHECK (star_4 >= 0),
    star_5 BIGINT NOT NULL CHECK (star_5 >= 0),
    summary_version BIGINT NOT NULL DEFAULT 0 CHECK (summary_version >= 0),
    updated_at TIMESTAMPTZ NOT NULL
);
```

The idempotency table additionally has unique `(customer_id, operation, key)`, request hash and recorded response. Moderation results use unique provider-result identity plus review/revision; duplicate callbacks do not create repeated transitions.

Do not partition the authoritative reviews by time in a way that breaks global customer/product uniqueness. At large scale, shard the authority by a key permitting the policy constraint, then build a product-oriented listing projection. Append-only revision history can be archived/partitioned separately.

Long text/media can move to object storage later; no media upload is in MVP. This adds object lifecycle and publication ordering concerns. A document store is possible, but must implement equivalent conditional edits and uniqueness, not hand-wave away them.

The OLTP DB is not the analytics warehouse. Owner trends use a derived analytical store/projection and authorized read service.

## 8. High-level architecture diagram

### Easy-to-understand walkthrough

**Think of this system as a reception desk, an editor and a scoreboard.** The desk durably accepts a verified customer's review. The editor approves the exact text/rating revision. The scoreboard summarizes only the current published contributions. Those three jobs have different correctness and latency requirements, so they should not be one long synchronous request.

![Detailed review submission, publication, reads and repair](diagrams/ratings-reviews-detailed.png)

[Editable detailed diagram](diagrams/ratings-reviews-detailed.svg).

**First lane: acceptance.** The API authenticates the author, checks an already completed idempotent request, validates content and obtains authoritative purchase eligibility. In one local database transaction it stores the review identity, immutable revision, pending state, response record and outbox intent. Only then does it return the pending resource. A durable `PENDING` result is success at acceptance, not evidence of publication.

The purchase service is outside that database transaction. Store the agreed eligibility evidence/policy; do not draw a fictitious atomic transaction across orders and reviews. If the product requires eligibility to remain valid at the exact commit instant, use an authority-issued entitlement protocol instead of assuming a remote check provides that guarantee.

**Second lane: publication and public reads.** The outbox relay emits work through Kafka. Moderation examines an immutable revision and conditionally publishes only when that revision is still current and pending. The state transition and its outbox event share a database transaction. Public lists read the current published revision from authority or an allowed read projection. The contribution aggregator separately builds rating summaries; it does not supply review bodies.

Public reads in this lane summarize the resulting state; they are not synchronous calls made by a moderation worker to every customer. An owner dashboard is another authorized derived view, with its own freshness and sample-size information.

**Third lane: edits, deletion and repair.** An edit creates a new content revision and, under this answer's conservative policy, hides the previous public one while moderation runs. A delete makes the public contribution null. Consumers replace the last applied contribution using state versions. Reconciliation compares summaries with the current published authority and repairs verified drift. Cache invalidation helps, but immediate takedown requires the stronger visibility boundary described in section 12.

### Follow a review through edits and retries

Alice submits four stars for `p123`. Her eligibility is valid; the API stores revision 1 at state version 1, pending. Suppose the response is lost. Retrying the same authenticated idempotency key returns the stored result rather than creating another review.

Moderation approves revision 1 and moves state to version 2, published. The aggregate contribution changes from null to 4: count increases by one, sum by four, and the four-star bucket by one. A duplicate version-2 event changes nothing.

Alice edits to two stars. Revision becomes 2 and state becomes version 3, pending. The full new public contribution is null, so the aggregator removes the old four-star contribution. Approval then emits state version 4 with contribution 2.

Suppose the aggregator receives version 4 before version 3. It replaces its stored four-star contribution directly with two stars: subtract 4, add 2, retain one review. Later version 3 is stale and ignored. This works because each event contains the full new contribution, not merely an instruction such as "increment count".

If an old moderation job for revision 1 finishes after the edit or delete, its conditional database update fails. It cannot approve revision 2 or resurrect a deleted review. Content revision answers **which text was reviewed**; state version answers **which public state is newer**.

### Understand the scoreboard arithmetic

For three published ratings `5, 4, 3`, count is 3 and sum is 12, so average is 4. Replacing the 4 with 2 gives sum `12 - 4 + 2 = 10` while count remains 3: average is approximately 3.33. Deleting the 5 gives count 2 and sum 5: average is 2.5.

The old contribution row and summary delta must commit together. If they are separate writes, a crash can record one but not the other, and a retry may double-count. Lock/version-check the contribution and atomically update the product summary. A hot product can contend on that summary row; bucketed or stream-based aggregates are an evolution, not something the MVP needs unconditionally.

**Design checks to explain aloud:** duplicate submission does not duplicate the review; late moderation cannot publish stale content; duplicate/reordered state events do not change the correct final summary; pending/rejected text is never public; average is absent when there are no ratings, not zero stars.

![Ratings/reviews architecture, left to right](diagrams/reviews-architecture.png)

[Editable SVG](diagrams/reviews-architecture.svg).

Submission durability is independent of asynchronous moderation completion. Only published state feeds public views; owner insights have a separate authorization boundary.

## 9. Explain every component and why it is needed

| Component | Responsibility |
|---|---|
| API/auth/rate limiter | Authenticated ownership, validation, abuse control, idempotency and deadlines |
| Purchase-eligibility adapter | Authoritative qualifying-purchase policy and bounded dependency calls |
| Review service + relational DB | Review identity/revisions/state, conditional transitions and durable acceptance |
| Transactional outbox relay | Publish committed state despite failures between DB and messaging |
| Kafka | Decouple workflows, buffer spikes, retain replayable versioned changes |
| Moderation workers/adapter | Process exact revision, persist decisions, isolate provider failures |
| Contribution aggregator | Update count/sum/histogram from latest published state without duplicate counting |
| Public read service/cache | Published-only listings/summaries with bounded, explicit staleness |
| Owner analytics pipeline/store | Windowed aggregate trends, provenance and product-owner feedback |
| Owner insights API | Verify current/historical owner access according to policy |
| Ops/reconciliation | Detect backlog, stuck revisions, aggregate drift and privacy/security failures |

Logical components need not all be separate services at launch. Separate moderation/provider work and analytics to isolate unpredictable latency/quotas from public reads.

## 10. Critical request flows

![Submission, moderation and aggregate sequences, left to right](diagrams/reviews-sequence.png)

[Editable SVG](diagrams/reviews-sequence.svg).

### A. Submission and retry

1. Authenticate, rate-limit and validate bounded content.
2. Look up a completed same-key response under the caller's scope.
3. Verify qualifying purchase/ownership via authoritative eligibility with a deadline.
4. In one DB transaction, create/update the logical review, append immutable revision, store idempotent response and emit pending state through the outbox.
5. Return the recorded pending resource.

If DB commit succeeds but client times out, retry with the same key returns the stored result. DB uniqueness and atomic idempotency reservation prevent two concurrent requests from duplicating the review.

A source service such as orders does not participate in the local DB transaction. Eligibility evidence has a documented policy/freshness contract; if strict simultaneous validation is required, an authority-issued entitlement/reservation protocol is needed.

### B. Moderation and edit/delete races

1. Worker receives revision and fetches immutable content/provenance.
2. Provider/rule engine returns a decision for that revision.
3. DB conditionally transitions **only if current revision matches and status is still pending**.
4. Increment state version and write publication/rejection outbox event in the same transaction.
5. A late result for an old revision is stored for audit but cannot publish current content.

An edit appends a new revision, changes status to pending and emits a new null public contribution. Deletion increments state version and emits null contribution. Neither can be undone by an old moderation job.

Pending is an externally visible state. Provider timeout is retryable/unknown according to provider contract, not automatic approval.

### C. Correct rating aggregation

Each event carries the **full new public contribution** (rating or null), review identity, immutable product identity and state version, not merely “add one rating.”

In a transaction:

- Ensure/lock the review contribution row and compare state version.
- If the event is stale or repeated, acknowledge an observed no-op.
- Subtract the row's prior published contribution, if any.
- Add the new contribution, if any, updating product count/sum/histogram and incrementing summary version atomically.
- Persist the new contribution/version in the same transaction.

Consistent lock ordering and atomic row creation avoid duplicate initial contributions and deadlocks. A crash after commit but before consuming-offset commit replays; the version guard prevents repeating the delta.

Out-of-order state versions are safe because a full latest state replaces the contribution. If a newer published version arrives before an intermediate removal event, the consumer transitions directly from the last applied contribution to the new one; it need not replay every obsolete state.

A sample invariant: histogram buckets sum to rating_count; rating_sum equals the weighted histogram. Average is null/unavailable when count is zero, not a misleading zero-star rating.

### D. Owner insights

Consume published state/versioned changes into a warehouse/materialized view. Aggregate by product, time window and permitted ownership mapping; remove/correct prior contributions on edits/deletes. Report sample size, freshness and uncertainty for sentiment/theme signals.

Owner analytics may lag. It must not expose rejected/pending text or customer PII without an explicit lawful/authorized need. Sensitive review content is data, not instructions to an AI analytics agent.

**Checkpoint:** “Should I go deeper on the moderation race, aggregate idempotency, or owner feedback?”

## 11. Scaling and partitioning

Public review traffic is read-heavy; cache summaries and popular first pages, use read replicas where consistency permits and paginate with deterministic `(created_at, review_id)` ordering.

Authority initially uses relational indexes and appropriate partitions for history. When sharding becomes necessary, select a key that preserves review uniqueness (customer or stable customer/product hash) and build product-oriented serving projections. Explain cross-shard product listing and owner analytics rather than pretending one key optimizes every query.

Kafka can key by review ID for revision processing. Product aggregation requires a product-keyed stage or equivalent database serialization. The current transaction-based summary design handles moderate load; a highly popular product creates a summary-row hotspot.

Hotspot evolution: partition contributions into fixed product/hash buckets and combine count/sum/histograms, or use product-keyed stream state with durable changelogs and periodic absolute snapshots. A projection writer must apply monotonic projection versions; otherwise stream retry can duplicate external increments.

Regional strategy: write-owning region for a logical review; regional public read replicas/projections with explicit freshness. Avoid active-active edits without conflict policy. Owner/eligibility data access may have regional restrictions that must be clarified rather than presumed.

## 12. Caching and message queues

Public cache key includes product, locale, filter/sort, cursor/snapshot and visibility generation/policy. Owner/private views use separate scopes; never reuse public/private cache keys incompletely.

Use short fixed TTL plus publication/deletion invalidation and coalescing. TTL does not guarantee removal when invalidation fails. If immediate deletion/moderation takedown is required, authoritative visibility validation or a current deny set is mandatory before returning cached text.

MVP listing cursor is keyset-based but not a frozen full snapshot: new publications/deletions can change results between pages. Declare that contract. If immutable pagination is required, use a versioned serving snapshot with expiry; do not claim a simple cursor alone provides it.

Kafka buffers state transitions and moderation requests. Retry known transient failures with bounded backoff/jitter and per-provider quotas. Do not consume external provider capacity indefinitely for poison data.

Quarantine includes source/revision, error class, policy version and remediation owner, with redacted samples. Replay after repair must still respect current revision/version. Provider bulkheads prevent moderation outages from exhausting public API workers.

Cache failure invokes bounded fallback, not unbounded database flood. Negative/pending results should not be cached as published public results. Product-owner analytics cache keys include owner scope and data-window/version.

## 13. Bottlenecks and failure scenarios

| Failure | Exact risk | Handling |
|---|---|---|
| Eligibility timeout | Unknown verified-purchase status | Explicit unavailable; do not publish by default |
| Submission retry | Lost response after DB commit | Stable idempotency key and recorded result |
| DB/Kafka split | DB committed, immediate publish failed | Transactional outbox relay retries |
| Duplicate state event | Summary count/sum grows twice | Atomic latest contribution/version transaction |
| Out-of-order event | Old edit/delete restores wrong state | Full replacement contribution with monotonic version |
| Late moderation | Old body approved after edit/delete | Conditional current revision and pending-state check |
| Moderation outage | Pending backlog, blocked publication | Isolated workers, visible pending age, retry/alerts |
| Hot product | Summary-row contention and cache stampede | Coalescing, bucketed/stream aggregate evolution |
| Insight misuse | Biased/low-sample feedback drives incentives | Sample/quality controls and human governance |
| Deletion/privacy request | Old cache/history exposes removed text | Explicit retention/redaction policy, visibility guards, purge workflow |

Observability: submission p99/errors, eligibility latency, idempotency conflicts, outbox oldest age, moderation pending age, stale-result rejects, event lag, aggregate drift, public cache misses/p99, takedown violations and owner-insight freshness.

Security: author/owner authorization, purchase-reference tamper checks, request/content limits, output sanitization, abuse/rate controls, bot/spam detection and least-privilege workers. Do not log full review text/order references casually.

Tests: rating/content validation and state transition units; property tests for histogram/count/sum invariants; eligibility/provider contracts; concurrent same-key/author edit integration; delete-versus-moderation races; duplicate/reordered events; popular-product load; provider outage injection; cache-loss soak; backup restore/reconciliation and failover.

Use synthetic reviews, sandbox provider calls and internal pilot products; never load-test by sending real customer notifications or reviews.

## 14. Replication, consistency and availability

Strong relational constraints and conditional updates protect ownership, uniqueness and review state. Public summaries/insights are eventual under declared freshness. Eligibility is authoritative for acceptance under the chosen policy.

Multi-AZ database replication improves resilience; asynchronous cross-region replicas can lag. Specify RPO/RTO honestly. Illustrative targets: authoritative-review RPO under five minutes and RTO under 30 minutes, **pending business approval and restore tests**; stricter accepted-write guarantees require suitable replication/durability at acknowledgment.

During failover, fence the old writer and restore the correct review/revision/outbox state. Replay events and rebuild contribution/summary tables from current published authority; verify counts/weighted histograms, pending jobs and deleted visibility before enabling normal traffic.

Retain state versions for deleted logical reviews so old events cannot resurrect contributions. Retention/redaction policy must balance replay safety with privacy obligations; retain minimal noncontent identity/version markers only where policy permits.

Analytics rebuild may take longer than core review recovery. Define its own freshness/RTO rather than blocking all public operations for an owner dashboard.

CAP answer: during a partition, refuse conflicting authoritative writes if needed; safe public stale projections may still be served under a clear policy. That does not mean the entire application simply “chooses AP.”

## 15. Trade-offs and possible improvements

| Decision | Why | Trade-off |
|---|---|---|
| Relational authority | Uniqueness, conditional state and outbox transactions | Eventual sharding/read-projection work at scale |
| Async moderation | Protect submission latency from provider slowness | Real pending state and publication backlog |
| Hide review on edit | Simple conservative publication safety | Temporary loss of prior public content; retaining old version is an alternative policy |
| Count/sum/histogram | Incremental and auditable average | Must handle replacements/removals correctly |
| Eventual owner analytics | Isolation and scalable windows | Freshness lag and reconciliation |
| No automated incentives in MVP | Avoids turning noisy feedback into compensation | Requires human/business workflow |

Alternative: keep the prior approved revision visible while a new edit is pending. Then separate `current_revision` from `published_revision` and emit public contributions only when that pointer changes; the schema and sequence must change together.

Production improvements: helpful-vote ranking with anti-abuse, review media, appeals, multilingual moderation, richer owner themes and anomaly detection. Add them after correctness and product need are demonstrated.

Deployment: versioned event contracts, shadow aggregates, internal pilot, canary product cohorts, publication feature flag and rollback gates for data leakage, moderation lag, aggregate drift and public latency. Rollback must retain compatible schema/state; an older service must not reinterpret new statuses.

Cost drivers: retained revision history, moderation calls, public read traffic, replication and analytics compute. Content deduplication/batching may help but cannot erase independent review/eligibility provenance.

### Delivery scope, team size and estimate

The reported Lead interview explicitly included this follow-up. Answer with assumptions and dependency risks, not an unconditional “two weeks.”

**Illustrative MVP:** submission/edit/delete, delivered-purchase eligibility, existing moderation integration, published listing/summary and basic authorized owner dashboard. Assume existing identity/orders, Kafka/DB platform, design system and moderation vendor/rules.

**Illustrative team:** three backend engineers, shared frontend support, shared QA/SRE, product owner and part-time security/moderation/data partners. Identify named dependency owners; shared people are not guaranteed full-time capacity.

**Planning range:** six to eight weeks only under those assumptions.

| Phase | Work / evidence of completion |
|---|---|
| Week 1 | Policy, contracts, schema/state review, moderation spike, risk/estimate validation |
| Weeks 2-3 | APIs, ownership/eligibility, idempotency, revisions/outbox and core tests |
| Weeks 3-5 | Moderation, published views, aggregates and basic owner integration |
| Weeks 5-6 | Integration/failure/load/privacy tests, dashboards/runbooks and internal pilot |
| Weeks 7-8 | Dependency contingency and progressive launch |

Work overlaps only where contracts are stable. New moderation infrastructure, cross-region writes or automated incentives materially expand scope. Start by validating unknowns, then refine estimates using team throughput and partner commitments.

### Interviewer follow-ups and strong answers

**Why outbox instead of DB-write then Kafka-send?** A crash between independent operations loses an event; the outbox makes intent durable with the mutation, while relay/consumer handling tolerates duplicates.

**Can one review count twice?** Not if contribution state and aggregate delta commit atomically with a monotonic state-version guard. Offset acknowledgment alone is insufficient.

**What if the user edits while moderation runs?** The result must match the current pending content revision. Old decisions cannot publish new content.

**What if a product changes owners?** Apply an explicit current/historical access policy and retain ownership provenance for analytics; do not share customer details by default.

**How would ratings influence incentives?** Treat them as qualified, auditable signals with sample size, anti-gaming and human governance, not automatic compensation based on raw average.

**How do you reconcile drift?** Rebuild expected contributions from current published authoritative state, compare counts/sum/histogram and publish a verified corrected projection.

### Two-minute spoken closing

“I would make review acceptance durable and correct in a relational source of truth, with verified purchase and author ownership checks. Moderation operates on immutable revisions and conditionally publishes only the current pending one. Outbox events decouple workflows without pretending Kafka shares the database transaction. Public aggregates use latest-state contribution replacement, so retries, edits and deletes do not double count. Public reads and owner insights can be eventually consistent within explicit freshness and privacy boundaries. I would launch a narrow MVP through an internal pilot and canaries, measure backlog and aggregate drift, and estimate delivery only after validating platform and partner dependencies.”
