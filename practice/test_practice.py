from concurrent.futures import ThreadPoolExecutor
from itertools import product
from threading import Event
import unittest

from practice.algorithms import (
    TreeNode, decode_string, deserialize, group_anagrams, invert_tree,
    rotting_minutes, serialize, sort_colors, top_k_queries, valid_brackets, zigzag,
)
from practice.ingestion import ParseIssue, ProductEvent, VersionedIndex, parse_events
from practice.notifications import Channel, NotificationService, RecordingSender, State
from practice.rate_limiter import LimiterCapacityError, TokenBucketLimiter
from practice.partition_progress import PartitionProgress


class AlgorithmTests(unittest.TestCase):
    def test_rotting_multiple_sources_and_nonmutation(self):
        grid = [[2, 1, 1], [1, 1, 0], [0, 1, 1]]
        original = [row[:] for row in grid]
        self.assertEqual(rotting_minutes(grid), 4)
        self.assertEqual(grid, original)
        self.assertEqual(rotting_minutes([[2, 1, 1, 1, 2]]), 2)

    def test_rotting_unreachable_and_empty(self):
        self.assertEqual(rotting_minutes([[2, 1, 1], [0, 1, 1], [1, 0, 1]]), -1)
        self.assertEqual(rotting_minutes([[1]]), -1)
        for grid in ([], [[]], [[0]], [[2]]):
            self.assertEqual(rotting_minutes(grid), 0)

    def test_rotting_invalid(self):
        for grid in ([[1], [1, 2]], [[3]], [[True]]):
            with self.assertRaises(ValueError):
                rotting_minutes(grid)

    def test_zigzag_levels_and_sparse(self):
        tree = TreeNode(1, TreeNode(2, TreeNode(4), TreeNode(5)),
                        TreeNode(3, TreeNode(6), TreeNode(7)))
        self.assertEqual(zigzag(tree), [[1], [3, 2], [4, 5, 6, 7]])
        self.assertEqual(zigzag(None), [])
        self.assertEqual(zigzag(TreeNode(1, right=TreeNode(2))), [[1], [2]])

    def test_anagrams_multiplicity_and_contract(self):
        self.assertEqual(group_anagrams(["eat", "tea", "tan", "ate", "nat", "bat"]),
                         [["eat", "tea", "ate"], ["tan", "nat"], ["bat"]])
        self.assertEqual(group_anagrams(["", "", "a", "aa", "A"]),
                         [["", ""], ["a"], ["aa"], ["A"]])

    def test_decode_nested_and_adjacent(self):
        self.assertEqual(decode_string("3[a2[c]]"), "accaccacc")
        self.assertEqual(decode_string("2[ab]c12[x]"), "ababc" + "x" * 12)
        self.assertEqual(decode_string("3[]"), "")
        self.assertEqual(decode_string(""), "")

    def test_decode_invalid_and_bound(self):
        for text in ("[a]", "0[a]", "2[a", "a]", "3a", "2[3]", "a!"):
            with self.assertRaises(ValueError):
                decode_string(text)
        self.assertEqual(decode_string("2[ab]", 4), "abab")
        with self.assertRaises(ValueError):
            decode_string("2[abc]", 5)
        with self.assertRaises(ValueError):
            decode_string("100[a]", 10)

    def test_codec_roundtrip_and_shape(self):
        for tree in (None, TreeNode(-1), TreeNode(2, right=TreeNode(2)),
                     TreeNode(1, TreeNode(-2), TreeNode(3))):
            encoded = serialize(tree)
            self.assertEqual(serialize(deserialize(encoded)), encoded)

    def test_codec_deep_and_invalid(self):
        tree = TreeNode(0)
        cursor = tree
        for i in range(1, 1500):
            cursor.right = TreeNode(i)
            cursor = cursor.right
        self.assertEqual(serialize(deserialize(serialize(tree))), serialize(tree))
        for text in ("", "1,#", "1,#,#,2", "#,#", "x,#,#", "1,,#"):
            with self.assertRaises(ValueError):
                deserialize(text)

    def test_invert_twice_and_sparse(self):
        self.assertIsNone(invert_tree(None))
        tree = TreeNode(1, right=TreeNode(2, TreeNode(3)))
        original = serialize(tree)
        self.assertEqual(serialize(invert_tree(tree)), "1,2,#,3,#,#,#")
        self.assertEqual(serialize(invert_tree(tree)), original)

    def test_colors_exhaustive_short_inputs(self):
        for length in range(6):
            for values in product((0, 1, 2), repeat=length):
                actual = list(values)
                sort_colors(actual)
                self.assertEqual(actual, sorted(values))
        values = [2, True, 0]
        with self.assertRaises(ValueError):
            sort_colors(values)
        self.assertEqual(values, [2, True, 0])

    def test_brackets_order_and_invalid(self):
        for text in ("", "()", "{[()]}"):
            self.assertTrue(valid_brackets(text))
        for text in (")(", "([)]", "{{"):
            self.assertFalse(valid_brackets(text))
        with self.assertRaises(ValueError):
            valid_brackets("a")

    def test_topk_ties_and_bounds(self):
        words = ["shoe", "bag", "shoe", "bag", "coat"]
        self.assertEqual(top_k_queries(words, 2), ["bag", "shoe"])
        self.assertEqual(top_k_queries(words, 10), ["bag", "shoe", "coat"])
        self.assertEqual(top_k_queries([], 2), [])
        self.assertEqual(top_k_queries(words, 0), [])
        for k in (-1, True):
            with self.assertRaises(ValueError):
                top_k_queries(words, k)


class IngestionTests(unittest.TestCase):
    def test_parse_issues_continue_and_explicit_delete(self):
        rows = ['{"id":"p","version":1,"title":"Shoe"}', "", "broken",
                '{"id":"p","version":2,"title":null}']
        self.assertEqual(list(parse_events(rows)), [
            ProductEvent("p", 1, "Shoe"), ParseIssue(3, "invalid JSON"),
            ProductEvent("p", 2, None),
        ])

    def test_parse_invalid_shapes_and_types(self):
        rows = ['[]', '{"id":"p","version":1}',
                '{"id":"p","version":true,"title":"x"}',
                '{"id":"p","version":-1,"title":"x"}',
                '{"id":"","version":1,"title":"x"}',
                '{"id":"p","version":1,"title":23}']
        results = list(parse_events(rows))
        self.assertTrue(all(isinstance(item, ParseIssue) for item in results))
        self.assertEqual([item.line_number for item in results], list(range(1, 7)))

    def test_stream_io_failure_propagates(self):
        def failed_stream():
            yield '{"id":"p","version":1,"title":"x"}'
            raise OSError("read failed")
        iterator = parse_events(failed_stream())
        self.assertEqual(next(iterator), ProductEvent("p", 1, "x"))
        with self.assertRaises(OSError):
            next(iterator)

    def test_replay_delete_and_later_recreation(self):
        index = VersionedIndex()
        self.assertTrue(index.apply(ProductEvent("p", 3, None)))
        self.assertFalse(index.apply(ProductEvent("p", 2, "stale")))
        self.assertFalse(index.apply(ProductEvent("p", 3, None)))
        self.assertIsNone(index.get("p"))
        self.assertTrue(index.apply(ProductEvent("p", 4, "new")))
        self.assertEqual(index.get("p"), ProductEvent("p", 4, "new"))

    def test_concurrent_versions_do_not_regress(self):
        index = VersionedIndex()
        events = [ProductEvent("p", version, str(version)) for version in range(100)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(index.apply, reversed(events)))
        self.assertEqual(index.get("p"), ProductEvent("p", 99, "99"))

    def test_equal_source_version_conflict_is_not_silently_discarded(self):
        index = VersionedIndex()
        index.apply(ProductEvent("p", 7, "original"))
        with self.assertRaisesRegex(ValueError, "conflicting payload"):
            index.apply(ProductEvent("p", 7, None))
        self.assertEqual(index.get("p"), ProductEvent("p", 7, "original"))


class PartitionProgressTests(unittest.TestCase):
    def test_out_of_order_completion_cannot_skip_unfinished_record(self):
        progress = PartitionProgress(epoch=3, next_offset=10)
        for offset in (10, 11, 12):
            progress.delivered(offset)
        self.assertEqual(progress.complete(12, 3), 10)
        self.assertEqual(progress.complete(10, 3), 11)
        self.assertEqual(progress.complete(11, 3), 13)

    def test_actual_delivered_offsets_can_have_gaps(self):
        progress = PartitionProgress(epoch=1, next_offset=10)
        for offset in (10, 12, 17):
            progress.delivered(offset)
        self.assertEqual(progress.complete(17, 1), 10)
        self.assertEqual(progress.complete(12, 1), 10)
        self.assertEqual(progress.complete(10, 1), 18)

    def test_stale_worker_and_unknown_completion_never_advance(self):
        progress = PartitionProgress(epoch=4, next_offset=20)
        progress.delivered(20)
        for offset, epoch in ((20, 3), (21, 4), (True, 4)):
            with self.assertRaises(ValueError):
                progress.complete(offset, epoch)
        self.assertEqual(progress.next_offset, 20)
        self.assertEqual(progress.complete(20, 4), 21)

    def test_duplicate_completion_while_blocked_and_invalid_delivery(self):
        progress = PartitionProgress(epoch=2, next_offset=8)
        progress.delivered(8)
        progress.delivered(9)
        self.assertEqual(progress.complete(9, 2), 8)
        self.assertEqual(progress.complete(9, 2), 8)
        for offset in (9, 7, True):
            with self.assertRaises(ValueError):
                progress.delivered(offset)
        self.assertEqual(progress.complete(8, 2), 10)


class LimiterTests(unittest.TestCase):
    def make_limiter(self, capacity=2, rate=1.0, max_keys=10):
        self.now = 0.0
        return TokenBucketLimiter(capacity, rate, max_keys, clock=lambda: self.now)

    def test_burst_refill_and_idle_cap(self):
        limiter = self.make_limiter()
        self.assertTrue(limiter.allow("a", 2))
        self.assertFalse(limiter.allow("a"))
        self.now = 0.5
        self.assertFalse(limiter.allow("a"))
        self.now = 1.0
        self.assertTrue(limiter.allow("a"))
        self.now = 100.0
        self.assertTrue(limiter.allow("a", 2))
        self.assertFalse(limiter.allow("a"))

    def test_keys_and_safe_cleanup(self):
        limiter = self.make_limiter(max_keys=1)
        self.assertTrue(limiter.allow("a", 2))
        with self.assertRaises(LimiterCapacityError):
            limiter.allow("b")
        self.now = 1.0
        self.assertEqual(limiter.prune(), 0)
        self.now = 2.0
        self.assertEqual(limiter.prune(), 1)
        self.assertTrue(limiter.allow("b", 2))

    def test_independent_keys_and_concurrent_limit(self):
        limiter = self.make_limiter(capacity=10)
        with ThreadPoolExecutor(max_workers=8) as pool:
            outcomes = list(pool.map(lambda _: limiter.allow("a"), range(100)))
        self.assertEqual(sum(outcomes), 10)
        self.assertTrue(limiter.allow("b", 10))

    def test_invalid_config_and_cost(self):
        for capacity, rate, maximum in ((0, 1, 1), (True, 1, 1),
                                       (1, 0, 1), (1, float("inf"), 1),
                                       (1, float("nan"), 1), (1, True, 1),
                                       (1, "bad", 1), (1, None, 1), (1, 1, 0)):
            with self.assertRaises(ValueError):
                TokenBucketLimiter(capacity, rate, maximum)
        limiter = self.make_limiter()
        for cost in (0, -1, 3, True):
            with self.assertRaises(ValueError):
                limiter.allow("a", cost)
        with self.assertRaises(ValueError):
            limiter.allow("")

    def test_backward_or_nonfinite_clock_fails(self):
        limiter = self.make_limiter()
        self.assertTrue(limiter.allow("a"))
        self.now = -1.0
        with self.assertRaises(ValueError):
            limiter.allow("a")
        self.now = float("nan")
        with self.assertRaises(ValueError):
            limiter.prune()
        self.now = True
        with self.assertRaises(ValueError):
            limiter.allow("a")


class NotificationTests(unittest.TestCase):
    def make_service(self, sender=None, max_attempts=3):
        sender = sender if sender is not None else RecordingSender()
        return NotificationService(
            {Channel.EMAIL: sender}, {"order:v1": "Order {id} accepted"},
            {"sandbox": frozenset({Channel.EMAIL})}, max_attempts,
        ), sender

    def submit(self, service, key="one", recipient="sandbox", variables=None):
        return service.submit(key, recipient, Channel.EMAIL, "order:v1",
                              variables if variables is not None else {"id": "42"})

    def test_idempotency_and_payload_copy(self):
        service, sender = self.make_service()
        variables = {"id": "42"}
        first = self.submit(service, variables=variables)
        variables["id"] = "changed"
        self.assertEqual(first.intent.variables, (("id", "42"),))
        self.assertEqual(self.submit(service), first)
        with self.assertRaises(ValueError):
            self.submit(service, variables={"id": "43"})
        self.assertEqual(service.dispatch("one").state, State.ACCEPTED)
        service.dispatch("one")
        self.assertEqual(sender.calls, 1)

    def test_preferences_and_validation(self):
        service, sender = self.make_service()
        self.submit(service, recipient="no-consent")
        self.assertEqual(service.dispatch("one").state, State.SUPPRESSED)
        self.assertEqual(sender.calls, 0)
        with self.assertRaises(ValueError):
            self.submit(service, key="bad", variables={})
        with self.assertRaises(ValueError):
            service.submit("bad", "sandbox", Channel.SMS, "order:v1", {"id": "42"})
        with self.assertRaises(KeyError):
            service.get("absent")
        for key, recipient in ((1, "sandbox"), ("bad", 1)):
            with self.assertRaises(ValueError):
                self.submit(service, key=key, recipient=recipient)
        with self.assertRaises(ValueError):
            service.submit("bad", "sandbox", Channel.EMAIL, "order:v1", [])

    def test_unknown_never_blindly_retries(self):
        service, sender = self.make_service(RecordingSender(["uncertain"]))
        self.submit(service)
        self.assertEqual(service.dispatch("one").state, State.UNKNOWN)
        self.assertEqual(service.dispatch("one").state, State.UNKNOWN)
        with self.assertRaises(ValueError):
            service.retry_known_failure("one")
        self.assertEqual(sender.calls, 1)

    def test_known_retry_and_permanent_failure(self):
        service, sender = self.make_service(RecordingSender(["retryable", "accept"]))
        self.submit(service)
        self.assertEqual(service.dispatch("one").state, State.FAILED)
        service.retry_known_failure("one")
        self.assertEqual(service.dispatch("one").state, State.ACCEPTED)
        self.assertEqual(sender.calls, 2)
        other, _ = self.make_service(RecordingSender(["reject"]))
        self.submit(other)
        self.assertEqual(other.dispatch("one").state, State.FAILED)
        with self.assertRaises(ValueError):
            other.retry_known_failure("one")

    def test_attempt_cap(self):
        service, sender = self.make_service(
            RecordingSender(["retryable", "retryable"]), max_attempts=2,
        )
        self.submit(service)
        service.dispatch("one")
        service.retry_known_failure("one")
        service.dispatch("one")
        with self.assertRaises(ValueError):
            service.retry_known_failure("one")
        self.assertEqual(sender.calls, 2)

    def test_inflight_claim_does_not_hold_lock_or_duplicate_send(self):
        entered, release = Event(), Event()

        class BlockingSender(RecordingSender):
            def send(self, key, recipient, body):
                entered.set()
                if not release.wait(2):
                    raise RuntimeError("test release timed out")
                return super().send(key, recipient, body)

        service, sender = self.make_service(BlockingSender())
        self.submit(service)
        with ThreadPoolExecutor(max_workers=2) as pool:
            future = pool.submit(service.dispatch, "one")
            try:
                self.assertTrue(entered.wait(2))
                second = pool.submit(service.dispatch, "one").result(timeout=2)
                self.assertEqual(second.state, State.SENDING)
            finally:
                release.set()
            self.assertEqual(future.result(timeout=2).state, State.ACCEPTED)
        self.assertEqual(sender.calls, 1)


if __name__ == "__main__":
    unittest.main()
