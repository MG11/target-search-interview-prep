# Flexible Round 3 study plan

This plan sets **study priority**, not evidence chronology. What was reported,
and when, is kept apart in the
[evidence chronology](individual-solutions/README.md#evidence-chronology). The
interview's date, time, duration and format are unknown, so nothing here
assumes "tomorrow". Pick the plan that fits the time you actually have. Keep
all eight answers in the package even if you can rehearse only the core.

## Priority and rationale

The order matches the [priority checklist](README.md#priority-checklist). Each
rank is a judgement about expected value for a round that your recruiter
described as "mostly high level design around search"
([R3-S01](sources.md#user-supplied-and-role-evidence)). None of it predicts the
prompt.

| Rank | Answer | Why it sits here |
|---|---|---|
| 1 | [H01 Hybrid product search](individual-solutions/H01-hybrid-product-search.md) | The anchor design. Hybrid IR is in the job description, and every other answer plugs into this pipeline |
| 2 | [H02 Filtered vector retrieval](individual-solutions/H02-filtered-vector-retrieval.md) | The most likely deep follow-up once you put vectors into H01. It tests quantitative reasoning more than any other topic |
| 3 | [H03 Near-real-time indexing](individual-solutions/H03-near-real-time-indexing.md) | The job description names Kafka Streams and incremental correctness. Adjacent round-3 reports asked about Kafka scenarios and consumer lag (R3-S05, R3-S07) |
| 4 | [H04 Distributed serving](individual-solutions/H04-distributed-serving.md) | The job description names multi-system serving under tight deadlines, partial degradation and P0 leadership. R3-S06 drilled caching and resilience |
| 5 | [H05 Zero-downtime migration](individual-solutions/H05-zero-downtime-migration.md) | "Minimal downtime" is in the job description, and migration is a Lead-level operations question |
| 6 | [H06 Ranking feature store](individual-solutions/H06-ranking-feature-store.md) | Ranking under a deadline matters, but it's one step removed from core retrieval and serving |
| 7 | [H07 Autocomplete and trending](individual-solutions/H07-autocomplete-trending.md) | A common search-adjacent design; heavy-hitter mechanics showed up in R3-S05's own project, not as an assigned question |
| 8 | [H08 Relevance evaluation](individual-solutions/H08-relevance-evaluation.md) | Usually arrives as "how do you know it's better?" inside another design. Every other answer needs its one-minute version |

**Fundamentals order:** C1, C2, C4 and C3 first, because H01 and H02 depend on
them. Then C5, C7 and C6 for filters and indexing; C8 and C9 for serving; and
C10 for evaluation. Each one is a short seven-part answer in
[concepts.md](concepts.md).

**Prerequisites:** each answer has a `## Prerequisites` section, linked from its
checklist item. It holds a table of the concepts, refreshers and earlier answers
it relies on, plus a three-question self-check. The table is background, not a
reading list to finish first. Answer the self-check aloud at the start of the
study pass. Open a linked page only for a question you miss, and when time is
short read just its step 7, "Interview answer".

## Two kinds of session

- **Study pass, 60 minutes for one answer:**
  - 10 minutes: answer the prerequisites self-check aloud (about 3 minutes),
    then read the route table and sections 1–4 aloud.
  - 25 minutes: redraw both diagrams from memory, then compare them with the
    PNGs.
  - 15 minutes: answer the follow-up list aloud without looking.
  - 10 minutes: record the two-minute close and play it back.
- **Mock pass, 90 minutes:** one timed route from
  [mock-interview.md](mock-interview.md), scored with its rubric, then a
  30-minute repair of the weakest box.

Reading time isn't retained ability. A topic counts as done only when its "Ready
when" items in the checklist are true without notes.

## Three-hour triage

| Minutes | Work | Output |
|---|---|---|
| 50 | H01 study pass, shortened: skip the playback | The query path drawn in 5 minutes; three queries routed differently; 30.72 GB vector math |
| 35 | H02 core | 100 / 0.03 ≈ 3,334; the 100 → 400 → 1,600 → 3,200 ladder under the 4,000 cap; an honest underfill response |
| 35 | H03 core | The crash-before-commit replay told aloud; per-authority versions; where tombstones live |
| 30 | H04 core | The 200 ms split; 1 − 0.99^8 ≈ 7.7%; mandatory vs. optional; the first 15 minutes of a P0 |
| 20 | H05 and H08 one-minute versions | Cutover unit and rollback target; NDCG@3 by hand; three launch guardrails |
| 10 | [final-day.md](final-day.md) | Read once aloud |

Total **180 minutes**, plus breaks. That isn't enough for a full mock, so take
H06 and H07 from their two-minute closes only.

## One-day plan

| Block | Minutes | Work |
|---|---|---|
| 1 | 60 | H01 study pass |
| 2 | 60 | H02 study pass |
| 3 | 60 | H03 study pass |
| 4 | 60 | H04 study pass, including the P0 drill aloud |
| 5 | 90 | Primary mock route (H01), scored, then repair |
| 6 | 45 | H05 and H08: cutover unit, delete race, NDCG@3, sample size, guardrails |
| 7 | 45 | H06 and H07 at summary depth: the availability-time leak rule, the fallback ladder, the privacy floor, Count-Min sizing |
| 8 | 30 | C1–C10: say each step-7 "Interview answer" aloud |
| 9 | 15 | Final-day sheet |

Total **465 minutes**, about 7 h 45 min, plus breaks.

## Three-day plan

| Day | Minutes | Work |
|---|---|---|
| 1, retrieval | 60 | H01 study pass |
|  | 60 | H02 study pass |
|  | 30 | C1–C5 |
|  | 90 | Primary mock route, then repair |
| 2, indexing and serving | 60 | H03 study pass |
|  | 60 | H04 study pass |
|  | 30 | C6–C9 |
|  | 90 | Mock branch B or C, whichever H file felt weaker, then repair |
| 3, operations and quality | 60 | H05 study pass |
|  | 45 | H08 study pass, without the playback |
|  | 60 | H06 and H07, 30 minutes each at summary depth, plus C10 |
|  | 90 | Mock branch for your weakest score so far, then repair |
|  | 15 | Final-day sheet |

Day totals are 240, 240 and 270 minutes, **750 minutes** in all, plus breaks.
With more time, rotate one 90-minute mock pass per remaining branch and revisit
each weak topic a day later.

## Final 24 hours

Count these from the real interview time.

- **No new breadth.** Rehearse:
  - the H01 opening and close, 5 minutes;
  - four races, one minute each: H02 underfill, H03 crash before the offset
    commit, H05 alias flipped before the encoder, and H06 late backfill leakage;
  - the first 15 minutes of an H04 P0.
- **Run the numbers once.** If it helps, run `python3 -m practice.demo search-hld`
  from the repository root to see the fusion, expansion and metric numbers.
- **Prepare your opening questions:** query mix, catalog size, who owns
  eligibility, freshness targets and the JVM stack in use.
- **Practise on both media.** The drawing tool is unknown, so practise on paper
  and on a digital canvas.
- **Final 45 minutes:**
  - opening and clarifying questions, 10;
  - the H01 path and its numbers, 10;
  - H03 and H04 correctness and degradation, 10;
  - P0 and ownership, 10;
  - environment check, 5.

Protect your sleep. Answer independently in the interview: this material is
for preparation only, never for use during the round.

## Progress tracker

| Answer | Study pass | Mock pass | Score out of 24 | Red flags | Re-run on |
|---|---|---|---|---|---|
| H01 |  |  |  |  |  |
| H02 |  |  |  |  |  |
| H03 |  |  |  |  |  |
| H04 |  |  |  |  |  |
| H05 |  |  |  |  |  |
| H06 |  |  |  |  |  |
| H07 |  |  |  |  |  |
| H08 |  |  |  |  |  |

Prompts outside these eight are listed in
[coverage](coverage.md#deferred-and-out-of-scope) with the reason each was
deferred.
