# Round 2 SYSTEM DESIGN: Lead Engineer, Search Team

**Start with search correctness and serving, then rehearse the reported
project-heavy format.** No inspected report verifies this exact Search-Team
Round 2 agenda. The supplied JD is the strongest role signal; Senior reports
provide format/prompts, not certainty about this interview.

Ten new standalone full 15-section HLD answers, each with original architecture
and sequence SVGs, calculations, contracts, worked races, failure/recovery,
answered follow-ups and spoken closing. **Eight report-derived families plus two
original-only practice designs.** Generic reported ingestion is specialized to
search with assumptions explicit. All 36 historical answers remain accessible.

| Navigation | Purpose |
|---|---|
| [Process and strategy](process-and-strategy.md) | Confirmed inputs versus reported formats and unknowns |
| [Evidence ledger](sources.md) | Direct sources, distinct dates/access/confidence and limitations |
| [Source-to-question coverage](coverage.md) | Every discovered theme retained, grouped, excluded with reason or unresolved |
| [Framework](framework.md) | Interactive 60-minute design route and Lead-level invariants |
| [Technical follow-ups](technical-follow-ups.md) | Kafka/DB/HTTP/JVM/IR and production-lag answered probes |
| [Mock script](mock-interview.md) | Offline interviewer branches, checkpoints, model-answer links and rubric |
| [Flexible study plan](study-plan.md) | Priority independent of chronology; no invented interview date |
| [Final-day sheet](final-day.md) | Fast correctness/latency/incident reminders |
| [Validation and three review passes](review.md) | Exact checks, limits, privacy and publishing protocol |
| [Runnable practice](../practice/README.md) | Standard-library Python; local atomicity is not distributed durability |

## Answer index: known date asked, newest first

Sorting uses supported **interview/date asked**, not publication/retrieval.
Approximate labels remain approximate. No priority is implied.

| Date asked / source | Answer | Evidence / applicability |
|---|---|---|
| **Late July, 2026**, [R2-G1](sources.md) | [R04 Agentic platform](individual-solutions/R04-agentic-platform.md) | Authenticated Senior metadata, Medium; round/team/region unknown |
| **Early July, 2026**, [R2-G2](sources.md) | [R05 MCP tools](individual-solutions/R05-mcp-tools.md) | Authenticated Senior metadata, Medium; round/team/region unknown |
| **13 September 2025 inferred from “today”**, [R2-B](sources.md) | [R01 Distributed logging](individual-solutions/R01-distributed-logging.md) | Public Senior explicit R2 HLD, Medium; historical mirror one day earlier |

## Answer index: interview/date asked unknown

No chronological ranking can be asserted within this group. Publication is
shown solely for evidence identification and is **not** date asked.

| ID / answer | Direct evidence / publication only | Role/round / confidence |
|---|---|---|
| [R02 Project architecture and evolution](individual-solutions/R02-project-evolution.md) | [R2-A](https://leetcode.com/discuss/post/6780233/target-interview-experience-by-anonymous-r45a/) pub 25 May 2025; [R2-F](https://leetcode.com/discuss/post/5726972/target-sr-engineer-bangalore-by-anonymou-qcts/) pub 2 Sep 2024; [R2-C](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/) pub 19 May 2024; [R2-M1](https://www.ambitionbox.com/interviews/question/tell-me-about-the-projects-you-have-worked-on-KbOI9Pew) pub 27 Jun 2024 | Multiple adjacent Senior explicit R2 formats, Medium; no inferred asked date |
| [P02 Streaming ingestion / index rebuilds](individual-solutions/P02-streaming-index.md) | [R2-F](https://leetcode.com/discuss/post/5726972/target-sr-engineer-bangalore-by-anonymou-qcts/) pub 2 Sep 2024; [R2-C](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/) pub 19 May 2024 | Generic ingestion Senior R2 and separate R4 occurrence, Medium; search specialization original |
| [R03 Chat](individual-solutions/R03-chat.md) | [R2-M1](https://www.ambitionbox.com/interviews/question/describe-the-high-level-design-of-a-chat-application-KbOLbOAq), pub 27 Jun 2024 | Senior explicit R2 HLD, Medium; group/WebSocket specifics not reported |
| [R06 E-commerce](individual-solutions/R06-ecommerce.md) | [R2-J](https://www.linkedin.com/posts/devopssauravj_systemdesign-activity-7402615189147422721-Uome), visible “1yr • Edited”; secondary snippet pub 4 Dec 2025 unverified | Senior Lead, design round number unknown, Medium; lower-priority same-level fallback |
| [R07 Twitter](individual-solutions/R07-twitter.md) | [R2-K](https://www.glassdoor.co.in/Interview/Target-Interview-E194-RVW102293867.htm), pub 16 Jan 2026 | Lead, design round number unknown, Medium; lower-priority fallback |

No retained question has an unverified **interview-date** claim requiring a
separate ranked group. LinkedIn/Reddit snippets are publication claims only.
All occurrences for grouped questions remain in answer headers and ledger.

## Original practice: no reported date asked

| Answer | Provenance / confidence |
|---|---|
| [P01 Product search](individual-solutions/P01-search-platform.md) | ENGINEERING SYNTHESIS based on [S01 JD](sources.md); Practice only |
| [P03 Multi-system serving aggregation](individual-solutions/P03-serving-aggregation.md) | ENGINEERING SYNTHESIS based on [S01 JD](sources.md); Practice only |

## Historical same-level reference, not new R2 evidence

**4 May 2026** [Lead R1 ratings/reviews](../02-ratings-reviews.md), [R2-E original](https://leetcode.com/discuss/post/8300863/target-lead-enginner-interview-experienc-3oqm/),
Medium; owner feedback/incentives and staffing estimate included. Kept outside
the R2 chronology because its round is explicitly R1. The root
[original product-search HLD](../01-product-search.md), [34-question bank](../questions/README.md)
and [historical study plan](../study-plan.md) remain available.

Python 3.10+ practice does not replace Java/Kotlin/Kafka Streams expertise.
Job posting lists Bengaluru; candidate location and actual round duration are
unconfirmed. Diagrams are directly viewable left-to-right SVGs, no Mermaid.
Use preparation beforehand; official guidance expects independent interview answers.
