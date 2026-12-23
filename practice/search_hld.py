"""Local teaching models for the round-3 search HLD answers.

Each primitive reproduces a worked example from ``round-03-search-hld``. Nothing
here talks to Kafka, a search engine, Redis or a network; state is in memory.
"""

from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
import hashlib
import math


def rrf_fuse(
    ranked_lists: Sequence[Sequence[str]],
    k: int = 60,
    weights: Sequence[float] | None = None,
    parent_of: Mapping[str, str] | None = None,
) -> list[tuple[str, float]]:
    """Weighted reciprocal rank fusion (H01): score = sum(weight / (k + rank)).

    Ranks are 1-based and a repeated ID keeps its best rank within a list.
    Ties break by ID ascending. With ``parent_of``, each parent keeps only its
    best-scoring variant.
    """
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")
    weights = [1.0] * len(ranked_lists) if weights is None else list(weights)
    if len(weights) != len(ranked_lists):
        raise ValueError("one weight per ranked list")
    if any(not math.isfinite(weight) or weight <= 0 for weight in weights):
        raise ValueError("weights must be finite and positive")
    scores: dict[str, float] = {}
    for ranking, weight in zip(ranked_lists, weights):
        seen: set[str] = set()
        for rank, doc_id in enumerate(ranking, 1):
            if doc_id not in seen:
                seen.add(doc_id)
                scores[doc_id] = scores.get(doc_id, 0.0) + weight / (k + rank)
    fused = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
    if parent_of is None:
        return fused
    parents: set[str] = set()
    collapsed = []
    for doc_id, score in fused:
        parent = parent_of.get(doc_id, doc_id)
        if parent not in parents:
            parents.add(parent)
            collapsed.append((doc_id, score))
    return collapsed


@dataclass(frozen=True)
class FilteredResult:
    hits: tuple[str, ...]
    strategy: str
    examined: int
    eligible_found: int
    underfilled: bool


def bounded_filtered_search(
    ann_order: Sequence[str],
    is_eligible: Callable[[str], bool],
    need: int,
    ladder: Sequence[int] = (100, 400, 1_600, 3_200),
    max_k_per_round: int = 4_000,
    exact_filtered: Callable[[], Iterable[str]] | None = None,
    has_time: Callable[[], bool] = lambda: True,
) -> FilteredResult:
    """Post-filter expansion for an engine without filter push-down (H02 path B).

    A round asking for k' candidates sees ``ann_order[:k']``; ``examined`` sums
    the candidates fetched across rounds. Ladder steps above the per-round cap
    are not run. When the ladder ends short, an optional exact filtered scorer
    runs if time remains; otherwise the result underfills. Every hit is
    re-checked with ``is_eligible``: the filter is never dropped or relaxed.
    """
    if type(need) is not int or need < 1:
        raise ValueError("need must be a positive integer")
    if type(max_k_per_round) is not int or max_k_per_round < 1:
        raise ValueError("max_k_per_round must be a positive integer")
    steps = list(ladder)
    if not steps or any(type(step) is not int or step < 1 for step in steps):
        raise ValueError("ladder must contain positive integers")
    if any(left >= right for left, right in zip(steps, steps[1:])):
        raise ValueError("ladder must be strictly increasing")
    examined = 0
    found: list[str] = []
    for asked in steps:
        if asked > max_k_per_round:
            break
        if not has_time():
            return FilteredResult(tuple(found[:need]), "bounded_expansion",
                                  examined, len(found), len(found) < need)
        candidates = ann_order[:asked]
        examined += len(candidates)
        found = [doc_id for doc_id in candidates if is_eligible(doc_id)]
        if len(found) >= need:
            return FilteredResult(tuple(found[:need]), "bounded_expansion",
                                  examined, len(found), False)
        if len(candidates) < asked:
            break
    if exact_filtered is not None and has_time():
        exact = [doc_id for doc_id in exact_filtered() if is_eligible(doc_id)]
        return FilteredResult(tuple(exact[:need]), "exact_filtered",
                              examined, len(exact), len(exact) < need)
    return FilteredResult(tuple(found[:need]), "bounded_expansion",
                          examined, len(found), len(found) < need)


Version = tuple[int, int]


@dataclass(frozen=True)
class GateResult:
    decision: str
    state: str
    emitted_seq: int | None


class ProjectionGate:
    """Per-authority version gates and projection state for one partition (H03).

    Versions are ``(epoch, version)`` per authority and scope, for example
    inventory per store. Equal versions are duplicates and lower versions are
    late; both are no-ops. Only the catalog creates, deletes or re-lists a
    variant, and its tombstone hides the variant from every other stream.
    Policy suppression and durable state are omitted from this local model.
    """

    def __init__(self) -> None:
        self._versions: dict[tuple[str, str, str], Version] = {}
        self._states: dict[str, str] = {}
        self._sequences: dict[str, int] = {}

    def state(self, variant_id: str) -> str:
        return self._states.get(variant_id, "ABSENT")

    def apply(
        self,
        variant_id: str,
        authority: str,
        version: Version,
        *,
        scope: str = "",
        deleted: bool = False,
    ) -> GateResult:
        if not variant_id or not authority:
            raise ValueError("variant_id and authority are required")
        if (not isinstance(version, tuple) or len(version) != 2
                or any(type(part) is not int or part < 0 for part in version)):
            raise ValueError("version must be a pair of nonnegative integers")
        if deleted and authority != "catalog":
            raise ValueError("only the catalog authority deletes variants")
        key = (variant_id, authority, scope)
        stored = self._versions.get(key)
        before = self.state(variant_id)
        if stored is not None and version <= stored:
            decision = "duplicate" if version == stored else "stale"
            return GateResult(decision, before, None)
        self._versions[key] = version
        if authority == "catalog":
            after = "TOMBSTONED" if deleted else "VISIBLE"
        else:
            after = "HELD" if before == "ABSENT" else before
        self._states[variant_id] = after
        if after == "VISIBLE" or (after == "TOMBSTONED" and before == "VISIBLE"):
            sequence = self._sequences.get(variant_id, 0) + 1
            self._sequences[variant_id] = sequence
            return GateResult("applied", after, sequence)
        return GateResult("applied", after, None)


def as_of_value(
    rows: Iterable[tuple[int, int, float]],
    impression_ts: int,
    ttl_s: int,
) -> float | None:
    """Point-in-time feature value without leakage (H06 invariant F1).

    ``rows`` are ``(event_ts, available_ts, value)`` for one entity and feature.
    A row is usable only if it happened and was available by the impression,
    and the chosen value must not be older than the TTL.
    """
    if ttl_s < 0:
        raise ValueError("ttl_s must be nonnegative")
    eligible = [row for row in rows
                if row[0] <= impression_ts and row[1] <= impression_ts]
    if not eligible:
        return None
    event_ts, _, value = max(eligible, key=lambda row: (row[0], row[1]))
    if impression_ts - event_ts > ttl_s:
        return None
    return value


class CountMinSketch:
    """Never undercounts; overcounts by at most epsilon * total with probability 1 - delta."""

    def __init__(self, epsilon: float, delta: float) -> None:
        if not 0 < epsilon < 1 or not 0 < delta < 1:
            raise ValueError("epsilon and delta must be in (0, 1)")
        self.width = math.ceil(math.e / epsilon)
        self.depth = math.ceil(round(math.log(1 / delta), 9))
        self.total = 0
        self._rows = [[0] * self.width for _ in range(self.depth)]

    def _columns(self, key: str) -> list[int]:
        data = key.encode("utf-8")
        return [
            int.from_bytes(hashlib.blake2b(data, digest_size=8,
                                           salt=row.to_bytes(16, "big")).digest(), "big")
            % self.width
            for row in range(self.depth)
        ]

    def add(self, key: str, count: int = 1) -> None:
        if type(count) is not int or count < 1:
            raise ValueError("count must be a positive integer")
        for row, column in enumerate(self._columns(key)):
            self._rows[row][column] += count
        self.total += count

    def estimate(self, key: str) -> int:
        return min(self._rows[row][column] for row, column in enumerate(self._columns(key)))


class SpaceSaving:
    """Bounded heavy hitters: every key seen more than total / capacity times is kept.

    A kept key's count overestimates its true frequency by at most its error.
    """

    def __init__(self, capacity: int) -> None:
        if type(capacity) is not int or capacity < 1:
            raise ValueError("capacity must be a positive integer")
        self.capacity = capacity
        self.total = 0
        self._counts: dict[str, int] = {}
        self._errors: dict[str, int] = {}

    def add(self, key: str) -> None:
        self.total += 1
        if key in self._counts:
            self._counts[key] += 1
            return
        if len(self._counts) < self.capacity:
            self._counts[key], self._errors[key] = 1, 0
            return
        victim = min(self._counts, key=lambda item: (self._counts[item], item))
        floor = self._counts.pop(victim)
        del self._errors[victim]
        self._counts[key], self._errors[key] = floor + 1, floor

    def top(self, n: int) -> list[tuple[str, int, int]]:
        """Return up to n ``(key, count, error)`` rows, highest count first."""
        rows = ((key, count, self._errors[key]) for key, count in self._counts.items())
        return sorted(rows, key=lambda row: (-row[1], row[0]))[:n]


def _check_k(k: int) -> None:
    if type(k) is not int or k < 1:
        raise ValueError("k must be a positive integer")


def dcg(grades: Sequence[int], k: int) -> float:
    _check_k(k)
    return sum((2 ** grade - 1) / math.log2(index + 2)
               for index, grade in enumerate(grades[:k]))


def ndcg(ranked_grades: Sequence[int], judged_grades: Sequence[int], k: int) -> float:
    ideal = dcg(sorted(judged_grades, reverse=True), k)
    return dcg(ranked_grades, k) / ideal if ideal else 0.0


def reciprocal_rank(grades: Sequence[int], threshold: int = 2) -> float:
    for index, grade in enumerate(grades):
        if grade >= threshold:
            return 1.0 / (index + 1)
    return 0.0


def mean_reciprocal_rank(rankings: Sequence[Sequence[int]], threshold: int = 2) -> float:
    if not rankings:
        raise ValueError("at least one ranking is required")
    return sum(reciprocal_rank(grades, threshold) for grades in rankings) / len(rankings)


def recall_at_k(approximate: Sequence[str], exact: Sequence[str], k: int) -> float:
    """ANN fidelity: overlap with exact top-k. An empty exact set counts as 1.0."""
    _check_k(k)
    truth = set(exact[:k])
    if not truth:
        return 1.0
    return len(set(approximate[:k]) & truth) / len(truth)
