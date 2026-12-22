# Additional questions: full bank, not an exact question prediction

> **Update (recorded 21 December 2026):** round 2 is complete. For round 3, start with the [round-3 priority checklist](../round-03-search-hld/README.md#priority-checklist). The note below is kept as round-2 history.

**Your upcoming round 2 is HLD.** Use the [round-2 pack](../rounds/round-2-system-design.md) to prioritize the two full designs and T01-T09, with notification/rate-limiter production HLDs as backup. Coding/JVM/LLD and leadership are separated in the [round index](../rounds/README.md); the historical priorities below are not a round-2 likelihood ranking.

**34 additional standalone answers**, plus the two existing HLDs. Study the priority order, not every file equally. Technical answers use the seven-part concept framework; coding uses Algorithm/Approach/Code/Complexity/Edge Cases; LLD has 12 steps; machine coding has nine; leadership uses fact-safe STAR.

For detailed design revision, use the [13-topic system-design guide](../system-design-guide.md). T01-T09 now include worked design walkthroughs and rendered diagrams; L01/M01 include full production HLD extensions explicitly separate from their local runnable examples.

Evidence below is from pages already inspected on 30 November 2026. No new browsing or Premium access is claimed for this expansion. “Reported” means one account or company-tag metadata, not a confirmed Lead Search first-round question. Missing original constraints are replaced by explicitly chosen practice contracts.

| ID | Question and answer | Evidence | Priority |
|---|---|---|---|
| T01 | [Inverted indexes, analyzers, mappings and BM25](T01-search-fundamentals.md) | Role-based synthesis, S01 | Must |
| T02 | [Hybrid search and safe model rollout](T02-hybrid-search.md) | Role-based synthesis, S01 | Must |
| T03 | [Kafka delivery, offsets and replay-safe indexing](T03-kafka-correctness.md) | Role-based synthesis, S01 | Must |
| T04 | [KStream/KTable, joins, windows and late data](T04-kafka-streams.md) | Role-based synthesis, S01 | Must |
| T05 | [Why consumer lag grows and what to do](T05-consumer-lag.md) | Role-based synthesis, S01 | Must |
| T06 | [Redis, invalidation and stampedes](T06-redis.md) | Role-based synthesis, S01 | Must |
| T07 | [SQL-to-search migration without stale overwrites](T07-search-migration.md) | Role-based synthesis, S01 | Must |
| T08 | [Search p99 regression and partial degradation](T08-tail-latency.md) | Role-based synthesis, S01 | Must |
| T09 | [CAP and consistency per operation](T09-cap.md) | Public L4 R1 report, S08 | Backup |
| J01 | [Java collections, equality and immutability](J01-java-collections.md) | Role-based synthesis, S01 | Must |
| J02 | [Concurrency, CompletableFuture and timeouts](J02-jvm-concurrency.md) | Role-based synthesis, S01 | Must |
| J03 | [Java 8 to 17 migration](J03-java-upgrade.md) | Public L4 R1 report, S08 | Backup |
| J04 | [Java Streams filter/sort](J04-java-streams.md) | Public L4 R1 report, S08 | Backup |
| J05 | [SOLID and Spring dependency/transaction boundaries](J05-solid-spring.md) | SOLID reported S08; Spring later-round S07; synthesis | Backup |
| C01 | [Rotting Oranges](C01-rotting-oranges.md) | Public Senior R1 report, S06 | Must |
| C02 | [Zigzag tree traversal](C02-zigzag.md) | Public L4 R1 report, S08 | Must |
| C03 | [Group Anagrams](C03-anagrams.md) | Signed-in Hello Interview, S09; Senior, round unknown | Next |
| C04 | [Decode String](C04-decode-string.md) | Signed-in Hello Interview, S09; Mid-level, round unknown | Next |
| C05 | [Serialize/deserialize a tree](C05-tree-codec.md) | Signed-in Hello Interview, S09; Senior, round unknown | If time |
| C06 | [Invert a tree](C06-invert-tree.md) | Signed-in Hello Interview, S09; Senior, round unknown | Next |
| C07 | [Sort Colors](C07-sort-colors.md) | LeetCode Premium company tag, S10; round/level unknown | Next |
| C08 | [Balanced brackets](C08-brackets.md) | Parentheses reported older Senior L5 R1, S12; expanded bracket variant is practice | Next |
| C09 | [Top-k frequent queries](C09-top-k.md) | Engineering synthesis | Must |
| L01 | [Notification LLD, complete Python implementation](L01-notifications.md) | Public Senior R1 report, S06; detailed contract is original practice | Backup |
| M01 | [In-memory token-bucket rate limiter](M01-rate-limiter.md) | Engineering synthesis | Backup |
| D01 | [Malformed records and stale/deleted indexing bugs](D01-ingestion-review.md) | Parsing/code review later-round S07; versioning exercise is synthesis | Backup |
| B01 | [Project/architecture deep dive](B01-project.md) | Project screen S07; general official guidance S03/S04 | Must |
| B02 | [Disagreement and cross-team influence](B02-disagreement.md) | Official viewpoints/partnership samples, S03/S04 | Must |
| B03 | [Incident ownership](B03-incident.md) | Role-based synthesis, S01 | Must |
| B04 | [Mentoring and raising standards](B04-mentoring.md) | Engineering synthesis | Next |
| B05 | [Failure and changed decisions](B05-failure.md) | Official problem-solving theme S03; original variant | Next |
| B06 | [Delivery versus reliability and team estimates](B06-prioritization.md) | Estimation S02; behavioral variant is synthesis | Next |
| B07 | [Impact and defensible metrics](B07-impact.md) | Official impact sample S03/S04 | Must |
| B08 | [Introduction and why Target Search](B08-introduction.md) | Official background/motivation S03/S04 | Must |

## Provenance counts

This expansion contains **11 candidate-report-derived**, **5 signed-in/dated/tagged coding**, **4 official-sample-derived**, and **14 synthesis-only** answer files. These are exclusive primary-provenance groups; mixed variants are explained in each answer. With the two HLDs, totals are 12 candidate-derived, 5 signed-in/tagged, 4 official and 15 synthesis = **36 answers**.

Zero user-supplied coding problem statements. Nine retained coding questions each have an original runnable solution and tests. This is deliberately not the entire company-tagged list or every later-round design. Hard/low-priority tagged problems, AI designs with unknown round, and later booking/payment designs are omitted from tomorrow's core syllabus.

See [evidence](../sources.md), [practice code](../practice/README.md), [study plan and interview scripts](../study-plan.md), [final cheat sheet](../cheat-sheet.md) and [review](../review.md).
