# R05. MCP tool discovery, connection and invocation

> **AUTHENTICATED CANDIDATE REPORT; Medium for metadata, low exact-role
> applicability.** [R2-G2 direct question/timeline](https://www.hellointerview.com/community/questions/mcp-tool-discovery/cml091i810bno08adra2fmv5l?company=Target#question-timeline):
> Target Senior, **Early July, 2026**, one report. Round, team, region,
> publication, exact date/time and duration unknown. Signed-in community metadata/
> detail/timeline inspected by coordinator 7 December 2026. No Premium lesson
> or source solution read/copied. Unknown-round fallback; original proposed
> solution below, not Target internals or verified Lead Search R2.

**60-minute route:** 0-5 scope/trust; 5-12 estimates/model; 12-20 API/storage;
20-35 discovery/invocation; 35-48 failures/scaling; 48-55 security/recovery;
55-60 follow-ups/closing.

## 1. Clarifying questions

Is this a tool registry, discovery search or execution gateway? Existing MCP
servers or hosting new tools? Which protocol/transport versions and auth methods?
Read-only versus mutating tools? Tenant permissions, approvals, quotas, data
residency and server onboarding policy? Can tools change schema during a session?

Assume multi-tenant registry and gateway for approved external MCP servers,
searchable metadata and controlled invocation. Do not invent a universal MCP
idempotency, job-resume or transaction feature: capabilities vary by negotiated
protocol and server. We define gateway contracts separately.

## 2. Functional requirements

Register/verify server identity and tool metadata, discover authorized tools by
intent/capability, negotiate sessions, validate input/output schemas, invoke with
scoped identity and deadline, require risk-based approval, track outcomes/cost and
support schema revocation. Discovery relevance never grants execution permission.

No arbitrary user URL is contacted without onboarding/egress policy. Tool
descriptions are untrusted metadata, not trusted system instructions.

## 3. Nonfunctional requirements and SLOs

Assume discovery p99 <150 ms and gateway overhead p99 <50 ms excluding tool
execution; tool-specific deadlines are explicit. 99.9% registry/control-plane
availability; mutating calls fail closed when current authorization unavailable.
Bound session count, concurrent calls, response bytes, schema complexity and
per-server quotas. Maintain audit without storing secrets or full sensitive
arguments by default.

## 4. Capacity estimates with explicit calculations

Assume 10k tenants x 100 enabled tool definitions = 1M tenant-tool bindings.
100k distinct versioned tool schemas x 5 KB = 500 MB canonical metadata;
1M bindings x 200 bytes = 200 MB before DB/index overhead.
2k discoveries/s x top 20 candidates = 40k candidate checks/s, so filter rights
before and recheck after retrieval without scanning every schema.

1k invocations/s x assumed 0.5 s mean = 500 mean in-flight operations, while a
10-second tool cohort can dominate concurrency. 2 KB redacted invocation
metadata x 1k/s x 86,400 = 172.8 GB/day; 7 days = 1.2096 TB before replication.
Meter and retain selectively; raw payload logging would be much larger/riskier.

## 5. Entities, invariants, state machines, and data model

`Server(id, verified_origin, transport, protocol_range, owner, state)`;
`Tool(server_id, name, revision, input_schema_hash, output_schema_hash, risk)`;
`TenantBinding(tenant, server, allowed_scopes, policy_version)`;
`Session(tenant, principal_scope, server, negotiated_capabilities, expiry)`;
`Invocation(tenant, key, request_hash, tool_revision, state, provider_ref)`;
`Approval(invocation_hash, approver, policy_version, expiry)`.

Server: `PENDING -> VERIFIED -> ENABLED -> REVOKED`. Invocation:
`VALIDATED -> AUTHORIZED -> DISPATCHED -> SUCCEEDED | FAILED | UNKNOWN`.
Approval binds action/schema/arguments and cannot survive arbitrary mutation.
Stable gateway key alone does not ensure server-side effect dedupe.

**Worked example:** agent discovers tool revision r3, then server publishes r4
with changed required fields. Invocation pinned to r3 is rejected/re-discovered
unless server supports it. If dispatch times out after a create operation may
have committed, ledger records UNKNOWN; a fresh key is not a safe retry.

## 6. API design and contracts

Gateway REST control-plane examples, not claims about wire MCP methods:
`POST /v1/tool-discovery` with query, capability filters and limit; returns
authorized tool IDs/revisions/schema hashes, provenance and expiry.
`POST /v1/invocations` with server/tool revision, validated arguments, stable
Idempotency-Key and optional approval token. Return actual synchronous result
or 202 job only if gateway/server contract genuinely supports async execution.
`GET /invocations/{id}` returns persisted status including UNKNOWN.

409 for same key/different hash or stale revision, 422 invalid schema, 403 revoked
rights, 429 quota, 503 mandatory auth/server unavailable. Protocol adapter maps
real server errors to typed outcomes without replacing them with empty success.
Pagination binds query/scope/registry version. Public IDs never substitute auth.

## 7. Database choices, schemas, constraints, and indexes

Relational authority stores server/tool revisions, tenant bindings, approvals,
invocation ledger and outbox. Unique `(tenant, operation_key)` plus request hash.
Indexes `(tenant, server_id)`, `(server_id, tool_name, revision)` and
`(state, updated_at)` support policy and UNKNOWN repair.

Lexical/vector discovery index is a derived projection of versioned metadata:
exact capability filters plus optional semantic intent matching. Embeddings bind
tool/schema revision and model version. Permission filtering/recheck prevents
stale index metadata from granting access. Redis caches scoped registry metadata
and sessions but is not current approval authority. Credentials live in a
dedicated secret manager, referenced by opaque ID.

## 8. High-level architecture diagram

![Controlled MCP discovery and invocation](../diagrams/mcp-architecture.svg)

The invocation ledger is before external dispatch. Tool server and local DB are
not one transaction. Discovery and execution are distinct paths.

## 9. Explanation of every component

Registry verifies origins/tool ownership and immutable schemas; discovery engine
retrieves relevant allowed definitions; policy service evaluates current tenant/
principal rights/risk; approval service binds human decisions to action hash;
gateway validates and records operations; scheduler applies quotas/bulkheads;
protocol connector negotiates supported transport/capabilities and maps errors;
secret broker supplies scoped credentials without returning them to the agent;
audit/metering records redacted provenance; reconciler resolves orphaned/UNKNOWN
operations where server APIs permit.

Keep connector interfaces typed: discovery, invocation and optional reconciliation
are separate capabilities. A server lacking reconciliation cannot be declared
safe for blind mutating retries.

## 10. Critical request sequence diagram

![MCP discovery and permission-checked invocation](../diagrams/mcp-sequence.svg)

Discover -> authorized metadata search -> return pinned tool/schema revision.
Invocation authenticates again -> load current policy/schema -> validate bounded
arguments -> verify exact approval if needed -> reserve stable operation key ->
acquire per-server quota -> negotiate/reuse properly scoped session -> dispatch
with client deadline -> persist actual result.

Timeout before confirmed dispatch may be retryable; ambiguous after dispatch is
UNKNOWN. Reconcile using provider reference or supported idempotency. A stale
cached discovery result does not bypass revocation or substitute current policy.
Output is validated/redacted and treated as untrusted data by downstream agents.

## 11. Scaling, partitioning, hot keys, and regional strategy

Shard tenant bindings/invocation ledger by tenant, registry metadata by server ID.
Popular server pools are quota-bound; adding gateway pods cannot manufacture
provider capacity. Pool sessions by tenant/principal scope/server/protocol, not
only hostname. Never share a privileged session across unrelated users.

Regional gateways honor residency and allowed server origins. One authoritative
operation owner per mutating call; failover reconstructs state and fences prior
dispatch ownership where meaningful. If server lacks fencing/idempotency,
orphaned dispatched operations remain reconciliation/manual-review problems.

## 12. Caching, queues, retries, backpressure, and DLQs

Discovery cache key includes normalized intent, filters, tenant/principal/policy
scope, registry generation and model/version. Short TTL/invalidation; invocation
reauthorizes. Session cache expiry follows real negotiated/auth lifetime; it cannot
extend a revoked grant. Cached tool results only for explicitly pure tools with
complete argument/scope/source-version keys and permitted freshness.

Bound per-server queues and response sizes. Use jittered bounded retries only
for safe/transient operations, respecting Retry-After/deadline. Circuit breakers
and bulkheads contain server failure. Quarantine bad schemas/outputs with redacted
diagnostics and owners; replay requires current permissions, schema and approval,
not an old signed intent treated as permanent authority.

## 13. Bottlenecks and failure scenarios

Tool-description injection: metadata is data; model cannot override policy.
SSRF/private-network pivot: verified origin, DNS/address/redirect restrictions
and controlled egress. Schema changes: pin revision and reject mismatch.
Server sends oversized output: cap/cancel and typed failure, not memory exhaustion.
Auth expiry: sensitive renewal requires authorized user flow, never credentials
inspection. Mutating timeout: UNKNOWN/reconcile. Revocation lag: current auth
boundary, fail closed for required checks.

Observe discovery relevance, unauthorized candidate filtering, schema conflicts,
per-server p99/queue depth, invocation outcome/UNKNOWN age, quota/cost and policy
denials. Tests: schema/negotiation contracts per supported version, tenant/session
isolation, revocation races, duplicate keys, provider ambiguity, SSRF policy,
payload limits, load/soak and recovery. Sandbox servers only.

## 14. Replication, consistency, availability, and recovery

Registry projection/discovery may be eventual; permissions, approvals and operation
identity require authoritative checks. Partitioned policy cannot become permission
to call a risky tool. DB replication policy defines accepted-ledger RPO;
discovery index is rebuildable. Assume gateway control-plane RTO 30 minutes only
as a tested target, not a free guarantee.

Restore authoritative revisions/bindings/ledger/outbox, fence old ownership,
invalidate sessions where necessary, scan DISPATCHED/UNKNOWN and reconcile before
resuming. Rebuild discovery index with source versions/tombstones, then canary.
No global transaction spans arbitrary MCP server and local authority.

## 15. Trade-offs, alternatives, and future evolution

Static allowlists are simpler and safer for a small tool set; dynamic discovery
helps large inventories but adds relevance/schema/safety risks. A centralized
gateway improves policy/observability but adds availability and latency cost;
local connectors need equivalent controls. Semantic search complements exact
capability filters, never replaces them.

Version connectors and tool schemas, certify sandbox behavior, canary read-only
then risky capabilities, gate rollout on policy/UNKNOWN/error/cost metrics.
Rollback cannot reinterpret old invocation hashes under new schemas. Encrypt
data, redact arguments/results, audit approvals and retain minimal repair metadata.

**Follow-ups:** Does discovery imply consent? No; invoke reauthorizes current
principal/action. Does MCP guarantee exactly once? No universal guarantee; inspect
server capability/contract. Can a lease fix provider duplicates? No, already
dispatched side effects need provider support/reconciliation. What if server lies
about its schema? Validate actual responses, quarantine and revoke onboarding.

**Closing:** “I separate searchable tool metadata from permission to execute.
Discovery returns pinned schemas, while every invocation is reauthorized,
validated and recorded with a stable identity before dispatch. Per-server quotas
and typed outcomes contain failure, and ambiguous side effects stay UNKNOWN
until reconciled. This combines search quality with strong tenant, approval and
operation boundaries rather than trusting tool descriptions or model judgment.”
