# Runnable Python 3 preparation

Python **3.10+**, standard library only. All source is original. No message, Kafka record, search request or customer operation leaves the process.

```text
practice/
  __init__.py
  algorithms.py       # nine DSA solutions and TreeNode
  ingestion.py        # typed parsing and atomic local version guard
  notifications.py    # complete lean LLD plus sandbox provider
  rate_limiter.py     # token bucket with safe idle cleanup
  demo.py             # four end-to-end executable demos
  test_practice.py    # targeted regression, edge and concurrency cases
```

Run from repository root:

```bash
python3 -m practice.demo coding
python3 -m practice.demo notifications
python3 -m practice.demo limiter
python3 -m practice.demo ingestion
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

## Implementation limits

Notification/index/limiter state is local and lost on restart. Locks protect one process, not distributed workers. Providers are fakes; accepted does not mean delivered. No database transactions, outbox relay, actual network clients or durable replay are implemented. Production enhancements are discussed separately in each answer.

Malformed parser records yield explicit issues; file/I/O failures propagate. Equal source versions assume identical canonical state. Decode parser bounds expansion and assumes ASCII-letter grammar. Tree inputs are finite and acyclic. The token limiter is not a cluster-wide quota.

Sources are linked from the [standalone questions](../questions/README.md). Tests exercise reported-theme solutions and original implementation behavior; they do not prove Target's interview format or production performance.
