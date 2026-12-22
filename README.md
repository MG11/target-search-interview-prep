# Target Lead Search Engineer: round-by-round preparation

**Current: round 3, search-focused HLD.** Your recruiter said it will be "mostly high level design around search" (relayed by you on 21 December 2026). Start with the [round-3 priority checklist](round-03-search-hld/README.md#priority-checklist): eight standalone practice HLDs in priority order, fundamentals, readiness criteria, a mock interview and study plans. Round 2 (System design / HLD, confirmed by you on 7 December 2026) is complete; its [pack](rounds/round-2-system-design.md) is kept unchanged as history.

**36 earlier standalone answers plus 8 round-3 search HLDs.** The earlier set has two full HLDs plus 34 additional technical, JVM, coding, LLD, machine-coding, debugging and leadership answers. The [round-by-round index](rounds/README.md) separates the rounds from the coding/technical and leadership tracks. The exact round-3 prompt and format, and other round formats, remain unconfirmed.

| Start here | Evidence | Focus |
|---|---|---|
| [Round 3: search HLD — start here](round-03-search-hld/README.md) | Recruiter guidance relayed by you; no exact prompt verified; all eight answers are practice | Priority checklist, eight 15-section search HLDs, 16 diagram pairs, C1–C10 concepts, mock interview and study plans |
| [Round 2: HLD (completed, historical)](rounds/round-2-system-design.md) | Your confirmed round-2 format; kept unchanged | Two complete designs first, then correctness, latency/scale and search follow-ups |
| [All rounds and preparation tracks](rounds/README.md) | Round 2's format is confirmed; round 3 has recruiter guidance only | Coding/JVM/LLD and leadership material kept separate without inventing a round sequence |
| [Detailed system-design guide: 13 topics](system-design-guide.md) | Reviewed original designs; illustrative assumptions | Worked examples, plain-language explanations and a detailed left-to-right HLD for every topic |
| [01. Product search platform](01-product-search.md) | Role-based practice; not a reported Target question | Retrieval latency, hybrid ranking, streaming correctness, migrations and operations |
| [02. Product ratings and reviews](02-ratings-reviews.md) | One anonymous exact-title Lead Engineer first-round report | Verified-purchase eligibility, moderation, aggregates, owner insights and delivery estimation |
| [Sources and confidence](sources.md) | Inspected public and signed-in sources | Role requirements versus reports versus engineering synthesis |
| [34 additional questions and answers](questions/README.md) | Reported, official and role-based practice clearly separated | Search/Kafka/JVM, nine DSA problems, notification LLD, rate limiter, code review and eight STAR templates |
| [Runnable Python and commands](practice/README.md) | Original standard-library implementations | Complete sources, five demos (including round-3 search primitives) and regression/concurrency tests |
| [Earlier mixed-format plan and mock scripts](study-plan.md) | Historical broad preparation; not the round-2 or round-3 schedule | Coding/project/repo-review mock variants for other formats |
| [Final-day cheat sheet (earlier rounds)](cheat-sheet.md) | Short spoken reminders | Correctness pitfalls, core patterns and real-story prompts; round 3 has its own [final-day sheet](round-03-search-hld/final-day.md) |
| [Correctness and coverage review](review.md) | Validation and interview usability | Counts, boundaries, assumptions and remaining uncertainty |

Each **HLD** includes all 15 requested sections, actual capacity calculations, API contracts, schemas/indexes, technology alternatives, component explanations, critical request sequences, scaling, failure/recovery, security, observability, testing, rollout, cost and interviewer follow-ups. Other answers use your category-specific framework, not 15 HLD sections everywhere.

Diagrams are original **left-to-right PNGs**, with editable SVG sources in `diagrams/`. There are 17 pairs: four original architecture/sequence diagrams plus 13 detailed design walkthroughs. [Text companions](diagrams/text-diagrams.md) support quick revision. Round 3 adds 16 more pairs, an architecture and a sequence diagram for each search HLD, in `round-03-search-hld/diagrams/` with their own [text companions](round-03-search-hld/diagrams/text-diagrams.md). No Mermaid. View the Markdown on GitHub to see the embedded images.

**Interview use:** follow the timing map in each answer, clarify assumptions, and invite the interviewer to choose deeper branches. Full reference coverage does not mean delivering a 60-minute monologue.

**Evidence limits:** your round-2 HLD format is user-confirmed, not a general claim about Target's interview sequence. Round 3's "mostly high level design around search" is recruiter guidance relayed by you; no exact Target Lead Search round-3 prompt was verified, and its format, duration and interviewer are unknown. The eight round-3 HLDs are engineering synthesis for practice, not predictions. The ratings/reviews report is another candidate's first round, is Lead-specific and does not name the team or location. Product search is engineering synthesis from the official role requirements. All traffic, storage, latency, recovery and staffing numbers are explicit interview assumptions, not Target production facts.

Programming practice uses **Python 3.10+**, standard library only. JVM questions explain Java/Kotlin-specific semantics; Python practice does not replace the job's requested JVM expertise. Confirm allowed language during the interview.

Leadership answers are explicit fact-safe templates: fill them from real experience. No personal achievements or metrics are invented. This repository intentionally excludes the candidate's resume, contact information, browser captures and employer-specific internal architecture. The examples must not be presented as the candidate's historical implementation.

Validate locally from repository root: `python3 validate_playbook.py`. This runs structural checks, tests and exact demo-output comparisons. It does not benchmark production systems.

Target's official guidance expects independent answers from personal knowledge without external AI assistance during the interview. Use this material for preparation beforehand.
