# Round 3 evidence ledger

**What this ledger establishes:** your recruiter described Round 3 as mostly
search-focused high-level design. **What it does not establish:** any exact
Target Lead Search round-3 prompt, a standard round-3 format, duration, location
or timing. All eight answers are **practice only**, chosen from the role
requirements and search fundamentals. They are not predictions.

**Provenance of reading.** The coordinating session read the pages below in
GitHub Copilot Browser on **21 December 2026**, unless a row says otherwise.
This branch received factual summaries of those pages and did not re-read them.
Detailed claims from third-party articles are therefore not reproduced here;
the answers rely on their own reasoning and label any engine-specific behavior.

**Sorting basis.** Each group is listed newest first by reported interview date
or date asked. No round-3 source here gives either date. Groups with only
publication dates are sorted newest first by publication date. Undated items come
last. Study priority is a separate ordering; see the
[priority checklist](README.md#priority-checklist).

**Date types are never substituted.** "Publication" is when the page was
published. "Asked" is the reported interview date or date asked. "Retrieved" is
when a session read the page.

**Classifications** follow the playbook taxonomy. Technical references such as
vendor documentation and third-party articles are classified ENGINEERING
SYNTHESIS (technical reference). They are inputs to original reasoning, never
evidence that a question was asked. Root-ledger IDs (S01-S12) appear in
[the root ledger](../sources.md) and keep their original meaning.

## User-supplied and role evidence

| ID | Source | Classification | Visible material | Publication / asked / retrieved | Supports | Confidence | Used by |
|---|---|---|---|---|---|---|---|
| R3-S01 | Recruiter guidance, relayed by you in conversation | USER-SUPPLIED EXPORT | "Round three ... will be mostly high level design around search"; round two completed | Not published / round 3 scheduled, date unknown / relayed 21 Dec 2026 | Round 3 is search-focused HLD | High that the guidance was given; prompt unknown | All |
| R3-S02 | Job description summary supplied by you; official posting is [root S01](../sources.md#direct-support-for-these-two-designs) | USER-SUPPLIED EXPORT with OFFICIAL COMPANY INFORMATION cross-reference | JVM Java/Kotlin, Kafka Streams, incremental correctness with minimal downtime, multi-system serving under tight deadlines and partial degradation, P0 leadership, hybrid IR, Redis/Elasticsearch/Solr | Posting date unspecified (root S01) / not applicable / supplied 21 Dec 2026 | Topic selection and Lead-level expectations | High for role requirements | All |

## Adjacent round-3 reports: publication dates only

These are anonymous Target reports with a "round 3" label. **None is a Lead
Search report.** Interview dates are unknown, so they are sorted newest first by
**publication** date. Questions outside the eight practice topics are deferred
with reasons in [coverage](coverage.md#source-dispositions).

| ID | Source | Classification | Visible material | Publication / asked / retrieved | Reported role, level, location, round | Confidence | Used by |
|---|---|---|---|---|---|---|---|
| R3-S03 | [LeetCode Discuss post 7768723](https://leetcode.com/discuss/post/7768723) | PUBLIC CANDIDATE REPORT | Round-3 high-level design of a Google Drive–like system | 3 Apr 2026 / unknown / 21 Dec 2026 | Senior; location not recorded; R3 | Medium for that report; adjacent only | Framework timing; deferred prompt |
| R3-S04 | [interviewexperiences.in Senior Software Engineer report](https://interviewexperiences.in/experience/target/target-senior-software-engineer), the same page as [root S07](../sources.md#additional-research-that-does-not-establish-lead-search-round-one) | PUBLIC CANDIDATE REPORT | Round-3 order-API design | 2 May 2025 / unknown / 7 Dec 2026 (earlier session) | Senior; location not stated; R3 | Medium; adjacent only | Deferred prompt; API-contract habit |
| R3-S05 | [LeetCode Discuss post 6420594](https://leetcode.com/discuss/post/6420594/target-l5-bengaluru-offer-feb-13-by-anon-0au8/) | PUBLIC CANDIDATE REPORT | Round 3 covered project architecture, Kafka scenarios and hobby projects; the candidate's own project resembled Top-K heavy hitters. That was **not** an assigned question | 14 Feb 2025 / unknown / 21 Dec 2026 | L5; Bengaluru; R3 | Medium; adjacent only | H03 Kafka scenarios, H07 heavy-hitter mechanics, project-heavy fallback |
| R3-S06 | [LeetCode Discuss post 5176997](https://leetcode.com/discuss/post/5176997/target-l5-offer-bengaluru-by-anonymous_u-4jxx/), the same page as [root S12](../sources.md#additional-research-that-does-not-establish-lead-search-round-one) | PUBLIC CANDIDATE REPORT | Round 3 covered the candidate's project plus an AdSense-like caching and resilience discussion | 19 May 2024 / unknown / 21 Dec 2026 | Senior; Bengaluru; R3 | Medium; adjacent only | H04 cache-loss and resilience follow-ups; project-heavy fallback |

## Undated or approximately dated reports

| ID | Source | Classification | Visible material | Publication / asked / retrieved | Reported role, round | Confidence | Used by |
|---|---|---|---|---|---|---|---|
| R3-S07 | [Reddit r/LeetcodeDesi experiences post](https://www.reddit.com/r/LeetcodeDesi/comments/1y6soj4/sharing_all_my_interview_experiences_that_i_went/) | PUBLIC CANDIDATE REPORT | Round 3 asked why consumer lag rises under increased event throughput | Only a rough relative publication date was visible / unknown / 7 Dec 2026 (earlier session) | SDE2; R3 | Low: approximate date, different level | H03 lag and backpressure follow-up |

## Directories searched with no exact match

| ID | Source | Classification | Visible material | Publication / asked / retrieved | Result | Confidence | Used by |
|---|---|---|---|---|---|---|---|
| R3-S08 | [Hello Interview Target community questions](https://www.hellointerview.com/community/questions?company=Target&sort=recentAndPopular&page=1), also [root S09](../sources.md#additional-research-that-does-not-establish-lead-search-round-one) | SECONDARY INTERVIEW SUMMARY | Six Target entries, including AI/MCP topics | Per-entry dates not re-recorded here / not applicable / 21 Dec 2026 | No exact Lead Search round-3 prompt | Low for round 3 | Coverage only |
| R3-S09 | [LeetCode Target company list](https://leetcode.com/company/target/?favoriteSlug=target-all), also [root S10](../sources.md#additional-research-that-does-not-establish-lead-search-round-one) | PREMIUM INTERVIEW-PREPARATION SOURCE (authorized session; metadata only) | The accessible list showed two coding tasks on 21 Dec 2026. Root S10 records an earlier, different observation; the two are not reconciled | Not provided / not provided / 21 Dec 2026 | No round-3 or system-design entry; no gated answers used | Low for round 3 | Coverage only |

## Official and public engineering context

Context helps you speak credibly about retail search. **It is not interview
evidence and not a statement about Target's current internal architecture.**
Sorted newest first by publication date; undated documentation follows.

| ID | Source | Classification | What it is used for | Publication / retrieved | Confidence and limits | Used by |
|---|---|---|---|---|---|---|
| R3-S10 | [Every filter is a set intersection](https://codeyogico.github.io/posts/every-filter-is-a-set-intersection/) | ENGINEERING SYNTHESIS (third-party technical article) | Framing filters as set intersections over posting lists and bitmaps | 29 Jun 2026 / 21 Dec 2026 | Context only; specific claims not reproduced | H01, H02 |
| R3-S11 | [You already have a vector database](https://codeyogico.github.io/posts/you-already-have-a-vector-database/) | ENGINEERING SYNTHESIS (third-party technical article) | Framing the "existing stack vs. a separate vector DB" decision | 12 Jun 2026 / 21 Dec 2026 | Context only; the decision criteria in H01 are original | H01 |
| R3-S12 | [ScaNN vs. HNSW for e-commerce](https://codeyogico.github.io/posts/scann-vs-hnsw-ecommerce/) | ENGINEERING SYNTHESIS (third-party technical article) | Motivating a fair filtered-ANN benchmark | 6 Jun 2026 / 21 Dec 2026 | Context only; no benchmark numbers adopted; run your own | H02 |
| R3-S13 | [From query to cart: inside Target's search bar overhaul with AlloyDB AI](https://cloud.google.com/blog/topics/retail/from-query-to-cart-inside-targets-search-bar-overhaul-with-alloydb-ai) | OFFICIAL COMPANY INFORMATION (co-authored by Target on the Google Cloud blog) | Public context on hybrid retrieval, filters, ranking, AlloyDB AI with ScaNN, and regional reliability | 4 Sep 2025 / 21 Dec 2026 | High for what was published then; not current architecture; not an interview question | H01, H02, H04, H05 |
| R3-S14 | [Elastic: filtered kNN search](https://www.elastic.co/docs/solutions/search/vector/knn/filtered-knn-search) | ENGINEERING SYNTHESIS (official vendor documentation) | Restrictive filters can require more graph exploration. In Elastic's documented example, a filter inside the kNN clause is pre-filtering, while an enclosing bool filter is post-filtering | Not given / 21 Dec 2026 | High for that engine's documented behavior; **not an all-engine guarantee** | H02 |
| R3-S15 | [Elastic: kNN search overview](https://www.elastic.co/docs/solutions/search/vector/knn) | ENGINEERING SYNTHESIS (official vendor documentation) | Lucene can choose exact (direct) scoring over the eligible documents per segment when that is cheaper | Not given / 21 Dec 2026 | High for that engine; version-specific; not universal | H02 |
| R3-S16 | [Feast: point-in-time joins](https://docs.feast.dev/getting-started/concepts/point-in-time-joins) | ENGINEERING SYNTHESIS (official open-source documentation) | Feature TTL is anchored to the historical entity timestamp, not to today's training run. A late backfill with an earlier event time can leak future information into training | Not given / 21 Dec 2026 | High for Feast's documented join; H06 adds an availability-time requirement that a default as-of join may not enforce | H06 |

## Inaccessible or unused references

| ID | Reference | Classification | Status | Used by |
|---|---|---|---|---|
| R3-S17 | Supplementary Microsoft Research page on online experimentation; the URL was not supplied to this branch | INACCESSIBLE REFERENCE | Timed out for the coordinating session on 21 Dec 2026; nothing from it is used | None |

## Answer mapping and uncertainty

| Answer | Evidence actually used | What remains unknown |
|---|---|---|
| [H01](individual-solutions/H01-hybrid-product-search.md) | R3-S01, R3-S02; context R3-S10, R3-S11, R3-S13 | Whether hybrid search, the exact identifier formats or the facet rules will come up |
| [H02](individual-solutions/H02-filtered-vector-retrieval.md) | R3-S01, R3-S02; context R3-S10, R3-S12, R3-S13; engine docs R3-S14, R3-S15 | Engine, version and real selectivity distributions; the scenario's INR prices are illustrative |
| [H03](individual-solutions/H03-near-real-time-indexing.md) | R3-S01, R3-S02; adjacent R3-S05 (Kafka scenarios), R3-S07 (lag) | Actual authorities, event shapes and version semantics |
| [H04](individual-solutions/H04-distributed-serving.md) | R3-S01, R3-S02; adjacent R3-S06 (caching and resilience); context R3-S13 (regional reliability) | Dependency list and real deadline budgets |
| [H05](individual-solutions/H05-zero-downtime-migration.md) | R3-S01, R3-S02; context R3-S13 | Engine and model in use; migration cadence |
| [H06](individual-solutions/H06-ranking-feature-store.md) | R3-S01, R3-S02; docs R3-S16 | Whether ranking ML ownership sits with this team |
| [H07](individual-solutions/H07-autocomplete-trending.md) | R3-S01, R3-S02; adjacent R3-S05 (heavy-hitter mechanics only; not an assigned question) | Whether typeahead is in the search team's scope |
| [H08](individual-solutions/H08-relevance-evaluation.md) | R3-S01, R3-S02; R3-S17 was **not** used | Experimentation platform ownership and metrics |

Engineering synthesis, used throughout and labelled in each answer, includes all
capacity numbers, SLOs, store counts, selectivity percentages, prices, schemas,
service boundaries and technology choices.
