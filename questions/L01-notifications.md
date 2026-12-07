# L01. Design a notification service in 60 minutes

**Public Senior R1 notification-LLD report, S06.** Exact constraints unavailable. This is an original, lean Python implementation; no real messages are sent.

Timing: 0-10 requirements/model; 10-20 contracts/diagram; 20-45 implementation; 45-55 tests/edge cases; 55-60 production trade-offs.

## 1. Clarify requirements and scope

Assume email/SMS through injected existing providers; versioned templates; recipient channel preferences; idempotent submission and status. One intent targets one recipient/channel. Exclude scheduling, campaigns, attachments, actual network clients, persistence and delivery webhooks from the interview implementation.

Provider acceptance is not recipient delivery. Unknown outcomes must not trigger blind retries. API authentication/tenant scoping is outside this local simulation; in a service, keys are scoped to authenticated caller/business event/channel, not trusted global user input.

## 2. Functional requirements

Submit validated immutable intent; reject same-key/different-payload reuse; dispatch once; recheck configured preferences; expose accepted/failed/unknown/suppressed; explicitly retry only bounded known retryable failures.

## 3. Non-functional requirements

Single-process thread-safe claims, deterministic fakes, no raw message logging and no external effects. In-memory accepted intent is **not durable**. Restart recovery, distributed workers and external exactly-once guarantees are deliberately not claimed.

## 4. Entities and class design

Every class in [notifications.py](../practice/notifications.py):

| Class/model | Attributes/types/defaults | Methods and responsibility |
|---|---|---|
| Channel enum | EMAIL=`email`, SMS=`sms` | Enum values identify transport |
| State enum | QUEUED, SENDING, ACCEPTED, UNKNOWN, FAILED, SUPPRESSED | Explicit lifecycle |
| Intent, frozen dataclass | key:str, recipient:str, channel:Channel, template:str, variables:tuple[tuple[str,str],...] | Generated constructor/equality; immutable idempotency payload |
| Delivery, frozen dataclass | intent:Intent; state:State=QUEUED; attempts:int=0; provider_ref:str or None=None; retryable:bool=False | Generated constructor/equality; detached state snapshot |
| Sender protocol | No state required | send(key:str, recipient:str, body:str)->str: provider acceptance ref or typed error |
| ProviderUncertain | RuntimeError message | Inherited exception constructor: unknown outcome |
| ProviderRejected | retryable:bool=False; message via RuntimeError | __init__(message:str,retryable:bool=False)->None: known failure classification |
| RecordingSender | calls:int=0; _outcomes:list[str]; _accepted:dict[str,str]; _lock:Lock | __init__(outcomes:list[str] or None=None); send(...)->str: sandbox acceptance/deduplication/error simulation |
| NotificationService | _senders:dict[Channel,Sender]; _templates:dict[str,str]; _preferences:dict[str,frozenset[Channel]]; _deliveries:dict[str,Delivery]; _lock:Lock; max_attempts:int=3 | __init__(senders,templates,preferences,max_attempts); submit(key,recipient,channel,template,variables:Mapping[str,str])->Delivery; get(key:str)->Delivery; dispatch(key:str)->Delivery; retry_known_failure(key:str)->Delivery |

Template names include version, such as `order:v1`. Constructor copies configuration; preference updates and template mutation are outside this implementation. Standard-library Lock/Protocol/Mapping are dependencies, not newly designed domain classes.

## 5. Relationships and responsibilities

Service stores Delivery containing Intent, and calls an injected Sender for its Channel. Sender handles transport outcome, not intent ownership or retries. Immutable snapshots cannot alter service state. Template rendering/validation is local and small; extract a renderer only when independent complexity warrants it.

## 6. Appropriate patterns

Strategy via Sender for genuine provider variation; constructor DI for testability. No factory hierarchy, service locator or separate microservice per class.

## 7. Interfaces and contracts

`submit`: nonempty key/recipient, supported channel/template, string variables and valid formatting. Same immutable intent returns existing snapshot; changed payload conflicts. `get`: unknown key raises KeyError. `dispatch`: only QUEUED may claim; other states return their actual snapshot, so concurrent calls cannot send twice.

Provider contract: return acceptance reference; raise ProviderRejected for known failure, ProviderUncertain for ambiguous result. Unexpected adapter/programming errors propagate; do not convert them into success. In this simple simulator such an error can leave SENDING; production reconciliation must treat unresolved in-flight work as unknown.

`retry_known_failure`: FAILED + retryable + attempts below cap only. No retry from ACCEPTED, UNKNOWN, SUPPRESSED or permanent failure.

## 8. Class and state diagram

### Production HLD walkthrough

**This section is a production design extension, not functionality implemented by `notifications.py`.** Use the existing 12-step LLD for the runnable interview exercise. For an HLD discussion, spend 10 minutes on requirements/scale, 15 on data/API/architecture, 15 on delivery correctness, 10 on failures/recovery and 10 on trade-offs.

**Mental model: a dispatch office.** Receiving a parcel, handing it to a courier and proving it reached the recipient are different events. Our API can guarantee durable acceptance of a notification intent without claiming that an email/SMS is already delivered.

![Durable notification intent, provider dispatch and uncertain-outcome recovery](../diagrams/notifications-detailed.png)

[Editable diagram](../diagrams/notifications-detailed.svg).

#### 1. Clarify scope

Assume authenticated internal producers, email/SMS, one recipient/channel per delivery, versioned templates, current consent/preferences, retry-safe acceptance and delivery status. Exclude bulk campaign targeting, scheduling and attachments from MVP. Ask whether transactional and marketing messages have different policy and urgency.

#### 2. Functional requirements

Accept a valid intent, deduplicate by caller/business event/channel, durably queue it, check permitted dispatch policy, call the provider and expose truthful status. Handle known rejection separately from an ambiguous timeout. If supported, consume authenticated provider callbacks to record actual delivery/bounce.

#### 3. Non-functional requirements

Illustrative targets: acceptance p99 below 300 ms, 99.9% acceptance availability, and 99% of ordinary intents reaching a provider attempt within 60 seconds. Recipient delivery depends on external providers and must have a separate metric. Consent correctness and no silent accepted-intent loss are hard boundaries; durability is only as strong as the database acknowledgment/replication contract.

#### 4. Capacity estimates

Assume 10M deliveries/day, a 10x peak factor, 1 KB durable intent and 200 ms mean provider call. Average rate is about 116/s; peak about 1,160/s. Raw intents use 10 GB/day or 300 GB for 30 days before indexes, status events and replicas.

Peak concurrency at that mean call time is roughly `1,160 × 0.2 = 232` provider calls. Provider quotas may require lower concurrency and queueing. With arrival 1,160/s but allowed completion 1,000/s, backlog grows 160/s; adding workers does not override the provider quota.

#### 5. Entities and lifecycle

`NotificationIntent` holds tenant, business_event_id, recipient reference, channel, template version and immutable variables. `Delivery` holds delivery_id, intent_id, state/version, attempt count, next_attempt_at and provider reference. `Attempt` records outcome class and timestamps; `ProviderReceipt` deduplicates callbacks.

States begin `QUEUED -> SENDING -> ACCEPTED | FAILED | UNKNOWN | SUPPRESSED`. A provider callback may advance accepted work to `DELIVERED` or `BOUNCED` under a documented transition policy. Keep immutable attempt evidence; do not treat a delayed older callback as authority to regress newer state.

#### 6. APIs

`POST /v1/notifications` with an authenticated scoped idempotency key returns 202 plus delivery ID and `QUEUED` **after durable commit**. Same key/same payload returns the recorded contract; changed payload returns 409. `GET /v1/notifications/{id}` is caller-authorized. Validate content with 400/422, quotas with 429, and mandatory acceptance dependency failure with 503.

Provider callback endpoints verify signatures/authentication and event identity. A random external callback must not mark a notification delivered.

#### 7. Storage and indexes

Use relational authority for intent/delivery/idempotency/outbox. Enforce unique `(tenant_id, business_event_id, recipient_ref, channel)` under the chosen business identity and unique scoped API keys. Index pending work by `(state, next_attempt_at, delivery_id)`. Persist attempt and callback identities.

The durable transaction stores intent, response and outbox work together. Contact details/preferences can remain in an existing authoritative service; store references and minimized dispatch evidence rather than unnecessary copies of PII.

#### 8. Architecture

Read the first lane: producer -> authenticated API -> transactional intent/outbox -> relay/channel queue. Read the second: a worker consumes work, claims the delivery conditionally, checks current policy/renders the pinned template, then calls a bounded provider adapter. Read the third: persist outcome and process authenticated callbacks or uncertainty reconciliation.

The lanes reuse the same delivery authority. Queue completion follows a durable outcome/next action; it does not mean the recipient received the message. Email/SMS workers and quotas are isolated so one provider cannot exhaust every API thread.

#### 9. Why the components exist

The outbox closes the database/publish gap. The queue absorbs bursts. Conditional claims prevent two current workers from owning the same delivery state. Provider adapters isolate outcome semantics and timeouts. A retry scheduler handles known retryable failures; reconciliation handles uncertainty. The status API reads durable state, not ephemeral worker memory.

#### 10. Critical flow and the hard race

1. API commits one intent and queued delivery, then returns the durable identifier.
2. Relay may duplicate publication; the worker checks delivery state/version before dispatch.
3. Worker acquires a conditional claim, validates policy and calls the provider using a stable provider idempotency key **if supported**.
4. Provider accepts the message, but the response is lost. Persist `UNKNOWN` or reconcile expired in-flight work as uncertain.
5. Query provider status or retry using a supported deduplication contract. Without such support, do not promise duplicate-free recovery or blindly resend.

An expired database lease can prevent a stale worker committing protected state, but cannot recall an email already sent externally. Fencing and provider idempotency solve different parts of this race.

#### 11. Scaling

Partition queue work by delivery identity/channel as required; independently scale providers under quotas. Use bounded batch sizes, concurrency and max attempts. Prioritize urgent transactional work separately from marketing. Recheck dispatch permission under an explicit freshness contract; a stale preference cache is not proof of current opt-in.

#### 12. Caching and queues

Cache immutable versioned templates and permitted metadata, not durable delivery ownership. Channel queues isolate outages. Retry known transient failures with bounded exponential backoff, jitter and deadlines; retain observable failed/unknown work for repair. Poison templates do not become infinite retries.

#### 13. Bottlenecks, failure and security

Monitor accepted-to-attempt age, oldest queued intent, provider latency/quota, unknown outcome count, retries, callback lag and consent suppression. Redact contact/message content in logs and restrict who can send templates to which recipients.

Test commit-response loss, duplicate queue events, concurrent claims, provider timeout-after-acceptance, consent revocation, invalid callbacks and outbox replay. A provider outage preserves queued intents and true status instead of reporting recipient delivery.

#### 14. Replication and recovery

Start with a write-owning authority and multi-AZ durability meeting the negotiated accepted-write guarantee. On failover fence old claims, restore intent/delivery/outbox, replay queues and reconcile unresolved `SENDING` work as uncertain rather than assuming nothing was sent. Define provider-status retention and dedupe windows before claiming retry safety. Backups, retention and restore drills are required; replicas alone are not backups.

#### 15. Trade-offs and follow-ups

Async dispatch isolates acceptance latency but permits queue delay. Provider dedupe reduces duplicates only within its supported key/retention contract. Without provider reconciliation, choose and communicate the business trade-off between possibly duplicated versus possibly unsent work; there is no local-lock solution that guarantees both.

**Why not send inside the API request?** Provider latency/outage and the acceptance-response race become coupled; durable async intent offers a clearer contract. **Can we guarantee exactly-once recipient delivery?** Not from our database or Kafka alone. **MVP first?** One provider per channel, durable intent/outbox, truthful statuses and failure repair; scheduling, campaigns and richer analytics come later.

```text
NotificationService --> Delivery --> Intent --> Channel
        |
        +--> Sender protocol <-- RecordingSender

QUEUED --> SENDING --> ACCEPTED
   |           +--> UNKNOWN
   |           +--> FAILED --explicit bounded known retry--> QUEUED
   +--> SUPPRESSED
```

## 9. Complete implementation

The complete Python 3 source, imports and every class are in [practice/notifications.py](../practice/notifications.py); the runnable sample is in [practice/demo.py](../practice/demo.py); regression tests in [practice/test_practice.py](../practice/test_practice.py).

```text
practice/
  __init__.py
  notifications.py
  demo.py
  test_practice.py
```

No external dependencies. `python3 -m practice.demo notifications`; `python3 -m unittest practice.test_practice.NotificationTests`.

Claim under a lock, release before provider I/O, then save outcome under the lock. No replacement claim is allowed while SENDING; the simulator has no lease expiry/reassignment. Frozen snapshots and copied configuration prevent accidental state mutation.

## 10. Extensibility, errors and edge cases

Add a real provider implementing Sender, with client deadlines and provider idempotency, without changing core routing. Cross-channel fan-out needs separate delivery keys. Marketing versus transactional consent must be a policy decision.

Production enhancements, **not part of the runnable implementation**: relational uniqueness/outbox for durable intent, authenticated callback deduplication, conditional claim/lease fencing, uncertain-outcome lookup, bounded backoff/jitter scheduler, provider quotas/bulkheads, metrics and redaction. A local lease cannot prevent an old worker's external duplicate send; provider deduplication/reconciliation still matters.

Complexity: expected O(1) state lookup/claim plus O(v log v + rendered length) submission work for v variables; provider cost external; O(number of retained deliveries + configuration) memory. This simulator has no retention cleanup; do not deploy it as an unbounded durable queue.

## 11. Testing strategy

Test duplicate/same-key conflicts, valid formatting, unsupported channel/template, preference suppression, known/permanent rejection, unknown no-retry, attempt cap, concurrent dispatch and provider acceptance versus delivery. Fakes make outcomes deterministic and send nothing. Real adapters require sandbox contracts and timeout-after-acceptance tests.

## 12. Demonstrate execution

```python
from practice.notifications import Channel, NotificationService, RecordingSender

sender = RecordingSender()
service = NotificationService(
    {Channel.EMAIL: sender}, {"order:v1": "Order {id} accepted"},
    {"sandbox": frozenset({Channel.EMAIL})},
)
service.submit("event-1:email", "sandbox", Channel.EMAIL, "order:v1", {"id": "42"})
print(service.dispatch("event-1:email").state.value)  # accepted
print(service.dispatch("event-1:email").state.value)  # accepted
print(sender.calls)                                 # 1
```

Demo output: `accepted`, `calls=1`, `unknown`, `suppressed`.

**Spoken closing:** “I separate durable intent in production from provider acceptance, keep routing/transport contracts narrow, and make duplicate/unknown outcomes explicit. The code demonstrates local correctness without pretending it implements a distributed delivery platform.”
