# C03. Group anagrams

**Signed-in Hello Interview Target Senior report, S09; round/team/location unknown.** Assume exact case-sensitive strings; no implicit normalization.

## 1. Algorithm

Hash grouping by a canonical sorted-character signature.

## 2. Approach

Two strings are anagrams exactly when their sorted character sequences match. Preserve input order within each group; group order follows first occurrence. A pairwise-comparison baseline is unnecessary quadratic work.

## 3. Code

```python
from typing import Iterable

def group_anagrams(words: Iterable[str]) -> list[list[str]]:
    groups: dict[tuple[str, ...], list[str]] = {}
    for word in words:
        groups.setdefault(tuple(sorted(word)), []).append(word)
    return list(groups.values())

print(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))
# [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]
```

[Source](../practice/algorithms.py); run `python3 -m practice.demo coding`; test `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

For word lengths k_i, O(sum(k_i log k_i)) sorting work plus grouping/hash costs. Retained signatures need up to O(total characters), plus output references. With a guaranteed small fixed alphabet, count-tuple signatures give O(total characters + n × alphabet size).

## 5. Edge cases

Empty input/strings, duplicate words, uppercase/lowercase and Unicode. Unicode normalization/case-folding changes the contract; ask before adding it.

**Common mistake:** using character sets loses multiplicities. **Follow-up:** lowercase English only? Use 26 counts, after validating that assumption. **Spoken:** “I canonicalize each word by its character multiset and group equal signatures.”
