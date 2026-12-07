# Final-day Search-Team sheet

**Opening:** “I will separate authority from search projections, agree mandatory
correctness and degraded-mode contracts, then show bounded ingestion and serving
with a safe migration and recovery path.”

| Boundary | Say this, not a slogan |
|---|---|
| Authority | Catalog/stock/permission/payment owners differ; search is derived |
| Source order | Authority-defined version/epoch; clocks and arrival order are insufficient |
| Sink | Atomic conditional write, retained tombstones, equal-version conflicts surfaced |
| Kafka | Durable effect before completed-prefix progress; EOS boundary excludes arbitrary sinks |
| Rebuild | Proven snapshot/change boundary, catch-up, version/delete reconciliation |
| Rollback | Old generation stays current through rollback/cursor obligations |
| Vectors | Model/source version match; ANN recall/filter/cost measured |
| Ranking | Rank fusion/calibrated signals, not raw BM25 + cosine |
| Facets | State lexical/filter result-set semantics, not counts from tiny top-K |
| Serving | One deadline, bounded pools, required vs optional; late responses cannot mutate returned body |
| Cache | All query/filter/market/locale/sort/page/scope/generation/model/experiment fields |
| Failure | Cache miss flood bounded; vector optional; mandatory failure explicit; auth fail closed |
| P0 | Assess impact/correctness, mitigate/rollback, command/update cadence, reconcile, learn |
| Leadership | Decision + rejected alternative + dependency owner + rollback gate |

**Math to explain:** 10M x 768 x 4 = 30.72 GB raw vectors; 1k x 2 KB x 86,400 =
172.8 GB/day events; 10k/s x assumed 80 ms mean = 800 mean in-flight.
600k backlog /300 s + 5k/s input = 7k/s required throughput.
Little's Law needs mean, not p99; fan-out multiplies downstream calls.

**Worked race:** snapshot v5, delete v7, retry v6 -> stays deleted. Consumer writes
offset 12 before 11 -> cannot advance progress beyond unfinished delivered 11.
Kafka offsets may have gaps; track actual delivered order.

**JVM reminders:** bounded executors/connection pools; common pool is not free
blocking I/O capacity; future timeout is not remote cancellation; `volatile`
does not make increment atomic; coroutines do not remove quotas; KStream/KTable
and Java Streams are different mechanisms.

**Truthful project:** business goal -> your exact ownership -> real flow ->
constraint -> alternative/decision -> failure/rollout -> supported outcome ->
learning. Do not claim hypothetical traffic, metrics or reference designs as yours.

**Evidence:** no verified exact Lead Search R2 report. Senior R2 reports include
project evolution, ingestion, logging and chat. Lead ecommerce/Twitter and Senior
AI metadata have unknown round. Ratings/reviews is explicitly Lead R1.
Practice timing is not historical timing.

**Closing:** “The key trade-off is bounded latency and availability versus
freshness and coordination. I keep safety-critical authority strong, allow
eventual derived state where the product permits it, and make failure and
recovery contracts measurable. I would start with the simplest viable deployment
and evolve only from observed bottlenecks.”
