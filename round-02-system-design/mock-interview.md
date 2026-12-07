# Offline Round 2 mock script

Assumed **60-minute practice**, not a confirmed format. R2-F reports one hour;
R2-M1 reports first 20 minutes projects but no total duration. Do not silently
transfer either to the user's interview. This is a script with model-answer
links, not an interactive mock requiring the user to respond now.

## Primary Search-Team rehearsal

| Minutes | Interviewer prompt | Candidate checkpoint / model answer |
|---|---|---|
| 0-5 | “Design search with incremental catalog updates and useful results when a dependency slows.” | Scope authority, advisory stock, mandatory policy, lexical versus optional branches. P01 sections 1-3 |
| 5-12 | “Assume 10M variants, 10k peak QPS, 1k updates/s.” | Calculate lexical/vector/log/egress and mean concurrency, label overhead. P01 section 4 |
| 12-20 | “Show APIs, versions, index schema and cursor semantics.” | Atomic source versions/tombstones, query-bound PIT cursor; no read-then-blind-write. P01 sections 5-7 |
| 20-30 | “Walk a request and a mutation.” | One remaining deadline, parallel bounded fan-out; durable sink outcome before contiguous progress. P01/P03 section 10 |
| 30-40 | “Delete races old snapshot; embedding finishes late; consumer rebalances.” | Shared gate, retained deletion version, source/model match, ownership/fencing. P02 sections 5/10/14 |
| 40-48 | “Redis disappears; vector stalls; required lexical shard fails.” | Bounded miss load, explicit lexical-only if allowed, 503 for required failure; no empty success. P03 sections 12-13 |
| 48-55 | “Roll out new analyzer/model, then p99 and freshness regress.” | Shadow/reconcile/canary, live old generation, P0 mitigation/communications, rollback gates. P01/P02 sections 13-15 |
| 55-60 | “What is the main trade-off and what would you simplify?” | Justified lexical-first or one-engine MVP, tested thresholds and concise closing |

Full answers: [P01](individual-solutions/P01-search-platform.md),
[P02](individual-solutions/P02-streaming-index.md),
[P03](individual-solutions/P03-serving-aggregation.md).

## Project-heavy reported-format branch

Use the first 20 minutes for a **real** project: business problem, candidate
ownership, baseline, architecture, trade-off and one measured outcome only if
documented. Then introduce a new search/freshness requirement.

Follow-ups: “Why this DB/isolation?”, “Consumer dies after DB write?”, “Topic
storage fills?”, “How prevent duplicate events?”, “How did you coordinate source
and SRE teams?”, “What would you change now?” Use
[R02](individual-solutions/R02-project-evolution.md) and
[answered technical probes](technical-follow-ups.md). A polished hypothetical
reference design is not a substitute for truthful personal scope.

## Explicit Senior R2 prompt branches

Choose **one** branch instead of the primary prompt; do not cram three full
designs into one hour.

**Logging:** “Durable ingestion, search and retention for many tenants.”
At 15 minutes ask “What does 202 mean?”; at 30 “Lost ack and duplicate archive?”;
at 40 “Broker disk full and one tenant's wildcard query spikes?”; at 50
“Restore and prove coverage.” Answer: [R01](individual-solutions/R01-distributed-logging.md).

**Chat:** “Design a chat application.” Do not supply unreported constraints as
historical facts. At 15 minutes ask “Sequence and dedupe?”; at 30 “Gateway dies,
device reconnects?”; at 40 “Revoked membership races message?”; at 50 “Huge group/
regional split?” Answer: [R03](individual-solutions/R03-chat.md).

**Ingestion:** “Design a data ingestion pipeline; explain consumer-node
consistency.” At 20 minutes ask “Full state or delta?”; at 35 “Backfill v5 after
delete v7?”; at 45 “Offset 12 finishes before 11?”; at 50 “Current rollback and
replay horizon?” Answer: [P02](individual-solutions/P02-streaming-index.md).

## Unknown-round fallback substitutions

These are not confirmed R2 formats: Lead ecommerce R06/Twitter R07, Senior
agent platform R04/MCP R05. Swap one into the same timing route if preparing
broadly. Payment UNKNOWN, current feed visibility, action-bound approval and
discovery-versus-permission are decisive correctness probes, respectively.

## Scoring and repair

Score 0-4 in each: framing/SLOs, correctness/invariants, interfaces/data/diagram,
failure/recovery/testing, Lead ownership/communication. Total 20 is a practice
rubric, not an employer hiring threshold. A 4 defends concrete trade-offs and
failure behavior; 2 has plausible happy path but missing hard boundary; 0 is
incorrect or cannot explain.

Red flags requiring repair regardless of total: authorization via stale cache,
Kafka EOS claimed for external effects, timestamp-as-universal-version,
commit-before-write, stale rollback generation, blind ambiguous provider retry,
all-failed sources as empty 200, or invented personal achievements.

Strong Lead signals: quantify fan-out/backlog; distinguish mean/p99; name
authority/ownership/fencing; define who mitigates/reconciles; communicate user
impact and partner contracts; keep production extensions separate from lean core.
Repair the two lowest dimensions with a concrete worked example and redraw,
then repeat a different failure branch.
