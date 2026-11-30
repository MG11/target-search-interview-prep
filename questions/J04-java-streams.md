# J04. How would you filter and sort strings with Java Streams?

**Public L4 R1 report, S08.** Exact ordering wording was incomplete. Assume non-null strings, lexical case-sensitive sorting and a supplied minimum length. This is a Java API discussion, not a Python replacement for required JVM knowledge.

## 1. Definition

Java Streams compose operations on a data source; they are not Kafka Streams and do not store a mutable collection.

## 2. How it works

A pipeline is `source -> filter -> sorted -> terminal collection`. Intermediate operations are lazy; a terminal operation triggers execution. `sorted` buffers surviving elements. In Java 8, use a supported collector such as `Collectors.toList`; newer `Stream.toList` has different mutability expectations and is unavailable on Java 8.

## 3. Why it is needed

Declarative transformations reduce manual iteration boilerplate. They do not remove the need to clarify null handling, comparator, duplicates, output mutability and encounter order.

## 4. Example

Input `["pear", "fig", "apple", "pear"]`, minimum length 4 -> `["apple", "pear", "pear"]`. Filter first so fewer elements sort. A caller wanting distinct strings must request that semantic change.

Equivalent executable Python 3 illustration:

```python
def filtered_sorted(words: list[str], minimum: int) -> list[str]:
    return sorted(word for word in words if len(word) >= minimum)

print(filtered_sorted(["pear", "fig", "apple", "pear"], 4))
# ['apple', 'pear', 'pear']
```

For n inputs, m survivors and string comparison cost, filtering costs total inspected lengths/access work and sorting takes O(m log m) comparisons; output/buffering O(m), plus comparison character costs. Do not claim every comparison is constant for long strings.

## 5. Trade-offs

Side-effectful lambdas complicate reasoning. `parallelStream` can add common-pool/coordination overhead and does not make a mutable shared accumulator safe. Stream instances are consumed once.

## 6. Alternatives

Use a loop when control flow/error handling is clearer. For very large sorted data, external sorting/streaming merge may be necessary; an ordinary `sorted` stage is not constant-memory.

## 7. Interview answer

“I clarify ordering/nulls/duplicates, filter before sorting, and choose a terminal collector compatible with the JDK and mutability contract. Streams express transformations; I avoid side effects and do not enable parallel execution without evidence.”

**Follow-ups:** Locale sorting? Explicit Collator/contract, not default lexical assumption. Nulls? Reject or declared comparator policy. Java Streams versus Kafka Streams? In-process collection pipeline versus partitioned event-processing library/state.
