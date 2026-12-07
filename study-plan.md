# Study order and offline interview scripts

**Current priority: [round 2 — System design / HLD](rounds/round-2-system-design.md).** You confirmed this format on 7 December 2026. Use that pack's four-hour/two-hour plan rather than the mixed coding/JVM schedule below.

The following is the **earlier broad-preparation plan**, originally based on an assumed 1 December interview. Its date is historical, not your upcoming interview date. Mock formats remain useful in their matching [preparation tracks](rounds/README.md), but do not establish your round sequence or exact HLD prompt/duration.

## What to do first

1. B01/B08/B07: prepare a real project, introduction and defensible metrics.
2. T03/T04/T05 and J01/J02: rehearse streaming correctness and honest JVM depth.
3. T01/T02/T07/T08/T06: explain search, migration, latency and cache boundaries.
4. Rehearse [ratings/reviews](02-ratings-reviews.md), including delivery estimate; then [product search](01-product-search.md).
5. C01/C02/C09, followed by C03/C07/C08/C04 if time.
6. D01/L01/M01 plus B02/B03; retain other topics as reference.

The 34 additions are not 34 equally likely questions. Do not neglect projects/JVM to solve every tagged problem.

## Eight-hour focused plan, plus breaks

| Minutes | Activity | Required output |
|---|---|---|
| 90 | Real indexing/search projects and introduction | Two five-minute stories, before/after flow, invariant, alternative, rollout and measurements |
| 75 | Ratings/reviews HLD | One interactive design including team/scope estimate |
| 75 | Product search HLD and T01/T02/T07/T08 | One design, latency budget, delete/replay and rollback explanation |
| 60 | T03-T05 and J01/J02, J03/J04 as backup | Speak semantics honestly; distinguish concepts studied from experience |
| 60 | C01/C02/C09 and one weak pattern | Write code, dry-run, edge tests and complexity without reading |
| 45 | D01 and L01/M01 | Minimum fixes plus a working interface/state explanation |
| 30 | B02-B07 | Real incident/disagreement plus three brief story outlines |
| 45 | Selected mock repair | Run an abbreviated branch below, then repair the weakest two points |

Total 480 minutes. A full 60-minute mock replaces another block or uses additional time; do not pretend all four full mocks fit this schedule.

If only three hours remain: projects 45, one HLD 45, Kafka/JVM 40, BFS/stack 30, incident/disagreement 20. Protect sleep; no new syllabus tomorrow morning.

## Mock A: HLD practice, usable for your round 2

Grounded in S02's Lead ratings/reviews prompt, reported in another candidate's first round. Reused here for your confirmed HLD format, not relabeled as round-2 evidence. Timing/branches are original.

| Minutes | Interviewer script | Strong checkpoint |
|---|---|---|
| 0-5 | “Design ratings/reviews for purchased products and owner feedback.” | Clarifies uniqueness, edits, eligibility and public visibility |
| 5-12 | “Assume moderate writes and heavy reads; estimate capacity.” | Explicit assumptions/calculations, not Target data |
| 12-25 | “Show entities, APIs, database and architecture.” | Relational authority, immutable revisions, outbox |
| 25-40 | “User edits while moderation runs; events duplicate.” | Revision-safe decision and atomic latest contribution |
| 40-50 | “Hot product/provider down/cache stale?” | Isolation, honest pending/freshness and takedown policy |
| 50-57 | “Estimate scope, team and delivery.” | Dependency-conditioned range, MVP and gates |
| 57-60 | “Summarize main risks.” | Concise decisions and trade-offs |

Alternative prompt: product search, clearly practice-only. Deepen deadlines, model rollout and delete/backfill races. Model answers are in both HLDs; do not expect candidate reports to prescribe them.

## Mock B: coding plus short LLD

Grounded in S06's Senior R1 pairing of BFS and notification LLD; not a Lead prediction.

0-5 clarify grid; 5-12 BFS invariant/examples; 12-25 implement C01 and tests; 25-30 complexity/weighted-spread variant; 30-38 notification scope/classes; 38-50 state/provider boundary; 50-57 unknown outcome/duplicate claim; 57-60 summary.

Follow-up branches: no source -> -1; multi-source BFS; provider acceptance versus delivery; unknown timeout cannot blindly retry. Use L01's lean implementation, not a distributed campaign platform.

## Mock C: project/JVM technical screen

Grounded in S07's project screen and adjacent JVM themes; agenda is synthesis.

0-5 introduction; 5-20 B01 project deep dive; 20-30 T07 migration/permission boundary; 30-40 T03/T04 Kafka correctness; 40-48 J01/J02 concurrency; 48-55 B02/B03 influence/incident; 55-60 questions/closing.

Require truthful personal scope. Technical follow-ups should ask “what did your actual system do?” before substituting a reference design.

## Mock D: repo code review and selected repair

Grounded in S11's Senior R1 format and S07's later parser theme. Our input/code is original, not the employer's repository.

0-8 clarify D01 contract; 8-20 identify failures and prioritize; 20-40 make minimal safe corrections locally; 40-50 run edge/I/O/version tests; 50-57 concurrency/cleanup/retention; 57-60 summarize required versus optional changes.

Do not execute the intentionally unsafe example. Practice from the corrected module or reproduce a benign logical bug in a disposable copy. Explain what a local lock does **not** guarantee across processes.

## Scoring rubric

Score each 0-4: framing, correctness, implementation/design clarity, failures/testing, ownership/communication. Maximum 20. These are practice scores, not hiring thresholds or offer probabilities.

4 = explicit correct decisions and defended trade-offs; 2 = plausible core with missing failure detail; 0 = unsafe/unexplained behavior. Any authorization leak, blind ambiguous external retry, committed-before-write data loss or invented personal claim needs repair regardless of total.

## Tomorrow morning: 45 minutes

Opening/projects 10; replay/delete/backfill 10; BFS/stack/heap 10; incident/disagreement 10; meeting link/environment and interviewer questions 5. Stop reading new topics.

Ask whether Python is allowed before coding. Target's official guidance expects independent answers from personal knowledge without external AI during the interview.
