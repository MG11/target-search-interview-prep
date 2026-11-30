import argparse

from practice.algorithms import (
    TreeNode, decode_string, deserialize, group_anagrams, invert_tree,
    rotting_minutes, serialize, sort_colors, top_k_queries, valid_brackets, zigzag,
)
from practice.ingestion import ParseIssue, VersionedIndex, parse_events
from practice.notifications import Channel, NotificationService, RecordingSender
from practice.rate_limiter import TokenBucketLimiter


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


if __name__ == "__main__":
    demos = {
        "coding": coding_demo,
        "notifications": notifications_demo,
        "limiter": limiter_demo,
        "ingestion": ingestion_demo,
    }
    parser = argparse.ArgumentParser(description="Local interview exercises; no external effects.")
    parser.add_argument("case", choices=demos)
    arguments = parser.parse_args()
    demos[arguments.case]()
