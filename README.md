# Target Lead Search Engineer: round-one preparation

**36 standalone answers:** two full HLDs plus 34 additional technical, JVM, coding, LLD, machine-coding, debugging and leadership answers. Original solutions are calibrated to a hands-on Senior/Lead interview; the exact Search Team format is still unconfirmed.

| Start here | Evidence | Focus |
|---|---|---|
| [Detailed system-design guide: 13 topics](system-design-guide.md) | Reviewed original designs; illustrative assumptions | Worked examples, plain-language explanations and a detailed left-to-right HLD for every topic |
| [01. Product search platform](01-product-search.md) | Role-based practice; not a reported Target question | Retrieval latency, hybrid ranking, streaming correctness, migrations and operations |
| [02. Product ratings and reviews](02-ratings-reviews.md) | One anonymous exact-title Lead Engineer first-round report | Verified-purchase eligibility, moderation, aggregates, owner insights and delivery estimation |
| [Sources and confidence](sources.md) | Inspected public and signed-in sources | Role requirements versus reports versus engineering synthesis |
| [34 additional questions and answers](questions/README.md) | Reported, official and role-based practice clearly separated | Search/Kafka/JVM, nine DSA problems, notification LLD, rate limiter, code review and eight STAR templates |
| [Runnable Python and commands](practice/README.md) | Original standard-library implementations | Complete sources, four demos and regression/concurrency tests |
| [Priority study plan and interview scripts](study-plan.md) | Planning assumptions, not predicted interview agenda | Eight-hour schedule, shorter fallback and four offline mock variants |
| [Final-day cheat sheet](cheat-sheet.md) | Short spoken reminders | Correctness pitfalls, core patterns and real-story prompts |
| [Correctness and coverage review](review.md) | Validation and interview usability | Counts, boundaries, assumptions and remaining uncertainty |

Each **HLD** includes all 15 requested sections, actual capacity calculations, API contracts, schemas/indexes, technology alternatives, component explanations, critical request sequences, scaling, failure/recovery, security, observability, testing, rollout, cost and interviewer follow-ups. Other answers use your category-specific framework, not 15 HLD sections everywhere.

Diagrams are original **left-to-right PNGs**, with editable SVG sources in `diagrams/`. There are 17 pairs: four original architecture/sequence diagrams plus 13 detailed design walkthroughs. [Text companions](diagrams/text-diagrams.md) support quick revision. No Mermaid. View the Markdown on GitHub to see the embedded images.

**Interview use:** follow the timing map in each answer, clarify assumptions, and invite the interviewer to choose deeper branches. Full reference coverage does not mean delivering a 60-minute monologue.

**Evidence limits:** the exact Search Team's round-one format is unconfirmed. The ratings/reviews report is Lead-specific but does not name the team or location. Product search is engineering synthesis from the official role requirements. All traffic, storage, latency, recovery and staffing numbers are explicit interview assumptions, not Target production facts.

Programming practice uses **Python 3.10+**, standard library only. JVM questions explain Java/Kotlin-specific semantics; Python practice does not replace the job's requested JVM expertise. Confirm allowed language during the interview.

Leadership answers are explicit fact-safe templates: fill them from real experience. No personal achievements or metrics are invented. This repository intentionally excludes the candidate's resume, contact information, browser captures and employer-specific internal architecture. The examples must not be presented as the candidate's historical implementation.

Validate locally from repository root: `python3 validate_playbook.py`. This runs structural checks, tests and exact demo-output comparisons. It does not benchmark production systems.

Target's official guidance expects independent answers from personal knowledge without external AI assistance during the interview. Use this material for preparation beforehand.
