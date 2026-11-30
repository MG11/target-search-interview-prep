# C07. Partition three colors in place

**LeetCode Premium Target older company tag, S10; round/level unknown.** Values are integer 0, 1, 2. Original solution; invalid input is rejected before mutation.

## 1. Algorithm

Dutch National Flag, three pointers.

## 2. Approach

Maintain zero region before low, one region between low/current, unknown current..high and two region after high. Move current according to its color. After swapping a two from the right, re-examine current because the incoming value is unknown.

## 3. Code

```python
def sort_colors(values: list[int]) -> None:
    if any(type(value) is not int or value not in (0, 1, 2) for value in values):
        raise ValueError("colors must be integers 0, 1, or 2")
    low = current = 0
    high = len(values) - 1
    while current <= high:
        if values[current] == 0:
            values[low], values[current] = values[current], values[low]
            low += 1
            current += 1
        elif values[current] == 1:
            current += 1
        else:
            values[current], values[high] = values[high], values[current]
            high -= 1

values = [2, 0, 2, 1, 1, 0]
sort_colors(values)
print(values)  # [0, 0, 1, 1, 2, 2]
```

[Source](../practice/algorithms.py); `python3 -m practice.demo coding`; `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

O(n) time, O(1) extra space. This includes a validation pass plus one partition pass. Comparison sort is O(n log n); counting/rewrite is a valid two-pass alternative.

## 5. Edge cases

Empty/singleton, one color, already sorted, reversed, invalid integers/booleans. Not stable for associated records.

**Correctness:** each step shrinks unknown region while preserving established regions. **Common mistake:** increment current after swapping with high. **Follow-up:** arbitrary many colors? Counting or general sort, depending on bounds. **Spoken:** “I inspect each unknown value and expand the proper region without skipping a newly swapped value.”
