# Round 2 review and validation record

## Pass 1: coverage and evidence (7 December 2026)

Reconciled the historical 36-answer package and fresh coordinator-rendered
evidence. Ten new standalone families: eight report-derived and two original-only.
Generic ingestion is reported; its source-version/search specialization is
original. No user-supplied problem statements or resume files read in this update.
All discovered themes have retained/grouped/excluded/unresolved dispositions.

Corrected public-versus-private contradiction; marked historical “tomorrow”
schedule; replaced blanket current Glassdoor inaccessibility with dated specific
access; preserved S06 mirror/original one-day discrepancy. Separated interview/
asked/publication/retrieval dates, exact R2/other rounds/unknown rounds, Lead/
Senior/lower-level and original practice. Updated historical question index to
chronological groups without removing answer files. No exact Search Lead R2
report or comprehensive internet coverage claimed.

Current source ledger records official, public and authenticated community pages
and Premium metadata actually inspected by the coordinating researcher. No
Premium solution read claimed. Snippets, gated bodies, Medium snapshot failure,
historical TechPrep limits and secondary summaries remain explicitly limited.

## Pass 2: technical correctness (7 December 2026)

Reviewed authority/version/tombstone and same-version conflict handling;
snapshot/change boundaries; async model matching; durable per-item outcome before
completed-prefix progress; Kafka EOS scope; current rollback generation; complete
cache keys; advisory price/stock; deadline/cancellation and honest degraded mode.

Reviewed chat retry identity/membership/sequence, log acceptance-versus-visibility,
tool approval/action binding and provider UNKNOWN, commerce hold expiry/payment
uncertainty/ledger, and feed pointer-versus-current visibility. Reconciled commerce
100k orders/day with browse assumptions; did not copy inconsistent source math.
No global transaction, free quorum linearizability or unlimited restore guarantee.

Fixed the existing Python index's same-version/different-payload silent no-op;
it now raises explicitly. Added a bounded-purpose local delivered-prefix tracker
with actual offset gaps and stale assignment-epoch rejection. Its tests demonstrate
local invariants only; no Kafka/JVM/distributed durability implementation claimed.
Existing local replay/delete/recreation and demos remain compatible.

Architecture/sequence SVG labels were cross-checked against each answer's
contracts and numbered flow: parallel branches are described as parallel, provider
boundaries remain outside local ACID and caches/projections do not become authority.
SVG generation is reproducible and XML-validated. Browser rendering was visually
sampled for both architecture and sequence views of Search, streaming, commerce
and MCP. This exposed and corrected the streaming crash-before-offset-commit
ordering, commerce authorization/allocation/capture boundary, and self-loop label
placement. The corrected sequences were rendered again; not all twenty diagrams
were individually visually inspected.

## Pass 3: interview usability (7 December 2026)

Each new answer independently supplies all 15 numbered HLD sections, explicit
calculations, API/schema/state choices, architecture and sequence SVGs, worked
race/example, failures/recovery, security, observability/testing, deployment/
rollback/cost, answered follow-ups and spoken closing/template. Ten answer
files and twenty diagrams; no thin index substitutes for a retained answer.

Practice routes total 60 minutes and keep reference depth available without a
monologue. Project-first branch uses real facts, not an invented candidate story.
Mock supports Search, logging, chat and ingestion branches with checkpoints and
rubric. Three-hour/two-day plans prioritize independently of chronology; no
invented interview date. Final-day sheet retains JVM specificity and P0 ownership.

## Validation status

These commands passed on 7 December 2026 from the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 validate_playbook.py
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest -v practice.test_practice
git diff --check
```

The root validator compiles all Python sources without generating bytecode,
checks 46 answer files/category sections, local links/heading anchors, balanced
fences and Python blocks, source/index/coverage manifests, 4 historical PNG/SVG
pairs, 20 reproducible new SVGs, capacity/plan arithmetic, exact four demo outputs
and 34 passing focused tests (29 historical plus five new regressions).
All checks passed, including contiguous 60-minute answer routes and the automated
public-payload scan. It does not validate remote HTTP availability or benchmark
production. No JVM compile, live Kafka/DB, provider calls, load/chaos or real
regional failover execution is claimed.

Privacy scan found no credential/contact patterns, local machine paths, raw
resumes/documents, browser dumps, environments, archives or bytecode in the
publication payload. No personal attachments were used. The disposable diagram
browser tab and local preview server were closed.

Publication protocol: create the ZIP outside the repository from the exact Git
payload and compare every member against source bytes. Commit/push only to
`mg11-target-round-2-playbook`, without PR, force push, amend or visibility change.
Verify the remote full hash, complete expected file tree, default `main` and
PUBLIC visibility. The final publication receipt supplies the full commit hash
and archive location outside this file, avoiding a self-referential commit hash.
