# Coding and technical track: not the current HLD priority

> **Update (recorded 21 December 2026):** round 2 is complete, and round 3 is expected to be mostly search HLD; start with the [round-3 pack](../round-03-search-hld/README.md). The sentence below is kept as round-2 history.

Your upcoming round 2 is confirmed as HLD. This track preserves the other technical preparation without claiming it was your round 1 or will be a particular later round.

| Interview type | Existing answers | Practice outcome |
|---|---|---|
| DSA: core patterns | [C01 BFS](../questions/C01-rotting-oranges.md), [C02 tree traversal](../questions/C02-zigzag.md), [C09 top-k](../questions/C09-top-k.md) | Clarify, explain invariant, implement, dry-run, test edges and give complexity |
| DSA: additional patterns | [C03 anagrams](../questions/C03-anagrams.md), [C04 decoding](../questions/C04-decode-string.md), [C05 tree codec](../questions/C05-tree-codec.md), [C06 inversion](../questions/C06-invert-tree.md), [C07 colors](../questions/C07-sort-colors.md), [C08 brackets](../questions/C08-brackets.md) | Runnable solutions and targeted edge cases, not company-tag frequency predictions |
| JVM/backend | [J01 collections](../questions/J01-java-collections.md), [J02 concurrency](../questions/J02-jvm-concurrency.md), [J03 upgrade](../questions/J03-java-upgrade.md), [J04 Streams](../questions/J04-java-streams.md), [J05 SOLID/Spring](../questions/J05-solid-spring.md) | Explain actual Java semantics and distinguish personal experience from study |
| LLD | [L01 notification service](../questions/L01-notifications.md) | Classes, contracts, state transitions and local runnable implementation |
| Machine coding | [M01 local rate limiter](../questions/M01-rate-limiter.md) | Atomic local refill/consume, safe cleanup and deterministic tests |
| Debugging/repository pairing | [D01 ingestion review](../questions/D01-ingestion-review.md) | Identify exact bugs, make minimal fixes, test and distinguish local/distributed guarantees |

Use [runnable practice](../practice/README.md) for commands and [legacy mixed-format mock scripts B-D](../study-plan.md) when one of these formats is scheduled. Confirm the permitted coding language; Python practice does not replace JVM expertise.

Notification/rate-limiter **production HLD extensions** belong in [round-2 backup](round-2-system-design.md); their local implementations are a different task.
