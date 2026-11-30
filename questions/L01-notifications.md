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
