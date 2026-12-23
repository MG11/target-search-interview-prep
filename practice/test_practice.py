from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from itertools import product
import math
from threading import Event
import unittest

from practice.algorithms import (
    TreeNode, decode_string, deserialize, group_anagrams, invert_tree,
    rotting_minutes, serialize, sort_colors, top_k_queries, valid_brackets, zigzag,
)
from practice.ingestion import ParseIssue, ProductEvent, VersionedIndex, parse_events
from practice.notifications import Channel, NotificationService, RecordingSender, State
from practice.rate_limiter import LimiterCapacityError, TokenBucketLimiter
from practice.search_hld import (
    CountMinSketch, ProjectionGate, SpaceSaving, as_of_value, bounded_filtered_search, dcg,
    mean_reciprocal_rank, ndcg, recall_at_k, reciprocal_rank, rrf_fuse,
)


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


class SearchHldTests(unittest.TestCase):
    ANN_ORDER = [f"d{number:05d}" for number in range(10_000)]

    @staticmethod
    def eligible(doc_id):
        return int(doc_id[1:]) % 33 == 32

    def exact(self):
        return [doc_id for doc_id in self.ANN_ORDER if self.eligible(doc_id)]

    def test_rrf_worked_example_ties_duplicates_and_collapse(self):
        lists = [["A", "B"], ["C", "v2", "v3", "v4", "A"]]
        fused = rrf_fuse(lists)
        self.assertEqual([doc for doc, _ in fused[:3]], ["A", "C", "B"])
        self.assertAlmostEqual(fused[0][1], 1 / 61 + 1 / 65)
        self.assertEqual(fused[2:4], [("B", 1 / 62), ("v2", 1 / 62)])
        self.assertEqual(rrf_fuse([["A", "A", "B"]]), [("A", 1 / 61), ("B", 1 / 63)])
        self.assertAlmostEqual(dict(rrf_fuse([["A"], ["B"]], weights=[1, 0.5]))["B"], 0.5 / 61)
        collapsed = rrf_fuse(lists, parent_of={"A": "P1", "C": "P1"})
        self.assertEqual([doc for doc, _ in collapsed], ["A", "B", "v2", "v3", "v4"])
        for kwargs in ({"k": 0}, {"k": True}, {"weights": [1]}, {"weights": [1, 0]},
                       {"weights": [1, math.nan]}):
            with self.assertRaises(ValueError):
                rrf_fuse(lists, **kwargs)

    def test_bounded_expansion_ladder_fallback_and_underfill(self):
        page = bounded_filtered_search(self.ANN_ORDER, self.eligible, 24)
        self.assertEqual((page.strategy, len(page.hits), page.examined, page.eligible_found,
                          page.underfilled), ("bounded_expansion", 24, 2_100, 48, False))
        rerank = bounded_filtered_search(self.ANN_ORDER, self.eligible, 100,
                                         exact_filtered=lambda: ["d00000", *self.exact()])
        self.assertEqual((rerank.strategy, len(rerank.hits), rerank.examined,
                          rerank.eligible_found, rerank.underfilled),
                         ("exact_filtered", 100, 5_300, 303, False))
        short = bounded_filtered_search(self.ANN_ORDER, self.eligible, 100)
        self.assertEqual((short.strategy, len(short.hits), short.examined, short.underfilled),
                         ("bounded_expansion", 96, 5_300, True))
        for result in (page, rerank, short):
            self.assertTrue(all(self.eligible(doc_id) for doc_id in result.hits))

    def test_bounded_expansion_deadline_cap_exhaustion_and_validation(self):
        ticks = iter([True, True, False])

        def exact_must_not_run():
            raise AssertionError("no exact fallback after the deadline")

        late = bounded_filtered_search(self.ANN_ORDER, self.eligible, 100,
                                       exact_filtered=exact_must_not_run,
                                       has_time=lambda: next(ticks))
        self.assertEqual((len(late.hits), late.examined, late.underfilled), (12, 500, True))
        capped = bounded_filtered_search(self.ANN_ORDER, self.eligible, 100, max_k_per_round=1_000)
        self.assertEqual((len(capped.hits), capped.examined, capped.underfilled), (12, 500, True))
        small = bounded_filtered_search(self.ANN_ORDER[:150], self.eligible, 10)
        self.assertEqual((len(small.hits), small.examined, small.underfilled), (4, 250, True))
        for kwargs in ({"need": 0}, {"need": 5, "ladder": ()}, {"need": 5, "ladder": (400, 100)},
                       {"need": 5, "ladder": (100, 100)}, {"need": 5, "max_k_per_round": 0}):
            with self.assertRaises(ValueError):
                bounded_filtered_search(self.ANN_ORDER, self.eligible, **kwargs)

    def test_gate_out_of_order_streams_match_h03(self):
        gate = ProjectionGate()
        events = [
            ("inventory", (3, 918273), "S042", False, ("applied", "HELD", None)),
            ("price", (1, 5120), "", False, ("applied", "HELD", None)),
            ("catalog", (2, 88), "", False, ("applied", "VISIBLE", 1)),
            ("catalog", (2, 90), "", False, ("applied", "VISIBLE", 2)),
            ("catalog", (2, 89), "", False, ("stale", "VISIBLE", None)),
            ("price", (1, 5120), "", False, ("duplicate", "VISIBLE", None)),
            ("catalog", (2, 91), "", True, ("applied", "TOMBSTONED", 3)),
            ("inventory", (3, 918300), "S042", False, ("applied", "TOMBSTONED", None)),
            ("catalog", (2, 95), "", False, ("applied", "VISIBLE", 4)),
        ]
        for authority, version, scope, deleted, expected in events:
            result = gate.apply("V123", authority, version, scope=scope, deleted=deleted)
            self.assertEqual((result.decision, result.state, result.emitted_seq), expected)

    def test_gate_tombstone_dominance_scopes_and_validation(self):
        gate = ProjectionGate()
        self.assertEqual(gate.state("V9"), "ABSENT")
        self.assertIsNone(gate.apply("V9", "catalog", (2, 91), deleted=True).emitted_seq)
        self.assertEqual(gate.apply("V9", "catalog", (2, 88)).decision, "stale")
        self.assertEqual(gate.apply("V9", "catalog", (2, 91), deleted=True).decision, "duplicate")
        self.assertEqual(gate.apply("V9", "price", (1, 1)).state, "TOMBSTONED")
        self.assertEqual(gate.apply("V9", "inventory", (3, 10), scope="S042").decision, "applied")
        self.assertEqual(gate.apply("V9", "inventory", (3, 5), scope="S043").decision, "applied")
        self.assertEqual(gate.apply("V9", "inventory", (3, 5), scope="S042").decision, "stale")
        relisted = gate.apply("V9", "catalog", (3, 0))
        self.assertEqual((relisted.state, relisted.emitted_seq), ("VISIBLE", 1))
        for args, kwargs in ((("price", (4, 1)), {"deleted": True}), (("price", (1,)), {}),
                             (("price", (-1, 2)), {}), (("price", (1, True)), {}),
                             (("price", [5, 1]), {}), (("", (5, 1)), {})):
            with self.assertRaises(ValueError):
                gate.apply("V9", *args, **kwargs)

    def test_as_of_excludes_late_backfill_and_applies_ttl(self):
        hour, minute, week = 3_600, 60, 7 * 86_400
        rows = [(10 * hour, 10 * hour + 5 * minute, 4.1),
                (11 * hour, 11 * hour + 2 * minute, 4.3),
                (10 * hour + 30 * minute, 33 * hour, 3.2)]
        self.assertEqual(as_of_value(rows, 10 * hour + 45 * minute, week), 4.1)
        self.assertEqual(as_of_value(rows, 11 * hour + minute, week), 4.1)
        self.assertEqual(as_of_value(rows, 12 * hour, week), 4.3)
        self.assertEqual(as_of_value(rows, 33 * hour + 30 * minute, week), 4.3)
        self.assertIsNone(as_of_value(rows, 10 * hour + 4 * minute, week))
        self.assertIsNone(as_of_value(rows, 12 * hour, 30 * minute))
        with self.assertRaises(ValueError):
            as_of_value(rows, 12 * hour, -1)

    def test_count_min_dimensions_and_never_undercounts(self):
        sketch = CountMinSketch(0.0001, math.exp(-5))
        self.assertEqual((sketch.width, sketch.depth), (27_183, 5))
        self.assertEqual(CountMinSketch(0.00001, math.exp(-5)).width, 271_829)
        small = CountMinSketch(0.05, 0.01)
        truth = Counter(f"q{number * number % 300}" for number in range(2_000))
        for key, count in truth.items():
            small.add(key, count)
        self.assertEqual(small.total, 2_000)
        self.assertTrue(all(small.estimate(key) >= count for key, count in truth.items()))
        for epsilon, delta in ((0, 0.1), (0.1, 1), (1, 0.1)):
            with self.assertRaises(ValueError):
                CountMinSketch(epsilon, delta)
        with self.assertRaises(ValueError):
            small.add("q1", 0)

    def test_space_saving_guarantee_and_error_bound(self):
        heavy = SpaceSaving(4)
        stream = ["tv" if number % 10 in (0, 2, 4, 6) else
                  "lego" if number % 10 in (1, 3, 5) else f"q{number}"
                  for number in range(100)]
        for key in stream:
            heavy.add(key)
        truth = Counter(stream)
        kept = {key: (count, error) for key, count, error in heavy.top(4)}
        self.assertEqual(heavy.total, 100)
        self.assertLessEqual({"tv", "lego"}, set(kept))
        for key, (count, error) in kept.items():
            self.assertLessEqual(count - error, truth[key])
            self.assertLessEqual(truth[key], count)
        self.assertEqual(heavy.top(1), [("tv", 40, 0)])
        with self.assertRaises(ValueError):
            SpaceSaving(0)

    def test_ranking_metrics_worked_examples_and_bounds(self):
        judged = [3, 3, 2, 1, 0]
        self.assertAlmostEqual(dcg([3, 2, 0], 3), 8.8928, places=4)
        self.assertEqual([round(ndcg(grades, judged, 3), 4) for grades in
                          ([3, 2, 0], [3, 3, 0], [0, 3, 1])], [0.6885, 0.8839, 0.3806])
        self.assertEqual(ndcg([0, 0], [0, 0], 2), 0.0)
        self.assertAlmostEqual(mean_reciprocal_rank([[2, 0], [0, 3], [1, 0, 2]]), 11 / 18)
        self.assertEqual(reciprocal_rank([1, 1, 0]), 0.0)
        self.assertAlmostEqual(recall_at_k(["E", "A", "X"], ["E", "A", "D"], 3), 2 / 3)
        self.assertEqual(recall_at_k(["A", "B"], ["A"], 3), 1.0)
        self.assertEqual(recall_at_k([], [], 3), 1.0)
        for call in (lambda: dcg([3], 0), lambda: recall_at_k([], [], True),
                     lambda: mean_reciprocal_rank([])):
            with self.assertRaises(ValueError):
                call()


if __name__ == "__main__":
    unittest.main()
