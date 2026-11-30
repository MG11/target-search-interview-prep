# J05. How do SOLID and Spring boundaries help a search/notification service?

**SOLID public L4 R1 S08; Spring/extensibility later-round theme S07.** The worked boundaries are original practice.

## 1. Definition

SOLID provides design heuristics: single responsibility, open/closed, substitutability, interface segregation and dependency inversion. Spring DI supplies dependencies; transaction interception applies around supported proxied method calls.

## 2. How it works

Separate validation/policy, orchestration, persistence and external transport when their reasons to change differ. Depend on narrow interfaces, inject providers and keep contracts consistent: a substitute sender must not change “accepted” into “delivered” silently.

Open/closed means adding a real channel/provider through a contract without repeatedly changing unrelated orchestration, not removing all conditionals. Interface segregation avoids forcing a simple provider to implement unused capabilities.

Spring transactions typically use proxies; same-instance self-invocation can bypass normal interception. Default rollback behavior differs for unchecked versus checked exceptions; configure the intended contract. A database transaction does not include an arbitrary HTTP provider just because its call appears inside an annotated method.

## 3. Why it is needed

Testable boundaries let fake providers reproduce errors and isolate failure-heavy work. They also make partner ownership and external consistency explicit.

## 4. Example

NotificationService owns intent/state. Sender owns provider submission. The repository owns atomic claim/idempotency. A template renderer validates versioned variables. In the lean Python exercise, these boundaries are logical rather than separate microservices.

## 5. Trade-offs

Excessive interfaces/one-class-per-step make a 60-minute implementation harder. DI can obscure control flow if overused. Long DB transactions held across network calls increase locks/timeout risk.

## 6. Alternatives

Plain constructor injection and small functions may suffice. Use Strategy for actual transport variation; use an outbox for durable intent, not a pattern name to hide dual-write failure.

## 7. Interview answer

“I apply SOLID where change and test boundaries justify it: orchestration, policy, state and transport. I keep interfaces small and contracts substitutable. Spring DI/transactions help wiring and local atomicity, but do not magically make external effects part of one transaction.”

**Follow-ups:** Which principle is violated by a god service? Several, chiefly multiple unrelated responsibilities. How test? Inject deterministic fakes; contract-test adapters separately. Why not microservice each class? Deployment boundaries need isolation/scale/ownership reasons.
