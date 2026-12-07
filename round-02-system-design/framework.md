# Interactive Lead-level HLD framework

Use the 15 numbered sections in each answer. Their content is standalone;
this sheet explains how to present rather than recite it.

| Minutes | Conversation / checkpoint |
|---|---|
| 0-5 | Clarify scope, authority and one irreversible correctness boundary. “Which failures must never produce a plausible success?” |
| 5-12 | Requirements/SLOs, worked capacity math, entities and invariants. Label every guessed number. |
| 12-20 | APIs, state transitions, schemas/indexes and transaction/ownership boundary. |
| 20-35 | Draw architecture left-to-right; walk one successful request and one race using the sequence diagram. |
| 35-48 | Skew, partitioning, deadlines, queues, cache failure, retries, DLQs and degraded semantics. |
| 48-55 | Recovery, replication/fencing, security, tests, migration/canary/rollback, cost and team ownership. |
| 55-60 | Interviewer-selected follow-ups and concise closing. |

Times total 60 minutes and are practice only. For project-heavy format, start
with actual architecture/personal ownership, then apply these lenses to the
requested evolution; do not jump directly to a greenfield reference design.

## Search correctness checklist

Authority-defined versions, atomic conditional sink mutation, retained tombstones,
same-version conflict detection, contiguous completed progress, async model/source
version matching, proven snapshot/change boundary and current rollback generation.
Offsets are not search visibility; Kafka EOS is not external-index atomicity.

## Serving checklist

One remaining deadline; required versus optional branches; client timeouts and
bounded pools; complete cache keys; immutable response after return; honest
mode/coverage. Policy cannot degrade to allow. Exact identifiers, analyzer
compatibility, lexical facets and hybrid score fusion must have defined semantics.

## Lead ownership checklist

State the decision and the rejected alternative. Name source, platform, serving,
SRE and product dependency owners. Agree canary/rollback gates, P0 commander and
update cadence, operational SLOs and repair obligations. Separate factual personal
contribution from hypothetical reference architecture; never invent metrics.

Diagrams are viewable SVGs rather than Mermaid. Architecture arrows indicate
logical dependency, not a magical shared transaction; sequence text defines
atomic boundaries and outcome uncertainty.
