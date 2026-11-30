# Coverage, correctness and interview-usability review

## Scope and coverage

Two standalone HLD answers: product search (role-based practice) and ratings/reviews (reported Lead prompt, original solution).

Both cover sections 1-15, timing, clarifying questions, requirements/SLOs, worked capacity estimates, models/invariants, APIs, schemas/indexes, architecture, components, critical sequences, scaling, caching/queues, failures, recovery/consistency and alternatives.

They also include security/privacy, observability, operational tests, canary/rollback, cost drivers, interviewer checkpoints/follow-ups and a two-minute spoken closing. Ratings/reviews includes an assumption-based staffing/delivery plan because the reported interviewer asked for one.

Four left-to-right PNGs accompany four editable SVGs: an architecture and sequence diagram for each design. No Mermaid.

## Pass 1: evidence and provenance

- Role requirements are separated from candidate reports and proposed engineering decisions.
- The ratings/reviews report's interview date and publication date are separate.
- Anonymous reports and adjacent Senior/L4 levels are not treated as exact Search Team evidence.
- Premium/signed-in metadata does not establish round, role or authority.
- No copied premium solution text, resume, contact data or employer-internal architecture is included.
- No comprehensive internet coverage or predicted exact round format is claimed.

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

## Pass 3: interview usability

The timing map totals 60 minutes. Longform sections are a reference; the candidate should discuss essentials and let the interviewer choose depth.

Core decisions are stated before production extensions. Tables make assumptions/failures easy to defend. Closings and follow-up answers support spoken practice.

## Validation

Structural checks count exactly two answer documents and sections 1-15 in each, resolve local Markdown links, verify balanced fences, parse SVGs and confirm generated PNG dimensions/signatures.

Numerical checks cover raw lexical/vector storage, replicated retention, annual review payload, mean concurrency and histogram replacement examples.

Diagrams are rendered and visually reviewed. SQL snippets are illustrative schemas, not a deployed/tested database implementation; no build, load, chaos, recovery or production benchmark is claimed.

Repository privacy, pushed commit and remote artifact paths are verified after publishing. Local temporary rendering dependencies are not committed.
