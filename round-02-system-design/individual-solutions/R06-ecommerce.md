# R06. E-commerce checkout with duplicate-safe orders and payments

> **PUBLIC CANDIDATE REPORT; Medium; UNKNOWN ROUND fallback.**
> [R2-J direct LinkedIn post](https://www.linkedin.com/posts/devopssauravj_systemdesign-activity-7402615189147422721-Uome):
> first-person Senior Lead Engineer Target design report, e-commerce prompt.
> Round number/team/location/interview/date asked unknown. Visible publication
> “1yr • Edited” on 7 December 2026; search snippet says 4 December 2025, an
> **unverified secondary publication claim**, not interview date. Full rendered
> post read by coordinating researcher 7 December 2026. Registered users,
> profiles/catalog addition, checkout/payment/notification, no guests/order
> history, 100k orders/day and avoiding duplicate orders/payments are visible
> constraints. Solution is original; contradictory source arithmetic is not reused.

**60-minute practice route:** 0-5 scope; 5-12 capacity; 12-20 contracts/state;
20-35 checkout; 35-48 uncertainty/failures; 48-55 recovery/rollout; 55-60 follow-ups.
This same-level fallback is not evidence of Search-Team Round 2.

## 1. Clarifying questions

Registered-user login/profiles, catalog/listing/addition and checkout are in
reported scope; guest and order-history features are excluded. Who may add
products? Inventory fungible or assigned? Is payment authorization separate from
capture? What is oversell policy? May external payment be uncertain? Which taxes/
shipping/currency/returns apply?

Assume authorized merchant catalog writes, fungible stock, no deliberate oversell,
one currency per order, payment authorization then capture under provider contract,
and bounded inventory holds. Fulfillment/returns are downstream extensions.
Search prices are advisory; checkout locks an authoritative quote version.

## 2. Functional requirements

Authenticate registered users, authorize profile/catalog changes, browse/search,
validate cart and current quote, reserve stock, create one logical order per
checkout intent, initiate duplicate-safe payment and emit fulfillment/notification
intents. Expose order status for checkout recovery even though history browsing
is excluded. Support expiry, cancellation and reconciliation of uncertain effects.

## 3. Nonfunctional requirements and SLOs

Assume browse p99 <200 ms, durable order creation p99 <500 ms excluding payment,
99.9% availability and no duplicate logical order/charge for an idempotent intent.
Payment completion latency depends on provider/user action; return PENDING rather
than fabricate finality. Stronger correctness for stock/ledger, eventual search/
notification. Business must approve hold duration and any oversell policy.

## 4. Capacity estimates with explicit calculations

Reported workload: 100k orders/day => 1.157/s average; assume 20x peak => 23.15/s.
At 3 KB order metadata, 100k x 3 KB = 300 MB/day, 109.5 GB/year, or 328.5 GB with
three copies before indexes/history. If 1M users is independently assumed and
each makes three **browse requests/day**, browse is 3M/86,400 = 34.72/s average;
20x = 694.4/s. It does not imply 3M orders/day.

Assume three line items/order: 300k line items/day. A 15-minute hold at peak
23.15 orders/s implies up to 20,835 simultaneous holds if load remains at peak
and each checkout holds for all 900 seconds. At 1 KB hold metadata => 20.835 MB,
not the inventory quantity reserved. Provider quotas and hot SKUs dominate before
global byte volume. Do not copy the post's inconsistent 90 GB/~1 TB arithmetic.

## 5. Entities, invariants, state machines, and data model

`User`, `Product`, `SKU`, `Quote(id, version, expiry, line_prices, currency)`,
`Inventory(sku, available, reserved, allocated, version)`, `Hold(id, checkout, sku, quantity,
expiry, fencing_version, state)`, `Order(id, customer, checkout_key, total,
currency, state, version)`, `PaymentAttempt(id, order, provider_key, reference,
state)`, `Outbox`, `LedgerEntry`.

Order: `PENDING_PAYMENT -> AUTHORIZED -> CAPTURE_PENDING -> CONFIRMED`, with
`CANCELLED | PAYMENT_REVIEW` branches for known failure or uncertainty.
Payment: `CREATED -> PROCESSING -> AUTHORIZED -> CAPTURED`, with FAILED/UNKNOWN/
VOIDED/REFUNDED branches governed by provider reality. Hold: `ACTIVE -> CONSUMED |
EXPIRED | RELEASED`. Available stock cannot go negative; one checkout key maps
to one logical order; every payment attempt has stable provider identity.

**Worked example:** stock 2; buyers A/B each request 2. Conditional inventory
transaction grants A only. A's provider authorizes but reply times out: UNKNOWN,
not FAILED. Hold expiry races confirmation: CAS decides one outcome; if hold
already expired and stock was reallocated, do not confirm shipment automatically.
Reconcile payment and void/refund as appropriate; never oversell silently.

## 6. API design and contracts

`POST /quotes` returns current authoritative total/currency/expiry.
`POST /checkouts` with stable Idempotency-Key, quote ID/version and item quantities;
returns durable order ID and actual PENDING_PAYMENT state. Same caller/key/
different request hash 409. Expired quote 409/422, insufficient stock 409,
unauthorized 403/404, overload 429/503.

`GET /orders/{id}` owner-only status supports timeout recovery, not a browsing
history product. `POST /orders/{id}/payment-attempts` reuses existing active
attempt or explicitly creates a permitted new one after known failure.
Provider webhook verifies authenticity, deduplicates event ID and conditionally
advances state. Client redirects are not proof of payment success.

## 7. Database choices, schemas, constraints, and indexes

Relational order/payment authority: unique `(customer_id, checkout_key)`,
unique scoped idempotency key with request hash/recorded response, unique provider
payment reference and ledger source identity. Inventory conditional update:
reserve only where `available >= quantity`, subtract available/add reserved in
the same transaction. Multi-SKU reservations use consistent lock order in one
shard/transaction when possible; cross-shard reservations require a saga with
explicit partial-hold cleanup, not assumed global ACID.

Order/outbox/idempotency share authority transaction. Do not keep a DB transaction
open while calling payment. Double-entry ledger when money is accounted: entries
balance per currency and references are unique. Search/Redis are derived; payment
tokens in provider vault, no raw card data in application DB.

## 8. High-level architecture diagram

![Checkout and payment authority architecture](../diagrams/ecommerce-architecture.svg)

Payment provider is outside local ACID. Events carry committed state to search,
fulfillment and notifications; they do not prove external financial settlement.

## 9. Explanation of every component

Identity/profile service owns authenticated users; catalog API owns authorized
product changes; search is advisory discovery; quote/pricing service computes
versioned totals; inventory service owns holds and conditional stock; checkout/
order service owns idempotent state; payment adapter owns stable provider
identity/uncertainty; webhook/reconciler determines real outcomes; outbox/Kafka
decouples downstream effects; ledger records auditable balances; notification
workers distinguish provider acceptance from actual delivery.

Keep bounded provider pools and typed outcomes in Java/Kotlin. Transaction
annotations do not make a remote provider participate in local commit.

## 10. Critical request sequence diagram

![Checkout reservation and uncertain payment sequence](../diagrams/ecommerce-sequence.svg)

Authenticate and resolve existing checkout key -> validate authoritative quote ->
reserve inventory under stable hold identity -> create order/outbox/payment
intent with transactional state -> authorize using stable attempt key outside
DB lock -> persist actual result. On **known authorization success**, consume the
unexpired hold with CAS, moving reserved units to order-owned allocated units.
Persist CAPTURE_PENDING and durable capture intent, call provider capture with
its own stable operation key, then confirm and emit fulfillment only after known
capture success. A cross-service hold-before-order crash is repaired by idempotent
retry/expiry and reconciliation, not hidden.

On provider timeout mark UNKNOWN/PROCESSING and return recoverable pending status.
Webhook or query resolves outcome. Deduplicate out-of-order callbacks and validate
legal transitions. UNKNOWN authorization does not consume stock as a successful
purchase; UNKNOWN capture retains allocated stock while reconciling, subject to
an explicit escalation policy. Failed hold consumption after authorization
requires voiding the authorization. Known capture failure cancels/releases
order-owned allocation idempotently; later captured money after cancellation
requires auditable refund, never silent fulfillment. Capture precedes fulfillment
in this proposed design; another policy would need different states/contracts.

## 11. Scaling, partitioning, hot keys, and regional strategy

Shard orders by customer/order key and inventory by SKU/location; acknowledge
cross-shard saga boundaries. Flash-sale hot SKU needs admission, stock buckets
with controlled allocation or a serialized allocator, not more random DB writers.
No inventory correctness through a stale Redis count.

One fenced inventory/payment write owner per resource. Regional browse can use
stale derived public indexes; checkout authority cannot accept conflicting stock
reservations during partitions. Regional failover must fence old writers and
reconcile outstanding holds/provider operations.

## 12. Caching, queues, retries, backpressure, and DLQs

Cache catalog by market/locale/policy/generation and versioned product data;
prices/stock remain advisory. Quote cache binds cart/customer/currency/promotion
context and expiry; checkout validates authority. Never serve a cached payment
success as evidence for another operation.

Outbox/Kafka is at-least-once; consumers dedupe stable event/order identities.
Retries use bounded jitter for safe reads/known transient operations. Ambiguous
provider writes use original idempotency identity or reconcile; no new random key.
DLQ includes redacted reference/state and repair owner; financial UNKNOWN cases
need reconciliation, not generic retry-all. Apply provider quotas/backpressure
without losing committed order intent.

## 13. Bottlenecks and failure scenarios

Lost checkout response: same key returns same order. Hold expiry/confirmation
race: CAS/fencing. DB commit then Kafka outage: outbox retries. Provider timeout:
UNKNOWN; do not charge again. Duplicate/out-of-order webhook: verify/dedupe/legal
state transition. Notification down: order still real; retry intent independently.
Quote changes: explicit conflict/requote, never silently change payable amount.

Observe order/hold/ledger invariants, checkout p99, stock contention, orphan hold
age, payment UNKNOWN age, webhook lag, reconciliation discrepancies and provider
cost. Tests: concurrent stock reservation, duplicate intents, expiry races,
payment ambiguity/webhook order, saga compensation, load/skew, provider sandbox,
backup/restore and regional fencing drills.

## 14. Replication, consistency, availability, and recovery

Stock/order/payment identities use strong conditional authority; search and
notifications are eventual. Replication acknowledgment defines accepted-write
RPO; do not promise zero financial data loss from async replicas. Back up
authority/ledger/outbox consistently and test restore.

Recover/fence write owners, rebuild state from DB and durable ledger, query
provider for unresolved attempts, reconcile holds/stock/orders, then admit new
checkout gradually. Restoring SQL cannot undo external captured money.
Assume RTO 30 minutes as a target subject to provider and recovery evidence.

## 15. Trade-offs, alternatives, and future evolution

A modular monolith with SQL transactions may fit 23 peak orders/s better than
many services. Separate services when ownership/scale justify saga complexity.
Short holds reduce hoarding but increase payment-expiry races. Async checkout
improves resilience but requires honest pending UX. Strict no-oversell may reject
sales during partitions; business can choose a different explicit policy.

Secure auth/ownership, merchant permissions, rate/abuse limits, tokenized payments,
audited operator actions and PII-safe logs. Use expand-contract schemas, shadow
read projections, internal sandbox and canary payment routes; never replay real
charge intents in load tests. Rollback preserves state/ledger compatibility.

**Follow-ups:** Why not 2PC with provider? Provider does not join our DB transaction.
How prevent duplicate capture? Stable attempt/provider key, unique references and
reconciliation; local key alone is insufficient. Search says available? Advisory;
conditional reservation decides. Compensate means erase history? No, append an
auditable void/refund/release transition.

**Closing:** “Browse can be eventually consistent, but checkout must revalidate
quote and reserve authoritative inventory. I make one checkout intent one logical
order, track payment attempts explicitly and treat timeouts as uncertain.
Outbox events decouple downstream work, while reconciliation handles the fact
that a provider cannot share our transaction. I prefer a lean transactional
core at this workload and add distribution only where its benefits exceed the
new correctness and operational costs.”
