import argparse
import math

from practice.algorithms import (
    TreeNode, decode_string, deserialize, group_anagrams, invert_tree,
    rotting_minutes, serialize, sort_colors, top_k_queries, valid_brackets, zigzag,
)
from practice.ingestion import ParseIssue, VersionedIndex, parse_events
from practice.notifications import Channel, NotificationService, RecordingSender
from practice.rate_limiter import TokenBucketLimiter
from practice.search_hld import (
    CountMinSketch, ProjectionGate, SpaceSaving, as_of_value, bounded_filtered_search,
    mean_reciprocal_rank, ndcg, recall_at_k, rrf_fuse,
)


def coding_demo() -> None:
    tree = TreeNode(1, TreeNode(2), TreeNode(3))
    print("rotting:", rotting_minutes([[2, 1, 1], [1, 1, 0], [0, 1, 1]]))
    print("zigzag:", zigzag(tree))
    print("anagrams:", group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]))
    print("decoded:", decode_string("3[a2[c]]"))
    print("codec:", serialize(deserialize(serialize(tree))))
    print("inverted:", serialize(invert_tree(tree)))
    values = [2, 0, 2, 1, 1, 0]
    sort_colors(values)
    print("colors:", values)
    print("brackets:", valid_brackets("{[()]}"))
    print("top-k:", top_k_queries(["shoe", "bag", "shoe", "bag", "coat"], 2))


def notifications_demo() -> None:
    sender = RecordingSender()
    uncertain = RecordingSender(["uncertain"])
    service = NotificationService(
        {Channel.EMAIL: sender, Channel.SMS: uncertain},
        {"order:v1": "Order {id} accepted"},
        {"sandbox": frozenset({Channel.EMAIL, Channel.SMS})},
    )
    service.submit("one", "sandbox", Channel.EMAIL, "order:v1", {"id": "42"})
    print(service.dispatch("one").state.value)
    service.dispatch("one")
    print(f"calls={sender.calls}")
    service.submit("two", "sandbox", Channel.SMS, "order:v1", {"id": "42"})
    print(service.dispatch("two").state.value)
    service.submit("three", "no-consent", Channel.EMAIL, "order:v1", {"id": "42"})
    print(service.dispatch("three").state.value)


def limiter_demo() -> None:
    now = [0.0]
    limiter = TokenBucketLimiter(2, 1.0, clock=lambda: now[0])
    for _ in range(3):
        print(limiter.allow("client"))
    now[0] = 1.0
    print(limiter.allow("client"))


def ingestion_demo() -> None:
    index = VersionedIndex()
    rows = [
        '{"id":"p1","version":1,"title":"Shoe"}',
        "broken",
        '{"id":"p1","version":3,"title":null}',
        '{"id":"p1","version":2,"title":"Old shoe"}',
    ]
    for item in parse_events(rows):
        if isinstance(item, ParseIssue):
            print(f"line {item.line_number}: {item.reason}")
        else:
            index.apply(item)
    print(index.get("p1"))


def search_hld_demo() -> None:
    fused = rrf_fuse([["A", "B"], ["C", "v2", "v3", "v4", "A"]])
    print("rrf:", " ".join(f"{doc}={score:.6f}" for doc, score in fused[:3]))

    ann_order = [f"d{number:05d}" for number in range(10_000)]
    def eligible(doc_id: str) -> bool:
        return int(doc_id[1:]) % 33 == 32
    def exact() -> list[str]:
        return [doc_id for doc_id in ann_order if eligible(doc_id)]
    for label, need, fallback in (("page", 24, None), ("rerank", 100, exact),
                                  ("no-exact", 100, None)):
        result = bounded_filtered_search(ann_order, eligible, need, exact_filtered=fallback)
        print(f"filtered {label}: {result.strategy} hits={len(result.hits)} "
              f"examined={result.examined} eligible={result.eligible_found} "
              f"underfilled={result.underfilled}")

    gate = ProjectionGate()
    events = [
        ("inventory", (3, 918273), "S042", False), ("price", (1, 5120), "", False),
        ("catalog", (2, 88), "", False), ("catalog", (2, 90), "", False),
        ("catalog", (2, 89), "", False), ("price", (1, 5120), "", False),
        ("catalog", (2, 91), "", True), ("inventory", (3, 918300), "S042", False),
        ("catalog", (2, 95), "", False),
    ]
    steps = []
    for authority, version, scope, deleted in events:
        result = gate.apply("V123", authority, version, scope=scope, deleted=deleted)
        emitted = f"#{result.emitted_seq}" if result.emitted_seq else ""
        steps.append(f"{result.decision}/{result.state}{emitted}")
    print("gate:", " ".join(steps))

    hour, minute = 3600, 60
    rows = [(10 * hour, 10 * hour + 5 * minute, 4.1),
            (11 * hour, 11 * hour + 2 * minute, 4.3),
            (10 * hour + 30 * minute, 33 * hour, 3.2)]
    lookups = {"10:45": 10 * hour + 45 * minute, "11:01": 11 * hour + minute,
               "12:00": 12 * hour}
    print("as-of:", " ".join(f"{label}={as_of_value(rows, moment, 7 * 86_400)}"
                             for label, moment in lookups.items()))

    sketch = CountMinSketch(0.0001, math.exp(-5))
    print(f"count-min: width={sketch.width} depth={sketch.depth} "
          f"bytes={sketch.width * sketch.depth * 4} error_at_500k={0.0001 * 500_000:.0f}")
    heavy = SpaceSaving(4)
    for number in range(100):
        heavy.add("tv" if number % 5 in (0, 2) else f"q{number:02d}")
    print("space-saving:", " ".join(f"{key}={count}(err {error})"
                                    for key, count, error in heavy.top(2)))

    judged = [3, 3, 2, 1, 0]
    print(f"ndcg@3: R7={ndcg([3, 2, 0], judged, 3):.4f} R8={ndcg([3, 3, 0], judged, 3):.4f} "
          f"vector={ndcg([0, 3, 1], judged, 3):.4f}")
    print(f"vector recall@3={recall_at_k(['E', 'A', 'D'], ['E', 'A', 'D'], 3):.2f} "
          f"mrr={mean_reciprocal_rank([[2, 0], [0, 3], [1, 0, 2]]):.3f}")


if __name__ == "__main__":
    demos = {
        "coding": coding_demo,
        "notifications": notifications_demo,
        "limiter": limiter_demo,
        "ingestion": ingestion_demo,
        "search-hld": search_hld_demo,
    }
    parser = argparse.ArgumentParser(description="Local interview exercises; no external effects.")
    parser.add_argument("case", choices=demos)
    arguments = parser.parse_args()
    demos[arguments.case]()
