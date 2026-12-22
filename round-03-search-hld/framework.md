# Interactive 60-minute search-HLD framework

Every Round 3 answer uses the same 15 numbered sections and the same time boxes,
so you can switch prompts without switching mental models. The sections hold
reference depth. This sheet shows how to **present** that depth in a
conversation the interviewer steers.

> Practice structure only. The real round's duration, format and prompt are
> unknown ([R3-S01](sources.md#user-supplied-and-role-evidence)). If the slot is
> 45 minutes, compress sections 11-15 into one ten-minute "scale, failure and
> trade-offs" block, and keep the clarification and correctness opening intact.

## Time boxes

| Minutes | Sections | What you say and draw | Checkpoint question to the interviewer |
|---|---|---|---|
| 0-5 | 1 | Clarify users, scope, scale, freshness, and which data is authoritative vs. derived. Name one boundary that must never fail silently. | "Should I optimize for exact lookups, discovery, or both?" |
| 5-12 | 2-4 | Functional requirements, SLOs and worked capacity math. Label every number as an assumption. | "Do these scale numbers match what you had in mind?" |
| 12-20 | 5-7 | Entities, invariants, APIs, schemas and indexes. State the transaction or ownership boundary. | "Any contract you want me to make stricter?" |
| 20-35 | 8-10 | Draw the left-to-right architecture, explain each component, then walk one success path and one race or failure path on the sequence. | "Which path would you like to go deeper on?" |
| 35-48 | 11-13 | Partitioning, hot keys, deadlines, caches, queues, retries, DLQs, degraded modes and failure scenarios. | "Should I cover regional failure or hot partitions first?" |
| 48-55 | 14-15 | Consistency, recovery, security, tests, rollout and rollback, cost, alternatives and evolution. | "Is there a trade-off you'd like me to defend?" |
| 55-60 | Close | Answer follow-ups, then give the two-minute summary. | "Anything you want me to revisit?" |

These times total 60 minutes. Stop each box when its checkpoint is answered. If the
interviewer interrupts with a branch, take it, then state which section you
are skipping or compressing.

## Opening script: about 90 seconds

1. Restate the prompt in one sentence, including the user-visible outcome.
2. Ask at most five clarifying questions: query types, catalog size and churn,
   QPS and latency budget, freshness expectations, and which source is
   authoritative for price, stock and eligibility.
3. State your assumptions aloud: "I'll assume 10M sellable variants and 10k peak
   QPS. Tell me if you want a different scale."
4. Name the correctness boundary: "Results are a derived projection. They may be
   briefly stale, but they must never show a policy-ineligible item, and an
   older event must never overwrite a newer one."

## How each section earns its time

| Section | Strong signal | Weak signal to avoid |
|---|---|---|
| 1. Clarifying questions | Asks about authority, freshness and query mix before choosing technology | Jumps to "use Elasticsearch" in the first minute |
| 2. Functional requirements | Separates retrieval, ranking, presentation and operations | Lists UI features only |
| 3. Nonfunctional requirements and SLOs | Gives p99 budgets, freshness SLOs and degraded-mode availability | Says "low latency and highly available" without numbers |
| 4. Capacity estimates | Shows arithmetic and turns it into shard, replica and memory decisions | Quotes numbers without using them |
| 5. Entities and invariants | States per-authority versions, tombstones and eligibility as invariants | Treats the index as the source of truth |
| 6. API design | Includes cursor, mode, coverage, deadline and versions | Returns only `items[]` |
| 7. Storage and indexes | Explains analyzers, doc values, vector fields and bitmaps, with alternatives | Names a database without a schema |
| 8. Architecture | Draws left to right with separate data and serving paths | Draws one synchronous line from source to user |
| 9. Components | Gives each box one responsibility and one failure mode | Describes boxes only by product name |
| 10. Sequence | Shows the deadline, branch outcomes and race handling | Shows only the happy path |
| 11. Scaling | Covers partitioning, hot keys, replicas and regions | Says "add more nodes" |
| 12. Caching and queues | Defines complete cache keys, bounded queues, retries with budgets and DLQ replay | Says "cache everything" or retries without bounds |
| 13. Failures | Covers detection, blast radius and user-visible behavior for each failure | Says "it will fail over" |
| 14. Consistency and recovery | Defines what is strong vs. eventual, plus RPO/RTO and replay | Claims exactly-once end to end |
| 15. Trade-offs | Gives the rejected alternative, why, and when you would switch | Says one option is always best |

## Search correctness checklist

Use this list to self-check any search answer:

- **Derived index.** The search index is a rebuildable projection; authorities
  own the truth for catalog, price, inventory and policy.
- **Version per authority.** Compare versions only within one authority.
  Writes to the sink are conditional, so the newest version wins regardless of
  arrival order.
- **Tombstones dominate.** Deletes carry versions and are retained longer than
  the maximum replay and lateness window.
- **Durable before commit.** The sink write must be acknowledged before the
  contiguous offset commit. Kafka exactly-once covers Kafka state and topics,
  not an external index.
- **Eligibility is mandatory.** Policy and eligibility filters apply in every
  retrieval branch, and a policy failure never degrades to "allow".
- **Single vector space.** A query embedding is compared only with document
  vectors from the same model version.
- **Defined semantics.** Exact identifiers, facets, sorting and pagination have
  written semantics for hybrid result sets.

## Serving checklist

- **One deadline.** The request carries one deadline; every hop computes its
  remaining budget and refuses work that cannot finish in time.
- **Mandatory vs. optional.** Name each branch's class. Optional branches have
  a fallback; mandatory branches have an honest error.
- **Truthful response.** The response reports `mode` and `coverage`. Partial
  results are never cached as complete.
- **Complete cache keys.** Keys include query, filters, sort, page, locale or
  store set, index generation, model version and experiment bucket.
- **Bounded everything.** Pools, queues, retries, fan-out width and merge
  depth all have limits. A bulkhead per dependency isolates slowness.

## Lead ownership checklist

- **Decisions.** State the decision, the rejected alternative and the condition
  under which you would revisit it.
- **Owners.** Name the owners: catalog, pricing, inventory, search platform,
  ranking/ML, SRE and product. Agree SLOs and on-call boundaries with each.
- **Rollout.** Agree canary and rollback gates before rollout. Pre-register
  experiment metrics before analysis.
- **P0.** Know the P0 roles (incident commander, communications, operations),
  the update cadence and the blameless postmortem with owned actions.
- **Truthful stories.** Separate your factual contribution from the reference
  design. Never invent metrics or history; use the
  [leadership track](../rounds/leadership.md) for real stories.

## Diagram conventions

All 16 diagrams are left-to-right PNGs with editable SVG sources and
[text companions](diagrams/text-diagrams.md). Arrows show logical dependency or
request order. A shared arrow is never a shared transaction. Each lane's heading
states its role (request path, data path, verification or operations); colors
only separate neighboring lanes and scenarios. Lanes without arrows are
independent facts or controls, not a sequence. On a whiteboard, draw the same
boxes left to right. Mermaid is intentionally not used.

## If the round is project-heavy instead

Some adjacent Target round-3 reports focused on the candidate's own project
architecture ([R3-S05 and R3-S06](sources.md#adjacent-round-3-reports-publication-dates-only)).
If that happens:

1. Describe your real system's architecture and your personal ownership first,
   using your [project prompt](../questions/B01-project.md).
2. Apply these sections as lenses: capacity, invariants, failure handling,
   migration and trade-offs.
3. Discuss an evolution the interviewer requests, rather than replacing your
   system with a greenfield design from this folder.
