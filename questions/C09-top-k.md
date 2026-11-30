# C09. Top-k frequent search queries

**Engineering synthesis, not a reported question.** Clarify exact strings versus normalization, lexicographic tie-breaking, batch versus streaming and k larger than distinct count.

## 1. Algorithm

Hash counting plus bounded heap selection.

## 2. Approach

Count each query, then choose k smallest keys under `(-count, query)`, meaning highest frequency first and lexical order for ties. A full sort is a simpler baseline when k is large.

## 3. Code

```python
from collections import Counter
from heapq import nsmallest
from typing import Iterable

def top_k_queries(queries: Iterable[str], k: int) -> list[str]:
    if type(k) is not int or k < 0:
        raise ValueError("k must be a nonnegative integer")
    if k == 0:
        return []
    counts = Counter(queries)
    return nsmallest(k, counts, key=lambda query: (-counts[query], query))

print(top_k_queries(["shoe", "bag", "shoe", "bag", "coat"], 2))
# ['bag', 'shoe']
```

[Source](../practice/algorithms.py); `python3 -m practice.demo coding`; `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

For N events, M distinct queries and q = min(k, M), O(N + M log(max(2, q))) expected time under bounded string/hash costs; O(M + q) space. When k >= M the library can sort all M. k=0 returns without consuming input. Long string hashing/comparison adds character work.

## 5. Edge cases

Empty input, k=0, k>M, ties, repeated identical string, negative/noninteger k. No automatic case-folding or PII retention policy is implied.

**Correctness:** total counts establish rank; the selection key encodes both order rules. **Follow-up:** unbounded streaming/windowed counts? Need explicit expiration/state retention, approximate heavy hitters or partitioned aggregation; the batch Counter is not constant-memory. **Spoken:** “I separate exact counting from bounded selection and define deterministic ties.”
