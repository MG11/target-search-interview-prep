# Round 3 review and validation record

Three review passes over the Round 3 package, all on 21 December 2026. The
validation status at the end records the commands run before publishing.

## Pass 1: coverage and evidence (21 December 2026)

- **Scope.** Eight standalone practice HLDs, H01–H08, cover the eight topics
  the coordinator assigned, in the same priority order as the
  [checklist](README.md#priority-checklist). Each one is a full answer, not an
  outline or a link to another file.
- **Requirement mapping.** Every sub-requirement of each topic maps to a section
  of its answer in the [coverage matrix](coverage.md#requirement-to-answer-matrix).
  This includes:
  - H01's "why not vectors alone" and "when to add a vector DB";
  - H02's HNSW vs. ScaNN benchmark at equal filtered recall;
  - H03's crash after the sink write and before the offset commit;
  - H04's P0 drill;
  - H05's corruption and region loss;
  - H06's point-in-time training;
  - H07's abuse and privacy;
  - H08's split between quality and latency or availability.
- **Evidence.** No exact Target Lead Search round-3 prompt has been verified,
  so all eight answers are labelled **Practice only**. The recruiter's guidance
  ("mostly high level design around search") is the only round-specific
  evidence ([R3-S01](sources.md#user-supplied-and-role-evidence)).
- **Adjacent reports.** The adjacent round-3 reports are Senior or L5, not Lead
  Search, and carry publication dates only. Their themes are dispositioned in
  [coverage](coverage.md#source-dispositions) as 7 grouped follow-ups and
  3 deferred prompts. Nothing is dropped silently.
  - The order-API and Drive-like designs are deferred as out of scope.
  - The project-heavy pattern gets its own
    [mock branch](mock-interview.md#branch-h-project-heavy-round).
- **Official documentation.** The Elastic filtered-kNN pages back H02, and the
  Feast point-in-time page backs H06. Both are cited only as documented
  behavior of those products, not as guarantees for every engine.
- **Inaccessible sources.** The Microsoft Research page timed out, so it's
  listed as inaccessible and isn't used as evidence.
- **Ordering.** Study priority (H01 → H08) is kept separate from evidence
  chronology. Source lists are newest first within each date basis, and
  publication dates are never presented as dates asked.
- **Privacy.** No resume, contact details, private profile or invented
  candidate story is included. Project-heavy practice links the existing
  [B01 prompt](../questions/B01-project.md) and the
  [leadership track](../rounds/leadership.md) instead.

## Pass 2: technical correctness (21 December 2026)

Recomputed every capacity table in Python and cross-checked the numbers that
appear in more than one file. The following corrections were made:

- **H02.**
  - A 95% chance of a full 24-item page needs about 1,100 candidates
    (n = 1,090), not 1,200.
  - The bounded-work row is stated as at most four rounds, each with
    k′ ≤ 4,000, for at most 5,300 candidates examined.
  - The API budget is named `maxKPerRound`.
  - The Clopper–Pearson interval for 3 of 100 is 0.6% to 8.5%.
- **H04.**
  - JVM, gRPC and Elasticsearch behavior is labelled as supplemental general
    knowledge.
  - The binomial per-shard k′ now carries a caveat: routing by `parent_id`
    co-locates variants, so either collapse to parents within each shard or
    size k′ from the logged p99.99 per-shard count.
  - The hedge fires at t = 50 ms, past the observed p95 of about 25 ms.
- **H05.** The rollback and abort transitions in the state machine are
  corrected, so rollback is possible from SHADOW, CANARY or SERVING_100.
- **H06.**
  - Added the feature breakdown and the freshness and TTL table.
  - Attributed hot-item pre-aggregation to the event collectors.
  - The normal ranking sequence is typical 8 ms, p99 about 12 ms.
  - When the snapshot TTL expires, the ranker stops scoring and search falls
    back to `fused_order`.
- **H08.** The scorecard's triggered visitors are about 4.0M per arm
  (20% of 50M × 40%), replacing an inconsistent 3.1M.
- **Concepts.**
  - C2's BM25 table uses IDF 2.996 for "sofa".
  - C3 links H01's vector-DB revisit threshold.
  - C6's backfill steps match H05.
  - C9's dependency classes, shedding order, outlier ejection, partial-response
    caching and missing-shard `503` match H04.
- **Coverage.** Five citations now point at the sections that actually hold
  the material.
- **Mock interview.** Checked all branch probes against the answers'
  follow-ups and sections, and corrected the wording of 22. For example:
  - Redis down means item features only, behind a breaker (H06).
  - The experiment runs 14 days from the power calculation (H08).
  - A logical bug rolls back to G1 and builds G3; a corrupt segment recovers
    from a healthy copy (H05).
- **Final-day sheet.** The crash example commits 1,001 after offset 1,000,
  the backfill race is the v5 write after a v6 delete, and the H06 per-pod
  memory figure has its full breakdown.
- **Boundaries held throughout.**
  - Kafka exactly-once isn't claimed for the external index.
  - Versions are compared only within one authority.
  - Tombstones outlive the replay window.
  - Hard filters are never relaxed to fill a page.
  - Identifiers never depend on ANN.
  - The query encoder, index generation and ranker cut over as one manifest.
  - Training values must be available at or before the impression.
  - SRM invalidates a scorecard.
- **Diagrams.**
  - Fixed near-horizontal arrows between boxes of different heights.
  - Reviewed at least one rendered PNG per answer: the H01, H03, H05, H06 and
    H08 sets, H02's sequence, and the H04 and H07 architectures. Not all 16
    were visually inspected one by one.
  - The renderer's `--check` regenerates every SVG and confirms the files are
    reproducible.

## Pass 3: interview usability (21 December 2026)

- **Structure.** Each answer has the 15 numbered sections, a 60-minute route,
  a worked example or race, failure and recovery, security, observability and
  testing, rollout and rollback, cost, answered follow-ups and a two-minute
  spoken close.
- **Diagrams.** Each answer embeds its two left-to-right PNGs, links the
  editable SVGs, and has a text companion for revision.
- **Mock.** The [mock](mock-interview.md) runs H01 as the primary route.
  - Branches A–G inject H02–H08 probes at fixed minutes.
  - Branch H covers a project-heavy round.
  - It also has fallbacks for an unexpected prompt, a 24-point practice
    rubric, Lead signals, red flags and a debrief template.
- **Study plans.** The [study plan](study-plan.md) has 3-hour, one-day and
  three-day plans whose blocks sum to 180, 465 and 750 minutes, plus a final
  24 hours.
- **Final day.** The [final-day sheet](final-day.md) fits on one page.
- **Concepts.** [Concepts C1–C10](concepts.md) give short seven-step answers
  that end in a spoken "Interview answer", and link to the deeper root answers.
- **Standalone answers.** No answer depends on another file to be complete.
  Cross-links point to deeper material only.

## Validation status

Run from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 validate_playbook.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v practice.test_practice
PYTHONDONTWRITEBYTECODE=1 python3 round-03-search-hld/diagrams/render_diagrams.py --check
git diff --check
```

The validator's Round 3 checks cover:
- required files;
- the 15 sections, route, provenance, follow-ups and close in each answer;
- diagram embeds and links;
- 16 SVG and PNG pairs, with PNG sizes, and the renderer's own up-to-date check;
- the checklist order, the start-page heading order and the root and rounds
  navigation links;
- C1–C10 headings, each with steps 1–7;
- a `## Prerequisites` section directly before each answer's route. Each one
  links at least one concept, links only lower-numbered answers and ends with a
  three-question self-check. Each checklist item links to its answer's section;
- the worked numbers 3,334, 5,300, 7.7% and 543,660 bytes;
- the exact `search-hld` demo output, in the validator and in the practice README.

The tests cover the local [practice module](../practice/search_hld.py): RRF
fusion, bounded filtered expansion, per-authority version gating, as-of feature
lookup, Count-Min and Space-Saving, and NDCG, MRR and recall. These are local
teaching models only. No JVM build, live Kafka, search engine, Redis, load test
or regional failover was run.

### Results (22 December 2026)

All four commands passed on this branch:
- `validate_playbook.py`: the 36 earlier answer files, the 17 earlier diagram
  pairs, every Round 3 check above, five demos with exact output and 38 tests.
- `unittest`: 38 tests passed, 9 of them for the Round 3 practice module.
- `render_diagrams.py --check`: "diagrams OK".
- `git diff --check`: no whitespace errors.

Each Round 3 check was also mutation-tested on a temporary copy. The validator
rejected a renumbered checklist item, a missing section 15, a route that no
longer summed to 60 minutes, a missing concept step 7, a stale text diagram, a
broken SVG link and a changed demo line. The mutation script wasn't committed.

A consistency cross-check found one mismatch: H01 section 14 gave a 15-minute
cursor TTL, while H01's capacity table and H05 use 10 minutes. Section 14 now
says 10 minutes.

### Prerequisites added (23 December 2026)

Each answer now has a `## Prerequisites` section: a table of the concepts,
root-question refreshers and earlier answers it relies on, an optional hands-on
demo line and a three-question self-check. Each checklist item links to its
answer's section, and the study plan opens every study pass with the self-check.

Before the sections were written, each link target and each self-check answer
was checked against the page it links to. The two official-doc rows are the same
Elastic and Feast pages listed as R3-S14, R3-S15 and R3-S16 in
[sources.md](sources.md#official-and-public-engineering-context). They are
context only, not interview evidence.

All four commands above passed again. On temporary copies, the new checks
rejected each of these mutations:
- a link to a later answer;
- a self-check with only two questions;
- a section with no concept link;
- the section moved after the route;
- the section removed;
- checklist prerequisites out of order;
- a dropped checklist bullet;
- a broken `#prerequisites` anchor.
