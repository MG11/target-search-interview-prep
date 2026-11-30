# C08. Validate balanced brackets

**Older Senior L5 R1 parentheses theme, S12.** Extending to three bracket types is an original practice variant, not the report's exact statement.

## 1. Algorithm

Stack matching.

## 2. Approach

Push opening brackets. Each closer must match the most recent unmatched opener; pop it. At the end, no unmatched opener may remain. Equal opening/closing counts alone are insufficient.

## 3. Code

```python
def valid_brackets(text: str) -> bool:
    matching = {")": "(", "]": "[", "}": "{"}
    stack = []
    for char in text:
        if char in "([{":
            stack.append(char)
        elif char in matching:
            if not stack or stack.pop() != matching[char]:
                return False
        else:
            raise ValueError("only bracket characters are supported")
    return not stack

print(valid_brackets("{[()]}"))  # True
print(valid_brackets("([)]"))    # False
```

[Source](../practice/algorithms.py); run `python3 -m practice.demo coding`; tests `python3 -m unittest practice.test_practice.AlgorithmTests`.

## 4. Complexity

O(n) time, O(n) worst-case stack. For a single bracket type only, a balance counter with prefix nonnegativity gives O(1) space; multiple types need ordering information.

## 5. Edge cases

Empty -> True; closer first; unclosed opener; crossed nesting; text characters rejected by contract rather than silently ignored.

**Correctness:** stack is the sequence of unmatched openings; only its top can legally close next. **Follow-up:** bracket characters within quoted code? Requires a lexer/escape contract, a different problem. **Spoken:** “I validate nesting order, not only counts.”
