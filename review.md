# Coverage, correctness and interview-usability review

## Scope and coverage

**36 standalone answers:** two HLDs and 34 additions. Product search is role-based practice; ratings/reviews is a reported Lead prompt with original solution.

Both cover sections 1-15, timing, clarifying questions, requirements/SLOs, worked capacity estimates, models/invariants, APIs, schemas/indexes, architecture, components, critical sequences, scaling, caching/queues, failures, recovery/consistency and alternatives.

They also include security/privacy, observability, operational tests, canary/rollback, cost drivers, interviewer checkpoints/follow-ups and a two-minute spoken closing. Ratings/reviews includes an assumption-based staffing/delivery plan because the reported interviewer asked for one.

Seventeen left-to-right PNGs accompany seventeen editable SVGs: four original architecture/sequence diagrams plus thirteen detailed walkthroughs covering both HLDs, T01-T09, notifications and rate limiting. No Mermaid. The [system-design guide](system-design-guide.md) indexes the expanded scope and [text companions](diagrams/text-diagrams.md) support revision.

The expansion adds concrete version/delete races, review contribution arithmetic, stream-time examples, backlog-drain calculations, cache stale-refill races, migration rollback boundaries, fan-out quantile intuition and operation-specific partition behavior. Notification/rate-limiter production HLDs each include scope, capacity, data/API/storage, flow, failure/recovery and trade-offs; the existing local implementations remain unchanged.

Additional category counts: nine technical concepts, five JVM/backend concepts, nine DSA solutions, one notification LLD, one rate-limiter machine-coding exercise, one parsing/indexing debugging answer and eight leadership/project templates.

Exclusive primary-provenance totals: 12 candidate-report-derived, five signed-in/tagged coding, four official-sample-derived and 15 synthesis-only. Mixed variants are disclosed. There are zero user-supplied coding problem statements.

## Pass 1: evidence and provenance

- Role requirements are separated from candidate reports and proposed engineering decisions.
- The ratings/reviews report's interview date and publication date are separate.
- Anonymous reports and adjacent Senior/L4 levels are not treated as exact Search Team evidence.
- Premium/signed-in metadata does not establish round, role or authority.
- No copied premium solution text, resume, contact data or employer-internal architecture is included.
- No comprehensive internet coverage or predicted exact round format is claimed.

The expansion reuses already inspected sources and files: the prior guide, final preparation draft, evidence ledger, parser/notification answer themes and practice/tests were read. The earlier resume read informed priority choices, but no resume contents/contact details were copied into this repo. Public JD, official HTML/PDF, public candidate reports and signed-in Hello Interview/LeetCode material are described in `sources.md`.

No new browsing/Premium session is claimed. Glassdoor and TechPrep bodies remained unavailable; weak Scale Engineer guidance is not promoted into exact-role evidence. The exact Search Team first-round format and allowed coding language remain unknown.

## Pass 2: technical correctness

- Search authority, advisory inventory and strict authorization are separate boundaries.
- Source-defined versions, conditional sink writes, retained tombstones and async-vector version matching address replay/backfill races.
- Kafka transactions do not claim to cover arbitrary external sinks.
- New/old index generations stay current during rollback; snapshot/cursor and retention obligations are explicit.
- Hybrid ranking and facet semantics are defined rather than mixing incompatible raw scores or incomplete candidate counts.
- Little's Law calculations explicitly use assumed mean residence/service time, not p99 as measured mean.
- Review content revision differs from state version; late moderation cannot publish edited/deleted content.
- Aggregates atomically replace latest review contributions, including removals, rather than incrementing on every delivered event.
- Relational uniqueness is not silently broken by naive time partitioning.
- Outbox, idempotency, provider failure, cache/takedown policy and eligibility transaction boundaries are explicit.
- RPO/RTO and staffing are assumptions, not verified capabilities or commitments.

- JVM concepts preserve Java-specific behavior; Python examples do not claim Java/Kotlin expertise.
- Decode complexity includes materialized output/nesting work; Dutch-flag validation precedes mutation.
- Tree codec null markers preserve shape and reject missing/extra tokens; iterative traversal supports deep trees.
- Rate-limiter refill/check/consume is atomic locally; key cleanup cannot reset active depleted quotas.
- Notification claims do not hold a service lock across provider calls; unknown outcomes do not blindly retry.
- Local locks/in-memory models are not represented as distributed transactions, durability or production implementations.
- Parsing surfaces line issues and propagates I/O failures; tombstones retain version protection.
- Leadership responses use explicit fact-safe STAR templates rather than invented achievements.

## Pass 3: interview usability

The timing map totals 60 minutes. Longform sections are a reference; the candidate should discuss essentials and let the interviewer choose depth.

Core decisions are stated before production extensions. Tables make assumptions/failures easy to defend. Closings and follow-up answers support spoken practice.

LLD follows 12 steps; machine coding nine; DSA five; concepts seven; debugging six; behavioral/project templates STAR. Each selected question has its own file and code links/commands where applicable. The eight-hour plan distinguishes core priorities from backup and does not require all four full mock variants.

## Validation

`python3 validate_playbook.py` checks two HLDs with sections 1-15, 34 additional answer files/category frameworks, the source/question matrix, local Markdown links/anchors, balanced fences, Python syntax and seventeen SVG/PNG pairs. It also checks that all thirteen selected design answers embed their corresponding detailed diagram and that production extensions preserve the local-code boundary.

Numerical checks cover raw lexical/vector storage, replicated retention, annual review payload, backlog-drain capacity and the 480-minute plan.

Four demos match documented outputs exactly. **29 tests** cover the nine algorithms, malformed/I/O parsing, replay/delete/recreation/concurrent versions, token-bucket limits/refill/pruning/clock errors and notification idempotency/unknown outcomes/attempt caps/in-flight concurrency. Small exhaustive color inputs and deep-tree cases provide focused additional coverage.

Round 3 later added a fifth demo (`search-hld`) and nine tests, so the suite now runs five demos and 38 tests; see the [round-3 validation results](round-03-search-hld/review.md#results-22-december-2026).

Diagrams are rendered and visually reviewed. Structural validation does not establish architectural or production correctness. SQL snippets are illustrative schemas, not a deployed/tested database implementation; no build, load, chaos, recovery or production benchmark is claimed.

Repository privacy, pushed commit and remote artifact paths are verified after publishing. Local temporary rendering dependencies are not committed.

A ZIP of the documentation, editable/rendered diagrams and runnable practice is generated outside the Git working tree; it excludes `.git`, bytecode and caches. Archive entries are checked against the source payload. No load/chaos/failover benchmark, JVM compilation or actual external provider test is claimed.
