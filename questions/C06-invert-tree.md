# C06. Invert a binary tree

**Signed-in Hello Interview Target Senior report, S09; round unknown.** Clarify mutation versus a new tree; this implementation mutates the finite input tree.

## 1. Algorithm

Iterative **DFS**.

## 2. Approach

Swap left/right pointers at every visited node, then visit both remaining children. Local swaps throughout the tree produce its mirror.

## 3. Code

```python
from practice.algorithms import TreeNode, serialize

def invert_tree(root: TreeNode | None) -> TreeNode | None:
    if root is None:
        return None
    stack = [root]
    while stack:
        node = stack.pop()
        node.left, node.right = node.right, node.left
        if node.left is not None:
            stack.append(node.left)
        if node.right is not None:
            stack.append(node.right)
    return root

tree = TreeNode(1, TreeNode(2), TreeNode(3))
print(serialize(invert_tree(tree)))  # 1,3,#,#,2,#,#
```

Complete model/source in [algorithms.py](../practice/algorithms.py). Run `python3 -m practice.demo coding`; test `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

O(n) time, O(height) DFS stack worst-case O(n). BFS is also O(n) time with O(width) queue. A copy-preserving solution adds O(n) allocation.

## 5. Edge cases

Null, singleton, skewed/sparse tree, duplicate values. Inverting twice restores structure. Cyclic graphs are outside the tree contract.

**Common mistake:** swapping only root children. **Follow-up:** immutable tree? Construct new nodes; do not mutate shared originals. **Spoken:** “Every node exchanges its subtrees; visiting all nodes completes the mirror.”
