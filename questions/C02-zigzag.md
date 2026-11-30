# C02. Binary-tree zigzag level order

**Public L4 R1 report, S08.** Clarify empty tree, duplicate values and alternating output order. Input is a finite tree, not a cyclic graph.

## 1. Algorithm

**BFS level-order traversal** with a deque for level output.

## 2. Approach

Capture queue length at each level, always enqueue children left then right. Alternate appending values left/right in a level deque. Queue order remains stable; only output order reverses.

## 3. Code

```python
from collections import deque
from dataclasses import dataclass

@dataclass
class TreeNode:
    value: int
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None

def zigzag(root: TreeNode | None) -> list[list[int]]:
    if root is None:
        return []
    queue = deque([root])
    result = []
    forward = True
    while queue:
        level = deque()
        for _ in range(len(queue)):
            node = queue.popleft()
            if forward:
                level.append(node.value)
            else:
                level.appendleft(node.value)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        result.append(list(level))
        forward = not forward
    return result

print(zigzag(TreeNode(1, TreeNode(2), TreeNode(3))))  # [[1], [3, 2]]
```

[Source](../practice/algorithms.py); run `python3 -m practice.demo coding`; tests `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

O(n) time; O(width) working queue/level space, O(n) returned output. Collect-then-reverse is an equally valid O(n) alternative.

## 5. Edge cases

Empty, one node, skewed/sparse trees and duplicate values. Avoid `list.insert(0, value)`, which makes wide levels quadratic.

**Correctness:** every node is visited in its BFS level; alternating output insertion establishes required order. **Follow-up:** stream one completed level at a time if caller need not retain output. **Spoken:** “I preserve child traversal order and reverse only presentation at alternating levels.”
