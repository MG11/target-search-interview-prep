# Source-to-question coverage and scope

Scope: **Target Lead Engineer, Search Team, Round 2 SYSTEM DESIGN**, with relevant
Senior reports. Ten new standalone full HLD answers; eight report-derived
canonical families and two original-only practice designs. P02 is report-derived
for generic ingestion but its Search specialization is original. Detailed
reported constraints remain separate from chosen solution assumptions.

**No user-supplied problem statements.** The supplied JD is a requirement source,
not a candidate question. Zero resume/attachment documents were read in this
update. Historical 36 answers stay accessible: **46 standalone answers total**.
The existing ratings/reviews HLD is R1, not counted among the ten new files.

## Retained canonical families

Index sorting/priority is intentionally in [README](README.md) and [plan](study-plan.md),
not this traceability table. Every row below maps to one independently usable
15-section answer; variants do not become extra question counts.

| Coverage ID | Source question / occurrence | Disposition |
|---|---|---|
| Q01 | R2-B Senior **R2** distributed logging | Standalone [R01](individual-solutions/R01-distributed-logging.md); capacities/agent/query constraints original |
| Q02 | R2-A/R2-F **R2** project architecture/decisions/improvement/new requirement; R2-C technical R2 project; R2-M1 R2 first 20m projects | Grouped format, standalone [R02](individual-solutions/R02-project-evolution.md); no invented personal answer |
| Q03 | R2-F **R2** ingestion for data-driven development; R2-C **R4** similar ingestion theme | Standalone [P02](individual-solutions/P02-streaming-index.md); both occurrences retained with distinct rounds, original Search specialization explicit |
| Q04 | R2-M1 Senior **R2** chat HLD | Standalone [R03](individual-solutions/R03-chat.md); server-generated answers ignored |
| Q05 | R2-G1 Senior Late July 2026 agentic platform, round unknown | Standalone [R04](individual-solutions/R04-agentic-platform.md), optional unknown-round report |
| Q06 | R2-G2 Senior Early July 2026 MCP discovery/connect/invoke, round unknown | Standalone [R05](individual-solutions/R05-mcp-tools.md); not merged with agent platform |
| Q07 | R2-J Senior Lead ecommerce, round unknown | Standalone [R06](individual-solutions/R06-ecommerce.md); reported constraints retained, source arithmetic corrected |
| Q08 | R2-K Lead Twitter, design round number unknown | Standalone [R07](individual-solutions/R07-twitter.md); visibility/scale assumptions original |
| Q09 | Supplied JD/S01: high-traffic search, hybrid lexical/vector retrieval | Original-only practice [P01](individual-solutions/P01-search-platform.md), no date asked |
| Q10 | Supplied JD/S01: aggregate systems under strict latency/partial failures | Original-only practice [P03](individual-solutions/P03-serving-aggregation.md), no date asked |

## Grouped follow-ups: no silent dropped subquestions

| Source(s) | Visible question/theme | Mapped answer or exact follow-up destination |
|---|---|---|
| R2-A | DB concurrency/isolation; SQL vs NoSQL/choice; CAP | R02 sections 7/14 and [database follow-ups](technical-follow-ups.md#database-isolation-and-choice) |
| R2-A/R2-F | Kafka topics/partitions/groups, consumer failure, node DB consistency, topic full | P02 sections 5/7/10/12/14 and [Kafka follow-ups](technical-follow-ups.md#kafka-and-external-db-consistency) |
| R2-A | REST/HTTP/API principles, exception handling, cache | R02 sections 6/9/12 and [HTTP/cache follow-ups](technical-follow-ups.md#http-errors-and-cache-contracts) |
| R2-C technical R2 | CI/CD, Docker/Kubernetes, Kafka, Prometheus/Grafana, REST | R02 sections 9/13/15 and [delivery/observability](technical-follow-ups.md#delivery-and-observability) |
| R2-M3 R2 Jan 2025 | Distributed microservice transactions, aggregator, indexing structures, thousands QPS, CQRS/API gateway | R02 sections 7/11/15, P03 and [fundamentals](technical-follow-ups.md#distributed-transactions-and-cqrs) |
| R2-N lower-level R2 AI | Vector internals/index/retrieval choice, LLM latency/cost, transformers/embeddings | Existing [T01](../questions/T01-search-fundamentals.md)/[T02](../questions/T02-hybrid-search.md), R04/R05 and [vector follow-ups](technical-follow-ups.md#vector-retrieval-and-model-trade-offs); conceptual theme, not a new HLD prompt |
| R2-N lower-level R3 | Kafka consumers DB read/write: 100k works, lag at 500k events/s; metrics/indexing/sharding/caching | [Incident drill](technical-follow-ups.md#production-lag-drill); adjacent production reasoning, not user's confirmed R2 |
| R2-C R4 | Memcached, CAP, Resilience4j/rate limiter/Hystrix | P02 cache/recovery; [resilience follow-ups](technical-follow-ups.md#delivery-and-observability). Preserve historical tech names without recommending unmaintained defaults |
| S01 supplied JD | Incremental correctness, minimal downtime, P0 incident handling, stakeholder coordination | P01/P02/P03, mock rubric and plan; original practice, not candidate evidence |

## Visible but outside requested round/category

These are **not unanswered retained R2 designs**. They remain visible as an
omission audit and possible future scope; their requirements are not merged into
different correctness problems.

| Source | Prompt/constraints preserved | Explicit reason / existing destination |
|---|---|---|
| R2-E; historical S02 | Purchased-product ratings/reviews, owner feedback/incentives, timeline/team | Explicit **R1**, existing complete [HLD](../02-ratings-reviews.md) and diagrams preserved; lower-priority same-level reference |
| R2-D | OMS create/status, Postgres persistence + Kafka orders topic downstream, eventual Redis/Kafka status, p99 <100 ms, auth/observability/spikes | Explicit **R3**, not R2 HLD; no new standalone in requested round |
| R2-H | Google Drive HLD requirements/data/tables/architecture | Explicit **R3**; excluded adjacent-round generic file-storage expansion |
| R2-C | Google AdSense cache/resilience | Explicit **R3**; not same as Search retrieval or payments; adjacent-round exclusion |
| R2-I | Personalized timely promotions: behavior ingest, multichannel offers, realtime APIs/schema/DB, AB tests and consistency | Overall **R3**, labelled technical R2 by site; weak level/round applicability; excluded rather than mislabelled user's R2 |
| R2-I | General ecommerce plus DSA, overall R2/technical R1 | Lower-confidence Backend level unknown, ambiguous numbering; distinct report preserved, not independent corroboration of R2-J's exact constraints |
| R2-M2 | Skyscanner flight **search and booking**; cache/streaming APIs; interview “before Jul 2025” | Unknown-round Senior and different travel/booking domain, outside focused Search-team R2 package. Advisory search and transactional booking cannot be merged. [Direct cache/stream prompt](https://www.ambitionbox.com/interviews/question/can-you-describe-your-experience-with-cache-and-streaming-apis-specifically-as-they-relate-to-the-experiences-listed-on-your-resume-b5VV3BWRl) |
| R2-H | R2 Redbus LLD entities/classes/interfaces booking journey, no code, plus SQL join | **LLD**, not HLD; do not relabel it to enlarge R2 system-design inventory |
| R2-P | Two-year Software Engineer Bengaluru R2 Uber-like LLD | Wrong level/category; not Senior HLD |
| R2-A | R1 DSA + Lift LLD; R3 incidents/conflicts | Other rounds/categories; existing leadership templates cover practice, not new reported HLDs |
| R2-B | R1 Rotting Oranges/notification LLD | Existing [C01](../questions/C01-rotting-oranges.md)/[L01](../questions/L01-notifications.md); not R2 HLD |
| R2-F | R1 repository code review/fixes/tests | Existing [D01](../questions/D01-ingestion-review.md) is original exercise, not employer code |
| R2-C | R1 parentheses/BST/MST; R2 non-adjacent maximum-sum coding | DSA outside system-design round scope; C08 remains accessible, no claim other tasks have new solutions |
| R2-G0 | Four coding metadata entries: anagrams, tree codec, invert tree, decode string | Existing C03-C06; unknown round, not R2 system design |
| R2-L | Premium All tags 2246/1352/14/451; six-month No data | Coding only, no round/date/level; no new HLD evidence |
| R2-O | Visible Senior R1 Java/Kafka etc. | R1 context only; gated later material not read |
| R2-M directory | R1 URL shortener (pub 7 Jun 2024); R1 Kafka/MVCC (pub 26 Jul 2024) | Explicit R1; technical context only, no new R2 standalone |
| R2-M directory | 2023 HLD without concrete prompt | Unresolved because prompt partial; no invented question/solution |
| R2-N | R1 notification delivery/retry/Saga/2PC | Other round/lower level; existing notification answer remains original, not source solution |
| R2-M trending | Concrete/engine-overhaul questions | Non-software contamination; excluded |

## Access uncertainty / conflicts resolved

No verified exact Lead Search R2 candidate report was found. R2-A/F/M1 support
project-heavy formats; R2-B/M1 support named greenfield prompts; they do not prove
one universal process. S06 mirror/original one-day difference remains visible.
Official guide does not prescribe round order. HI dates are approximate asked
labels, Glassdoor dates are publications, LinkedIn has relative/secondary
publication only; they are never substituted.

Historical “tomorrow” plan remains a dated round-one artifact, not current
timeline. Historical “private” statement is corrected: verified repository
visibility is PUBLIC. Lead/Senior, exact R2/other round/unknown round, original
practice and source-access limits stay distinct. No completeness claim extends
to hidden pages, internet-wide coverage or unavailable article bodies.
