from collections import Counter, deque
from dataclasses import dataclass
from heapq import nsmallest
from typing import Iterable


@dataclass
class TreeNode:
    value: int
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None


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
    queue: deque[tuple[int, int, int]] = deque()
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


def zigzag(root: TreeNode | None) -> list[list[int]]:
    if root is None:
        return []
    queue = deque([root])
    result: list[list[int]] = []
    left_to_right = True
    while queue:
        level: deque[int] = deque()
        for _ in range(len(queue)):
            node = queue.popleft()
            if left_to_right:
                level.append(node.value)
            else:
                level.appendleft(node.value)
            if node.left is not None:
                queue.append(node.left)
            if node.right is not None:
                queue.append(node.right)
        result.append(list(level))
        left_to_right = not left_to_right
    return result


def group_anagrams(words: Iterable[str]) -> list[list[str]]:
    groups: dict[tuple[str, ...], list[str]] = {}
    for word in words:
        groups.setdefault(tuple(sorted(word)), []).append(word)
    return list(groups.values())


def decode_string(encoded: str, max_output: int = 100_000) -> str:
    if type(max_output) is not int or max_output < 0:
        raise ValueError("max_output must be a nonnegative integer")
    stack: list[tuple[list[str], int, int]] = []
    parts: list[str] = []
    length = 0
    pending_count: int | None = None
    for char in encoded:
        if "0" <= char <= "9":
            pending_count = (pending_count or 0) * 10 + int(char)
            if pending_count > max_output:
                raise ValueError("repeat count exceeds limit")
        elif char == "[":
            if pending_count is None or pending_count == 0:
                raise ValueError("opening bracket requires a positive count")
            stack.append((parts, length, pending_count))
            parts, length, pending_count = [], 0, None
        elif char == "]":
            if pending_count is not None or not stack:
                raise ValueError("malformed closing bracket")
            previous, previous_length, count = stack.pop()
            expanded_length = previous_length + length * count
            if expanded_length > max_output:
                raise ValueError("decoded output exceeds limit")
            previous.append("".join(parts) * count)
            parts, length = previous, expanded_length
        else:
            if pending_count is not None or not ("a" <= char <= "z" or "A" <= char <= "Z"):
                raise ValueError("only letters and counted brackets are supported")
            if length + 1 > max_output:
                raise ValueError("decoded output exceeds limit")
            parts.append(char)
            length += 1
    if stack or pending_count is not None:
        raise ValueError("incomplete encoding")
    return "".join(parts)


def serialize(root: TreeNode | None) -> str:
    tokens: list[str] = []
    stack: list[TreeNode | None] = [root]
    while stack:
        node = stack.pop()
        if node is None:
            tokens.append("#")
        else:
            tokens.append(str(node.value))
            stack.extend((node.right, node.left))
    return ",".join(tokens)


def deserialize(data: str) -> TreeNode | None:
    def parse(token: str) -> TreeNode | None:
        if token == "#":
            return None
        if not token or token.strip() != token:
            raise ValueError("invalid tree token")
        try:
            return TreeNode(int(token))
        except ValueError as error:
            raise ValueError("invalid integer token") from error

    tokens = data.split(",")
    root = parse(tokens[0])
    if root is None:
        if len(tokens) != 1:
            raise ValueError("extra tokens after null root")
        return None
    stack: list[tuple[TreeNode, bool]] = [(root, False)]
    for token in tokens[1:]:
        if not stack:
            raise ValueError("extra tree tokens")
        node, right_side = stack.pop()
        child = parse(token)
        if right_side:
            node.right = child
        else:
            node.left = child
            stack.append((node, True))
        if child is not None:
            stack.append((child, False))
    if stack:
        raise ValueError("missing tree tokens")
    return root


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


def valid_brackets(text: str) -> bool:
    matching = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in matching:
            if not stack or stack.pop() != matching[char]:
                return False
        else:
            raise ValueError("only bracket characters are supported")
    return not stack


def top_k_queries(queries: Iterable[str], k: int) -> list[str]:
    if type(k) is not int or k < 0:
        raise ValueError("k must be a nonnegative integer")
    if k == 0:
        return []
    counts = Counter(queries)
    return nsmallest(k, counts, key=lambda query: (-counts[query], query))
