# Flexible Search-Team Round 2 plan

This is **priority**, not historical chronology. Interview date/location/duration
are unconfirmed; no “tomorrow” assumption. Keep the complete ten-answer inventory
even if only the core can be rehearsed today.

## Priority and rationale

1. **P02 -> P01 -> P03:** replay/deletes/rebuilds, search semantics, strict-latency
   aggregation. These directly address the supplied Search JD.
2. **R02:** real-project ownership, decision rationale, evolution and technical
   probes; several explicit Senior R2 reports support this format.
3. **R01 -> R03:** distributed logging and chat are explicit adjacent Senior R2
   HLD reports. Use them to practise authority, logs, fan-out and recovery.
4. **R06 -> R07:** same-level Lead reports but unknown design round; optional
   ecommerce correctness and Twitter skew/fan-out fallback.
5. **R05 -> R04:** recent Senior unknown-round AI metadata; useful retrieval/tool
   safety fallback, not evidence that the Search Lead interview is AI-focused.

Existing R1 ratings/reviews remains a complete same-level reference, not a new
R2 priority. Preserve JVM depth: Kafka Streams state/join semantics, executor/
connection isolation, Java memory/atomicity and Kotlin cancellation—not just Python.

## Three-hour triage

| Minutes | Work | Output |
|---|---|---|
| 45 | P02 replay/delete/rebuild and source versions | Draw version gate and explain one snapshot/delete race |
| 40 | P01/P03 serving | 200 ms budget, required/optional policy, complete cache key |
| 35 | R02 and truthful project facts | Five-minute real architecture, exact ownership and one improvement |
| 35 | R01 core plus Kafka/DB follow-ups | Acceptance versus visibility, transaction/offset boundary |
| 25 | Final-day sheet and incident drill | Speak restoration plan and answer two hardest follow-ups |

Total **180 minutes**, breaks additional. This is not enough for ten full mocks.

## Two-day deliberate preparation

| Day / minutes | Work and evidence |
|---|---|
| Day 1 / 90 | P02 full 60-minute design plus 30-minute repair; run local tests |
| Day 1 / 90 | P01/P03 architecture, relevance/facets, deadlines and degradation |
| Day 1 / 60 | Real R02 story and technical follow-ups; verify every personal metric |
| Day 1 / 60 | One 60-minute logging/chat mock, not both |
| Day 2 / 60 | Repair weakest mock dimensions; redraw diagrams without looking |
| Day 2 / 90 | The other explicit-R2 prompt, then 30-minute failure/rollback drill |
| Day 2 / 60 | Lead ecommerce/Twitter fallbacks; derive invariants, not memorize |
| Day 2 / 60 | JVM/streaming/incident/stakeholder cross-questions |
| Day 2 / 30 | Optional AI/MCP only if core is sound |
| Day 2 / 30 | Final-day sheet, practical environment and rest plan |

Total **300 + 330 = 630 minutes**, breaks additional. If more time exists,
rotate one 60-minute mock plus a 30-minute repair session per weak design,
then revisit after a day. Do not equate time spent reading with retained ability.

## Final 24 hours (relative to actual interview)

No new breadth. Rehearse one source-version race, one deadline timeline, one
current rollback and one truthful project. Run the existing practice commands
once if useful; do not install production infrastructure. Prepare factual
questions about scope/scale/required sources and actual JVM stack.

Protect sleep and logistical readiness. Final 45-minute revision: project/opening
10, ingestion/rebuild 10, serving budget/cache 10, P0/ownership 10, environment 5.
Use independent answers during the interview; preparation material is not a
license to use outside assistance against employer rules.
