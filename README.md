# Target Lead Engineer, Search Team: interview preparation

**Current focus: [Round 2 SYSTEM DESIGN](round-02-system-design/README.md).**
Ten new complete HLDs prioritize search, incremental indexing, low-latency
aggregation and reported Senior Round 2 formats. Lead unknown-round fallbacks
remain separate. [Fresh evidence](round-02-system-design/sources.md) and
[coverage dispositions](round-02-system-design/coverage.md) distinguish exact
rounds, historical material and original practice. No exact Search-Team R2
question report was found; do not treat practice as a prediction.

**46 standalone answers total:** 10 new Round 2 preparation HLDs plus all 36
historical answers below. This established repository is **PUBLIC**; no visibility
change was made. Candidate location, interview date and actual R2 duration are
unconfirmed. Use the [flexible R2 plan](round-02-system-design/study-plan.md),
not the dated round-one “tomorrow” schedule.

## Preserved round-one preparation (30 November 2026)

**36 standalone answers:** two full HLDs plus 34 additional technical, JVM, coding, LLD, machine-coding, debugging and leadership answers. Original solutions are calibrated to a hands-on Senior/Lead interview; the exact Search Team format is still unconfirmed.

| Start here | Evidence | Focus |
|---|---|---|
| [01. Product search platform](01-product-search.md) | Role-based practice; not a reported Target question | Retrieval latency, hybrid ranking, streaming correctness, migrations and operations |
| [02. Product ratings and reviews](02-ratings-reviews.md) | One anonymous exact-title Lead Engineer first-round report | Verified-purchase eligibility, moderation, aggregates, owner insights and delivery estimation |
| [Sources and confidence](sources.md) | Inspected public and signed-in sources | Role requirements versus reports versus engineering synthesis |
| [34 additional questions and answers](questions/README.md) | Reported, official and role-based practice clearly separated | Search/Kafka/JVM, nine DSA problems, notification LLD, rate limiter, code review and eight STAR templates |
| [Runnable Python and commands](practice/README.md) | Original standard-library implementations | Complete sources, four demos and regression/concurrency tests |
| [Priority study plan and interview scripts](study-plan.md) | Planning assumptions, not predicted interview agenda | Eight-hour schedule, shorter fallback and four offline mock variants |
| [Final-day cheat sheet](cheat-sheet.md) | Short spoken reminders | Correctness pitfalls, core patterns and real-story prompts |
| [Correctness and coverage review](review.md) | Validation and interview usability | Counts, boundaries, assumptions and remaining uncertainty |

Each **HLD** includes all 15 requested sections, actual capacity calculations, API contracts, schemas/indexes, technology alternatives, component explanations, critical request sequences, scaling, failure/recovery, security, observability, testing, rollout, cost and interviewer follow-ups. Other answers use your category-specific framework, not 15 HLD sections everywhere.

Diagrams are original **left-to-right PNGs**, with editable SVG sources in `diagrams/`. No Mermaid. View the Markdown on GitHub to see the embedded images.

**Interview use:** follow the timing map in each answer, clarify assumptions, and invite the interviewer to choose deeper branches. Full reference coverage does not mean delivering a 60-minute monologue.

**Evidence limits:** the exact Search Team's round-one format is unconfirmed. The ratings/reviews report is Lead-specific but does not name the team or location. Product search is engineering synthesis from the official role requirements. All traffic, storage, latency, recovery and staffing numbers are explicit interview assumptions, not Target production facts.

Programming practice uses **Python 3.10+**, standard library only. JVM questions explain Java/Kotlin-specific semantics; Python practice does not replace the job's requested JVM expertise. Confirm allowed language during the interview.

Leadership answers are explicit fact-safe templates: fill them from real experience. No personal achievements or metrics are invented. This repository intentionally excludes the candidate's resume, contact information, browser captures and employer-specific internal architecture. The examples must not be presented as the candidate's historical implementation.

Validate everything from repository root: `PYTHONDONTWRITEBYTECODE=1 python3 validate_playbook.py`.
This checks both historical and Round 2 structure, links, fences, source coverage,
diagrams, Python syntax, tests and exact historical demo outputs. It does not
benchmark production systems. New diagrams are reproducible standard-library SVGs:
`python3 round-02-system-design/render_diagrams.py`.

Target's official guidance expects independent answers from personal knowledge without external AI assistance during the interview. Use this material for preparation beforehand.
