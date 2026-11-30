# D01. Review malformed input and stale indexing updates

**Parsing/code improvement is a later-round reported theme, S07.** Original source/constraints unavailable. JSON Lines and versioned-index simulation below are original practice, not a reconstruction.

## 1. Exact bugs

```python
def unsafe_load(path):
    records = []
    try:
        for line in open(path).readlines():
            records.append(eval(line))
    except Exception:
        pass
    return records
```

Unsafe evaluation executes input; broad catch hides I/O/record errors; file lifetime is uncontrolled; whole-file buffering; no schema validation. Partial output looks like full success. This intentionally broken example must not be run.

A second broken pattern is `if version > stored_version: blind_write()` without atomicity, followed by dropping deletion state. Concurrent writes can regress, and replay after physical delete can resurrect old content. Committing an offset before durable application loses work.

## 2. Why they happen

Untrusted data is treated as executable code, unrelated failures share one catch, and no explicit per-record/error policy exists. The indexing pattern treats a non-atomic multi-step comparison as a transaction and removes ordering evidence on deletion.

## 3. Minimum correction

Use JSON, validate each nonblank object, yield explicit line-numbered issues and let stream I/O errors propagate. Caller owns context-managed file opening. Keep parsing separate from indexing. Required fields: id/version/title; null title explicitly means deletion.

At the sink, atomically compare/apply a full newer event and retain deleted version state. Treat repeated/older events as observed no-ops. Production sink-native CAS/version checks are required; the local lock only simulates one process.

## 4. Complete corrected code

[practice/ingestion.py](../practice/ingestion.py) contains immutable `ProductEvent(product_id:str,version:int,title:str or None)`, `ParseIssue(line_number:int,reason:str)`, complete `parse_events(lines:Iterable[str])->Iterator[ProductEvent | ParseIssue]`, and `VersionedIndex`.

`ProductEvent.__post_init__()->None` validates identity/version/title. `VersionedIndex.__init__()` owns `_events:dict[str,ProductEvent]` and `_lock:Lock`; `apply(event)->bool` atomically accepts newer state; `get(product_id)->ProductEvent or None` hides tombstones. These are in-memory models, not a deployed Elasticsearch connector.

```python
from practice.ingestion import ParseIssue, VersionedIndex, parse_events

index = VersionedIndex()
rows = [
    '{"id":"p1","version":1,"title":"Shoe"}',
    'broken',
    '{"id":"p1","version":3,"title":null}',
    '{"id":"p1","version":2,"title":"Old shoe"}',
]
for item in parse_events(rows):
    if isinstance(item, ParseIssue):
        print(f"line {item.line_number}: {item.reason}")
    else:
        index.apply(item)
print(index.get("p1"))  # None: stale update cannot resurrect deletion
```

For a real file:

```python
from practice.ingestion import parse_events

def read_events(path: str):
    with open(path, encoding="utf-8") as stream:
        yield from parse_events(stream)
```

Run `python3 -m practice.demo ingestion`; test `python3 -m unittest practice.test_practice.IngestionTests`.

## 5. Edge cases and review boundaries

Blank input deliberately skipped; malformed JSON/object/fields yield issues; bool version rejected. A file read failure still fails. Equal version with different content is a source-contract conflict requiring production alerting/reconciliation, not arbitrary replacement; simulation assumes stable per-version content.

No deadlines/connections exist in this local parser. If external indexing is added, review remaining deadlines, bounded retries/bulkheads, resource ownership, partition-prefix offset commits, cancellation and schema contracts. Logging must not dump raw customer/product records. Strict all-or-nothing import needs staging and atomic publication; streaming writes alone cannot provide it.

Required fixes are safe parsing, explicit failures, atomic versions and retained deletes. Optional enhancements are bounded line reading, configurable schema versions and quarantine tooling; do not redesign everything before fixing correctness.

## 6. Complexity

Parsing O(total input characters) time, O(largest record) working memory unless outputs accumulate. Index expected O(1) per event under bounded key/hash costs, O(unique retained identities) storage. The lock serializes local mutations; persistent replay-safe distributed indexing is a separate production design.

**Spoken:** “I fix execution and hidden failures first, then validate records explicitly. Versioning belongs in an atomic sink operation, and deleting content must not delete replay protection.”
