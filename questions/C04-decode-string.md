# C04. Decode nested counted strings

**Signed-in Hello Interview Mid-level Target report, S09; round unknown.** Contract: ASCII letters, positive counts followed by brackets, nesting, no literal digits. Empty inner strings are allowed. Bounds are original safety additions.

## 1. Algorithm

Stack-based parsing.

## 2. Approach

On `[`, save current fragments/length and repetition count; begin a nested segment. On `]`, expand that segment and restore its parent. Validate bracket/count structure and output bounds before multiplication.

## 3. Code

Complete runnable source: [decode_string in algorithms.py](../practice/algorithms.py). The following standalone wrapper uses that implementation rather than duplicating a long validated parser:

```python
from practice.algorithms import decode_string

print(decode_string("3[a2[c]]"))  # accaccacc
print(decode_string("2[ab]c"))    # ababc
try:
    decode_string("100[a]", max_output=10)
except ValueError as error:
    print(error)  # repeat count exceeds limit
```

Run from repository root: `python3 -m practice.demo coding`; `python3 -m unittest practice.test_practice.AlgorithmTests`. Source includes all imports, complete parser and explicit errors.

## 4. Complexity

Let n be encoded length, L decoded length and d nesting depth. Scanning is O(n); actual string materialization is O(sum of expanded intermediate segment lengths), conservatively O(n + dL). It is not always O(n): output expansion and repeated materialization matter. Working memory is O(n + L) for this positive-repeat grammar, plus O(d) frames.

## 5. Edge cases

Multi-digit counts, nesting, adjacent segments, empty input, unbalanced brackets, count without brackets, invalid characters and expansion bombs. Implementation limits count as well as materialized output; huge counts of empty segments are deliberately rejected.

**Correctness:** the stack stores exactly the prefix/repeat context for each unmatched opening bracket. **Common mistake:** repeated character-by-character string concatenation or treating `12` as separate counts. **Follow-up:** streaming output reduces final storage, but nested repeated segments still need buffering or a different representation. **Spoken:** “I preserve parent context on a stack and validate expansion size before allocating.”
