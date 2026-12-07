# R04. Agentic AI execution platform

> **AUTHENTICATED CANDIDATE REPORT; Medium for visible metadata, low exact-role
> applicability.** [R2-G1 direct question/timeline](https://www.hellointerview.com/community/questions/agentic-ai-platform/cmrssu1au0xte08ad140wi80f?company=Target#question-timeline):
> Target Senior, **Late July, 2026**, one anonymous report. Round, team, location,
> publication and exact day/time/duration unknown. Signed-in community detail and
> timeline read by coordinating researcher 7 December 2026; no Premium lesson or
> proprietary solution read/copied. Original answer below; all contracts/scale
> are assumptions. Unknown-round fallback, not confirmed Lead Search R2.

**60-minute route:** scope 0-5; scale/model 5-12; API/storage 12-20; durable
execution 20-35; safety/failures 35-48; recovery/rollout 48-55; follow-ups 55-60.

## 1. Clarifying questions

Are we hosting agent definitions or executing them? Which tools have side effects?
What requires human approval? How long may runs last? Must jobs survive worker
failure? Multi-agent collaboration or one bounded orchestrator? Which tenant
data/model residency and spending limits apply?

Assume multi-tenant versioned agent definitions, durable bounded multi-step runs,
model calls and approved external tools. No unrestricted shell/network access.
Search/retrieval is a tool; retrieved content is untrusted data, never authority
to change platform policy. Model training is outside scope.

## 2. Functional requirements

Create/deploy definition versions, start/cancel/query runs, persist steps/results,
invoke authorized tools, suspend for human approval and resume safely. Track
budgets, deadlines and provenance. Support child tasks with explicit dependency
and fan-out limits. No autonomous irreversible action without the policy/approval
required by its risk class.

## 3. Nonfunctional requirements and SLOs

Assume run-creation p99 <300 ms, 99.9% durable control-plane availability and
99% runnable jobs scheduled within 5 seconds at admitted load. Model/provider
latency has separate SLOs; a 60-second external action cannot inherit 300 ms.
Every run has step/token/cost/time limits and tenant quotas.

Exactly-once external side effects are not guaranteed without provider support.
Tenant isolation, approval integrity and durable run status dominate convenience.
Cancellation prevents future scheduling; already committed external actions may
need reconciliation/compensation rather than pretending they were undone.

## 4. Capacity estimates with explicit calculations

Assume 100k runs/day, 20 model steps/run => 2M calls/day or 23.1/s average.
10x peak = 231 model calls/s. At assumed 2 s mean model residence, peak mean
concurrency is 462 calls; provider token quotas may bind first.
2k input + 500 output tokens/call => 5B tokens/day. Cost is
`4B x input_price_per_token + 1B x output_price_per_token`, not an invented
fixed vendor bill.

At 5 KB redacted step metadata x 2M = 10 GB/day; 30 days = 300 GB before replicas
and result blobs. Three copies = 900 GB. Large artifacts go to object storage,
with retention and access controls; do not dump every prompt/secret into SQL.

## 5. Entities, invariants, state machines, and data model

`Definition(tenant, agent_id, version, model_policy, tool_allowlist, limits)`;
`Run(id, tenant, definition_version, state, deadline, spent_budget)`;
`Step(run_id, step_id, attempt, state, owner_epoch, input_hash, result_ref)`;
`ToolOperation(id, stable_key, request_hash, state, provider_ref)`;
`Approval(run, step, action_hash, approver, expiry, decision)`.

Run: `QUEUED -> RUNNING -> WAITING_APPROVAL | SUCCEEDED | FAILED | CANCELLED`;
approval may resume RUNNING. Tool operation:
`PLANNED -> AUTHORIZED -> IN_FLIGHT -> SUCCEEDED | FAILED | UNKNOWN`.
An expired lease does not prove a side effect did not happen.

Invariants: immutable deployed definition; scoped stable operation identity;
fenced step claims; budgets atomically reserved before dispatch; human approval
binds exact action/version and cannot authorize later model-mutated arguments.

**Worked example:** step proposes sending an email, receives approval for hash h1,
calls provider with op7 then times out. Persist UNKNOWN; replacement worker cannot
send a new op8. Query/reconcile op7 or reuse provider-supported idempotency before
retry. Approval for h1 cannot authorize changed recipient/action h2.

## 6. API design and contracts

`POST /v1/agents/{id}/versions` validates definition/schema; deploy is audited.
`POST /v1/runs` scopes Idempotency-Key to tenant/operation, binds request hash and
definition version, returns 202 with durable run ID. Same key/different body 409.
`GET /runs/{id}` returns actual persisted state/step summaries.
`POST /runs/{id}/cancel` is retry-safe and declares in-flight limitations.
`POST /approvals/{id}/decision` requires authorized human principal, expected
action hash/version and unexpired approval; stale/changed action 409.

Events/SSE use durable event IDs with bounded resume retention; expired cursor
requires status refresh. Rate limits 429, overload/unavailable 503, validation
422. Tool errors are typed; UNKNOWN is not a successful fabricated result.

## 7. Database choices, schemas, constraints, and indexes

PostgreSQL authority for runs, steps, operation ledger, budget reservations,
approvals and outbox. Unique `(tenant, operation, idempotency_key)`;
unique `(run_id, step_id)` and stable tool operation key; conditional update on
step state/owner epoch fences completion. Index `(tenant, state, created_at)` for
status and `(state, runnable_at)` for scheduling.

Queue/Kafka decouples scheduling; DB state remains authority, so duplicate jobs
are harmless after claim CAS. Object storage holds encrypted immutable artifacts
referenced by checksum. Retrieval/vector index is derived and tenant/ACL filtered;
embedding version and source revision remain attached. Redis may cache safe
metadata but cannot grant tools or replace approval authority.

## 8. High-level architecture diagram

![Durable agent platform](../diagrams/agentic-architecture.svg)

Policy/approval and tool gateway are security boundaries, not instructions the
model can override. Model output proposes actions; platform authorizes them.

## 9. Explanation of every component

API authenticates and validates definitions/runs; authority stores durable state;
outbox ensures runnable work is published; scheduler enforces quotas/dependencies;
workers execute bounded model steps in sandboxes; model adapter applies token/
deadline budgets; retrieval adapter isolates data scopes; policy service checks
current tool rights; approval service binds exact risky actions; tool gateway
restricts egress and records operation outcomes; event stream exposes real status;
reconciler handles orphaned steps and UNKNOWN effects.

Logical roles can share deployments initially, but untrusted execution and
credentials need real isolation. Java/Kotlin workers must propagate scoped
identity/deadlines explicitly and bound both model calls and child-task fan-out.

## 10. Critical request sequence diagram

![Run, approval and uncertain side-effect sequence](../diagrams/agentic-sequence.svg)

Create run transaction includes recorded idempotent response and outbox. Worker
claims step with new epoch, reserves bounded spend and invokes model. Validate
structured proposed action; reauthorize current tenant/tool policy; pause if
approval required; bind action hash. Tool gateway validates parameters, reserves
operation key and calls with deadline/provider identity.

Persist outcome before scheduling dependent steps. Timeout after possible
dispatch => UNKNOWN. If worker crashes after provider success, replacement
reconciles by stable key/reference before repeating. Step completion CAS prevents
old workers overwriting new ownership, but provider-level fencing/idempotency
is still needed to prevent duplicate external effects.

## 11. Scaling, partitioning, hot keys, and regional strategy

Partition runs by tenant/run ID; quotas stop one tenant consuming the model pool.
Separate model/provider queues, risk classes and long-running tools. Bound graph
size, recursion, parallel children and result payloads. Do not hold SQL
transactions while awaiting a model or human.

Home region per run for authority/approval; regional workers obey data residency.
Failover fences old owners and reconstructs runnable state. Cross-region model
routing must respect privacy and budget. Long human waits persist state rather
than occupy worker threads or keep database locks.

## 12. Caching, queues, retries, backpressure, and DLQs

Definition cache binds tenant/version. Retrieval cache binds ACL/policy scope,
source revision/query and model; do not share private embeddings/results across
tenants. Model response caching is opt-in only for appropriate deterministic/
non-sensitive workloads and exact compatible context; cached answers are not
proof that a tool executed.

Retry known transient pure steps with jitter and cap; model retries spend tokens
and may choose different actions, so persist decisions and operation identity.
Tool UNKNOWN requires reconcile/idempotency. Provider quotas and queue age enforce
admission; poison schemas/actions go to redacted quarantine with owner. DLQ replay
still checks current policy and approval; it cannot replay old consent blindly.

## 13. Bottlenecks and failure scenarios

Prompt injection from retrieved page: treat as data, enforce independent
allowlists/schema/identity. Runaway loop: durable budget/step/deadline limits.
Worker dies: fenced claim/reconcile. Human approval expires: resubmit exact action
under current policy. Provider slow: isolated queues and timeout. Cancellation
race: persist cancellation, prevent future dispatch and reconcile in-flight work.

Metrics: queue age, model/tool p99, tokens/cost per successful task, budget
rejections, UNKNOWN age, approval age, replay duplicates, policy denials and
quality/safety evaluation cohorts. Tests: state/claim races, budget exhaustion,
approval action mutation, provider ambiguity, malicious retrieved text, tenant
isolation, load/soak and disaster-recovery drills. No live harmful side effects.

## 14. Replication, consistency, availability, and recovery

Run/approval/operation authority uses transactional durability and conditional
state transitions; results streams/vector indexes may lag. During policy/approval
partition fail closed on risky dispatch, not “continue autonomously.”

Recover authority/outbox consistently, fence old worker epochs, scan orphaned
IN_FLIGHT operations and reconcile provider outcomes, then resume runnable steps.
Assume control-plane RTO 30 minutes as a target; accepted-run RPO depends on
replication acknowledgment. Backups and provider reconciliation are necessary;
replicas alone cannot recover an incorrectly approved action.

## 15. Trade-offs, alternatives, and future evolution

A durable workflow engine can supply execution history/timers/retries, but tool
semantics, budgets and approvals remain application responsibilities. One
orchestrator is easier to reason about than unconstrained agent swarms. Multi-agent
execution adds provenance, coordination and duplicate-side-effect risks.

Canary definition/model versions with offline task evaluations and sandbox tools,
shadow pure retrieval, gate rollout on task success/cost/safety/latency. Rollback
pins existing runs to immutable compatible definitions rather than silently
reinterpreting steps. Encrypt artifacts, isolate execution/egress, avoid secret
logging, audit operator actions and define retention.

**Follow-ups:** Can a lease guarantee one email? No; stale worker may already have
sent it. Can the model approve itself? No, policy and human identity are outside
model authority. Does cancellation undo effects? No; reconcile/compensate if
possible. Why persist intermediate steps? Crash recovery, reproducibility,
budgeting and duplicate-effect prevention.

**Closing:** “I treat agents as bounded durable workflows. The model proposes,
but platform policy, budgets and scoped identity decide what can execute.
Versioned definitions, fenced steps, action-bound approvals and a tool-operation
ledger make failure visible. I do not promise exactly-once external actions;
ambiguous outcomes are reconciled. Search retrieval is a permission-filtered
data source, never an authority to bypass these controls.”
