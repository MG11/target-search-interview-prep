# Runnable Python 3 preparation

Python **3.10+**, standard library only. All source is original. No message, Kafka record, search request or customer operation leaves the process.

```text
practice/
  __init__.py
  algorithms.py       # nine DSA solutions and TreeNode
  ingestion.py        # typed parsing and atomic local version guard
  notifications.py    # complete lean LLD plus sandbox provider
  rate_limiter.py     # token bucket with safe idle cleanup
  search_hld.py       # round-3 search primitives: fusion, filtering, gates, sketches, metrics
  demo.py             # five end-to-end executable demos
  test_practice.py    # targeted regression, edge and concurrency cases
```

Run from repository root:

```bash
python3 -m practice.demo coding
python3 -m practice.demo notifications
python3 -m practice.demo limiter
python3 -m practice.demo ingestion
python3 -m practice.demo search-hld
python3 -m unittest -v practice.test_practice
```

## Sample outputs

Coding:

```text
rotting: 4
zigzag: [[1], [3, 2]]
anagrams: [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]
decoded: accaccacc
codec: 1,2,#,#,3,#,#
inverted: 1,3,#,#,2,#,#
colors: [0, 0, 1, 1, 2, 2]
brackets: True
top-k: ['bag', 'shoe']
```

Notifications:

```text
accepted
calls=1
unknown
suppressed
```

Limiter: `True`, `True`, `False`, `True`, each on its own line.

Ingestion:

```text
line 2: invalid JSON
None
```

`None` means product content remains absent after version 3 delete and version 2 replay. No raw record contents are logged.

Search HLD (round 3):

```text
rrf: A=0.031778 C=0.016393 B=0.016129
filtered page: bounded_expansion hits=24 examined=2100 eligible=48 underfilled=False
filtered rerank: exact_filtered hits=100 examined=5300 eligible=303 underfilled=False
filtered no-exact: bounded_expansion hits=96 examined=5300 eligible=96 underfilled=True
gate: applied/HELD applied/HELD applied/VISIBLE#1 applied/VISIBLE#2 stale/VISIBLE duplicate/VISIBLE applied/TOMBSTONED#3 applied/TOMBSTONED applied/VISIBLE#4
as-of: 10:45=4.1 11:01=4.1 12:00=4.3
count-min: width=27183 depth=5 bytes=543660 error_at_500k=50
space-saving: tv=40(err 0) q96=20(err 19)
ndcg@3: R7=0.6885 R8=0.8839 vector=0.3806
vector recall@3=1.00 mrr=0.611
```

Each line reproduces a worked example from the [round-3 answers](../round-03-search-hld/individual-solutions/README.md):

- **rrf:** H01's fusion table. `B` and `v2` tie at 1/62, so the ID breaks the tie.
- **filtered:** H02 path B at about 3% selectivity. The ladder finds 3, 12, 48 and 96 eligible items. A 24-item page stops after 2,100 candidates. For 100 reranker candidates, the ladder ends at 5,300, then exact filtered scoring runs if it is available; otherwise the result underfills with 96. The filter is never dropped.
- **gate:** H03's nine out-of-order events for `V123`. The `#n` suffix is the emitted projection sequence.
- **as-of:** H06's leakage example. The late backfill (event 10:30, available the next day) is never used for same-day impressions.
- **count-min / space-saving:** H07's sketch sizing and a heavy-hitter table with four counters. `q96=20(err 19)` means its true count is between 1 and 20.
- **ndcg / recall / mrr:** H08's judged rankings. A faithful ANN index (recall 1.00) can still return poor results (NDCG 0.3806).

## Implementation limits

Notification/index/limiter state is local and lost on restart. Locks protect one process, not distributed workers. Providers are fakes; accepted does not mean delivered. No database transactions, outbox relay, actual network clients or durable replay are implemented. Production enhancements are discussed separately in each answer.

The search primitives are teaching models: a list stands in for an engine's ANN order, the version gate keeps per-process state without policy suppression or durability, and the sketches use in-memory Python lists.

Malformed parser records yield explicit issues; file/I/O failures propagate. Equal source versions assume identical canonical state. Decode parser bounds expansion and assumes ASCII-letter grammar. Tree inputs are finite and acyclic. The token limiter is not a cluster-wide quota.

Sources are linked from the [standalone questions](../questions/README.md) and the [round-3 source ledger](../round-03-search-hld/sources.md). Tests exercise reported-theme solutions and original implementation behavior; they do not prove Target's interview format or production performance.
