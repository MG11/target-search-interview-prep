# Target Lead Search Engineer: round-by-round preparation

**Upcoming round 2: System design / HLD**, confirmed by you on 7 December 2026. Start with the [round-2 HLD preparation pack](rounds/round-2-system-design.md): priorities, diagrams, follow-ups, a one-hour answer structure and four-hour/two-hour study plans.

**36 standalone answers:** two full HLDs plus 34 additional technical, JVM, coding, LLD, machine-coding, debugging and leadership answers. The [round-by-round index](rounds/README.md) separates HLD from coding/technical and leadership tracks. Other round formats and the exact HLD prompt remain unconfirmed.

| Start here | Evidence | Focus |
|---|---|---|
| [Round 2: HLD — start here](rounds/round-2-system-design.md) | Your confirmed interview format; priorities are recommendations | Two complete designs first, then correctness, latency/scale and search follow-ups |
| [All rounds and preparation tracks](rounds/README.md) | Only round 2's format is confirmed | Coding/JVM/LLD and leadership material kept separate without inventing a round sequence |
| [Detailed system-design guide: 13 topics](system-design-guide.md) | Reviewed original designs; illustrative assumptions | Worked examples, plain-language explanations and a detailed left-to-right HLD for every topic |
| [01. Product search platform](01-product-search.md) | Role-based practice; not a reported Target question | Retrieval latency, hybrid ranking, streaming correctness, migrations and operations |
| [02. Product ratings and reviews](02-ratings-reviews.md) | One anonymous exact-title Lead Engineer first-round report | Verified-purchase eligibility, moderation, aggregates, owner insights and delivery estimation |
| [Sources and confidence](sources.md) | Inspected public and signed-in sources | Role requirements versus reports versus engineering synthesis |
| [34 additional questions and answers](questions/README.md) | Reported, official and role-based practice clearly separated | Search/Kafka/JVM, nine DSA problems, notification LLD, rate limiter, code review and eight STAR templates |
| [Runnable Python and commands](practice/README.md) | Original standard-library implementations | Complete sources, four demos and regression/concurrency tests |
| [Earlier mixed-format plan and mock scripts](study-plan.md) | Historical broad preparation; not the current round-2 schedule | Coding/project/repo-review mock variants for other formats |
| [Final-day cheat sheet](cheat-sheet.md) | Short spoken reminders | Correctness pitfalls, core patterns and real-story prompts |
| [Correctness and coverage review](review.md) | Validation and interview usability | Counts, boundaries, assumptions and remaining uncertainty |

Each **HLD** includes all 15 requested sections, actual capacity calculations, API contracts, schemas/indexes, technology alternatives, component explanations, critical request sequences, scaling, failure/recovery, security, observability, testing, rollout, cost and interviewer follow-ups. Other answers use your category-specific framework, not 15 HLD sections everywhere.

Diagrams are original **left-to-right PNGs**, with editable SVG sources in `diagrams/`. There are 17 pairs: four original architecture/sequence diagrams plus 13 detailed design walkthroughs. [Text companions](diagrams/text-diagrams.md) support quick revision. No Mermaid. View the Markdown on GitHub to see the embedded images.

**Interview use:** follow the timing map in each answer, clarify assumptions, and invite the interviewer to choose deeper branches. Full reference coverage does not mean delivering a 60-minute monologue.

**Evidence limits:** your round-2 HLD format is user-confirmed, not a general claim about Target's interview sequence. Other round formats and your exact prompt remain unknown. The ratings/reviews report is another candidate's first round, is Lead-specific and does not name the team or location. Product search is engineering synthesis from the official role requirements. All traffic, storage, latency, recovery and staffing numbers are explicit interview assumptions, not Target production facts.

Programming practice uses **Python 3.10+**, standard library only. JVM questions explain Java/Kotlin-specific semantics; Python practice does not replace the job's requested JVM expertise. Confirm allowed language during the interview.

Leadership answers are explicit fact-safe templates: fill them from real experience. No personal achievements or metrics are invented. This repository intentionally excludes the candidate's resume, contact information, browser captures and employer-specific internal architecture. The examples must not be presented as the candidate's historical implementation.

Validate locally from repository root: `python3 validate_playbook.py`. This runs structural checks, tests and exact demo-output comparisons. It does not benchmark production systems.

Target's official guidance expects independent answers from personal knowledge without external AI assistance during the interview. Use this material for preparation beforehand.
