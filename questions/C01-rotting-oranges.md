# C01. Minimum propagation time in an oranges grid

**Public Senior R1 report, S06.** Original solution; paraphrased task. Clarify four-neighbor spread, simultaneous sources, empty cells and unreachable fresh cells. Return minutes, or -1 if impossible. This implementation preserves input.

## 1. Algorithm

**Multi-source BFS.** A repeated whole-grid scan is a slower baseline.

## 2. Approach

Enqueue every initial rotten cell at minute zero. Mark each fresh neighbor when enqueuing so it enters once. BFS visits cells at their earliest distance from any source; the last reached minute is the answer if no fresh cells remain.

## 3. Code

Complete implementation in [algorithms.py](../practice/algorithms.py):

```python
from collections import deque

def rotting_minutes(grid: list[list[int]]) -> int:
    if not grid:
        return 0
    rows, cols = len(grid), len(grid[0])
    if any(len(row) != cols for row in grid):
        raise ValueError("grid must be rectangular")
    if any(type(cell) is not int or cell not in (0, 1, 2)
           for row in grid for cell in row):
        raise ValueError("cells must be integers 0, 1, or 2")
    cells = [row[:] for row in grid]
    queue = deque()
    fresh = 0
    for r in range(rows):
        for c in range(cols):
            if cells[r][c] == 2:
                queue.append((r, c, 0))
            elif cells[r][c] == 1:
                fresh += 1
    minutes = 0
    while queue:
        r, c, minute = queue.popleft()
        minutes = max(minutes, minute)
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and cells[nr][nc] == 1:
                cells[nr][nc] = 2
                fresh -= 1
                queue.append((nr, nc, minute + 1))
    return minutes if fresh == 0 else -1

print(rotting_minutes([[2, 1, 1], [1, 1, 0], [0, 1, 1]]))  # 4
```

Repository commands: `python3 -m practice.demo coding`; `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

O(rows × columns) time/space including the copy and queue. Repeated scans cost up to O(rows × columns × propagation time).

## 5. Edge cases

No fresh cells -> 0; no source with fresh cells -> -1; multiple sources; unreachable islands; empty/zero-width grid; invalid/ragged grid rejected.

**Common mistake:** marking only on dequeue permits duplicate enqueues. **Follow-up:** weighted spread needs Dijkstra rather than BFS. **Spoken:** “All sources begin together; BFS layers represent minutes, and enqueue-time marking ensures each cell is visited once.”
