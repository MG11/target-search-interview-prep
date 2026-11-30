# C05. Serialize and deserialize a binary tree

**Signed-in Hello Interview Target Senior report, S09; round unknown.** Integer values; finite trees; preserve shape, including null children.

## 1. Algorithm

Iterative **DFS preorder** with explicit null markers; inverse stack parser.

## 2. Approach

Emit value, left subtree, right subtree; emit `#` for null. Deserialization fills each node's left and right slots in that same order. Values without null markers do not uniquely encode general tree shape.

## 3. Code

The complete `TreeNode`, `serialize` and `deserialize` implementations are in [algorithms.py](../practice/algorithms.py). They are iterative, so a deeply skewed valid tree does not hit Python's recursion limit.

```python
from practice.algorithms import TreeNode, serialize, deserialize

tree = TreeNode(1, TreeNode(-2), TreeNode(3))
encoded = serialize(tree)
print(encoded)                       # 1,-2,#,#,3,#,#
print(serialize(deserialize(encoded)))  # 1,-2,#,#,3,#,#
```

Run `python3 -m practice.demo coding`; `python3 -m unittest practice.test_practice.AlgorithmTests`. Source contains complete imports and explicit malformed-stream checks.

## 4. Complexity

O(n + B) time where B is encoded character length, with integer parsing/formatting costs as applicable. Traversal frames are O(height); token lists/encoded strings and returned tree need O(n + B) space. Calling every integer token O(1) is a bounded-value assumption.

## 5. Edge cases

Null root `#`, negatives, duplicate values, one child only, deep skew, missing/extra tokens and malformed integers. Validate the whole stream; do not silently return a partial tree.

**Correctness:** every null/child slot has exactly one representation, so preorder recursively determines structure; the iterative frames simulate those recursive slots. **Alternative:** BFS with null markers, with a declared trimming/format contract. **Follow-up:** BST-specific encoding can exploit ordering constraints but is a different task. **Spoken:** “Null markers make the format unambiguous; the parser rejects incomplete or extra structure.”
