#!/usr/bin/env python3
"""Render the Round 3 left-to-right diagrams from one data source.

Outputs, all written next to this script:

- ``<stem>.svg``: editable SVG in the repository's diagram style
- ``<stem>.png``: 1600 px wide PNG rendered by headless Chrome or Chromium
- ``text-diagrams.md``: text companions generated from the same specs

Run from the repository root::

    python3 round-03-search-hld/diagrams/render_diagrams.py            # SVG, text, PNG
    python3 round-03-search-hld/diagrams/render_diagrams.py --no-png   # SVG and text only
    python3 round-03-search-hld/diagrams/render_diagrams.py --check    # verify outputs

PNG export needs Chrome or Chromium. Set ``CHROME`` to the binary when it is
not on ``PATH``. Every text line is width-checked with Arial metrics before
anything is written, so a box can't silently overflow. Standard library only.
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree
from xml.sax.saxutils import escape

OUT_DIR = Path(__file__).resolve().parent
WIDTH = 1600
MARGIN = 30
GAP = 45
PAD = 15
MIN_BOX = 150
MIN_HEIGHT = 600
LINE_PITCH = 25
DISCLAIMER = (
    "Original interview design. All traffic, policies and technologies are "
    "assumptions, not Target internals."
)
COLORS = {
    "green": ("#eef8ef", "#5f8865"),
    "blue": ("#eaf2ff", "#5479ab"),
    "amber": ("#fff5df", "#a58545"),
}
ARROW = "#506078"
INK = "#172b4d"

# Helvetica/Arial advance widths in 1/1000 em for ASCII 32-126.
_REGULAR = (
    "278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 "
    "667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 "
    "722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 "
    "556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 "
    "333 500 278 556 500 722 500 500 500 334 260 334 584"
)
_BOLD = (
    "278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 "
    "556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 "
    "722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 "
    "722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 "
    "556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 "
    "389 556 333 611 556 778 556 556 500 389 280 389 584"
)
REGULAR = {chr(32 + i): int(w) for i, w in enumerate(_REGULAR.split())}
BOLD = {chr(32 + i): int(w) for i, w in enumerate(_BOLD.split())}
WIDE = {"→": 1000, "—": 1000, "…": 1000, "≤": 584, "≥": 584, "≈": 584,
        "×": 584, "·": 278, "–": 556, "σ": 600}
SAFETY = 1.04


def text_width(text: str, size: float, bold: bool = False) -> float:
    table = BOLD if bold else REGULAR
    units = sum(table.get(ch, WIDE.get(ch, 1000)) for ch in text)
    return units * size / 1000 * SAFETY


@dataclass(frozen=True)
class Box:
    lines: tuple[str, ...]

    @property
    def height(self) -> int:
        return 15 + LINE_PITCH * len(self.lines)

    def natural_width(self) -> float:
        widths = [text_width(line, 18, bold=(i == 0)) for i, line in enumerate(self.lines)]
        return max(widths) + 2 * PAD


@dataclass(frozen=True)
class Stack:
    boxes: tuple[Box, ...]

    @property
    def height(self) -> int:
        return sum(box.height for box in self.boxes) + 10 * (len(self.boxes) - 1)

    def natural_width(self) -> float:
        return max(box.natural_width() for box in self.boxes)


@dataclass(frozen=True)
class Lane:
    heading: str
    color: str
    slots: tuple
    arrows: bool = True
    note: str = ""


@dataclass(frozen=True)
class Diagram:
    stem: str
    answer: str
    section: str
    title: str
    subtitle: str
    lanes: tuple[Lane, ...]


def B(*lines: str) -> Box:
    if not 1 <= len(lines) <= 3:
        raise ValueError(f"a box needs 1-3 lines: {lines}")
    return Box(tuple(lines))


def S(*boxes: Box) -> Stack:
    if len(boxes) < 2:
        raise ValueError("a stack needs at least two boxes")
    return Stack(tuple(boxes))


def L(heading: str, color: str, *slots, arrows: bool = True, note: str = "") -> Lane:
    return Lane(heading, color, tuple(slots), arrows, note)


ARCH = "8-high-level-architecture"
SEQ = "10-critical-request-sequence"
SEQ_NOTE = (
    "Practice walkthrough of the answer's section 10. Example data, times and "
    "thresholds are assumptions, not Target internals."
)

DIAGRAMS: list[Diagram] = [
    Diagram(
        "h01-hybrid-search-architecture", "H01-hybrid-product-search.md", ARCH,
        "H01 hybrid product search: three retrieval branches, one deadline",
        DISCLAIMER,
        (
            L("Serving: route by query type, retrieve in parallel, fuse, rerank", "green",
              B("Client / edge", "Query, filters, store", "Deadline = now + 200 ms"),
              B("Search API + QU", "Route: id, keyword, semantic", "Filter AST, entity guard"),
              S(B("Identifier lookup", "TCIN / UPC term query"),
                B("Lexical BM25, 8 shards", "Top 300 per shard"),
                B("Encoder + filtered ANN", "Encoder 12 ms; k = 200")),
              B("Fusion", "Weighted RRF, k = 60", "Dedup, collapse parents"),
              B("Rerank top 200", "30 ms, else fused_order", "Facets, sort, cursor"),
              note="Every branch queries the index generation below. No request-path call "
                   "reaches Kafka or an authority."),
            L("Data: authorities to a versioned index generation (H03)", "blue",
              B("Authorities", "Catalog, price, inventory", "Policy: recalls, markets"),
              B("Kafka: outbox + CDC", "Keyed by variant_id", "Replayable history"),
              S(B("Version-aware indexer", "Per-authority versions"),
                B("Embedding pipeline", "Vectors + model_version")),
              B("Index generation", "Postings, doc values, HNSW", "Eligibility bitmaps")),
            L("Operations and control", "amber",
              B("Result + cursor caches", "Key: query, policy, manifest"),
              B("Rules and synonyms", "Versioned, reviewed config"),
              B("Experiment assignment", "Manifest per arm (H08)"),
              B("Telemetry and SLIs", "lexical_only rate, p99"),
              arrows=False),
        ),
    ),
    Diagram(
        "h01-hybrid-search-sequence", "H01-hybrid-product-search.md", SEQ,
        "H01 hybrid search request: route, fuse and degrade, left to right",
        SEQ_NOTE,
        (
            L("A. Normal request: comfy couch for small apartment", "green",
              B("1. Parse and route", "5 descriptive tokens", "Semantic-weighted hybrid"),
              B("2. Retrieve in parallel", "BM25: couch, sofa synonym", "ANN: loveseats as well"),
              B("3. RRF, k = 60", "A 0.031778", "C 0.016393, B 0.016129"),
              B("4. Order A, C, B", "Ties break by variant_id", "Collapse by parent_id"),
              B("5. Rerank and respond", "Top 200 within 30 ms", "mode=hybrid")),
            L("B. Other routes chosen by query understanding", "blue",
              B("TCIN 12345678", "Identifier route", "Rank 1; ANN never called"),
              B("iphone 15 case", "Keyword-dominant hybrid", "Entity guard: iphone-15"),
              B("Identifier not found", "Lexical on the digits", "Banner: no exact match"),
              arrows=False),
            L("C. Failure path: the encoder misses its 12 ms deadline", "amber",
              B("6. Encoder over budget", "Cancel the call", "Skip ANN"),
              B("7. Lexical on 8/8 shards", "Fusion gets one list"),
              B("8. Reranker still runs", "Same eligibility filter"),
              B("9. mode=lexical_only", "Cached for only 10 s", "lexical_only SLI counts it")),
        ),
    ),
    Diagram(
        "h02-filtered-vector-architecture", "H02-filtered-vector-retrieval.md", ARCH,
        "H02 filtered vector retrieval: plan by selectivity, then verify",
        DISCLAIMER,
        (
            L("Query path: compile filters, estimate selectivity, run one strategy", "green",
              B("Query + filters", "Shoes < INR 5,000, size 8", "Available near me"),
              B("Filter compiler", "One AST + policy clauses", "Category scope from QU"),
              B("Estimator + planner", "Bitmap cardinality", "|E_s| and σ per shard"),
              S(B("Exact filtered scoring", "|E_s| ≤ 20,000"),
                B("Filter-aware ANN", "ef ≈ max(100, k/σ)"),
                B("Bounded expansion", "k' cap 4,000, fallback")),
              B("Verify + merge", "Re-check every hit", "Report strategy, underfill"),
              note="Verified hits then enter H01 fusion with the lexical branch. Bitmaps and "
                   "vectors share per-shard ordinals."),
            L("Data: eligibility structures stay as fresh as the index", "blue",
              S(B("Inventory events", "Store availability (H03)"),
                B("Price, catalog, policy", "Versioned field updates")),
              B("Bitmap builders", "Store, size, price bucket", "Offset watermark"),
              B("Shard index", "HNSW + int8 vector copy", "Ordinals match bitmaps")),
            L("Quality, capacity and tuning", "amber",
              B("Recall sampler", "0.1% exact truth per σ bucket"),
              B("Benchmark harness", "HNSW vs ScaNN, equal recall"),
              B("Planner thresholds", "Versioned per engine"),
              B("Underfill metrics", "Expansion rounds, fallbacks"),
              arrows=False),
        ),
    ),
    Diagram(
        "h02-filtered-vector-sequence", "H02-filtered-vector-retrieval.md", SEQ,
        "H02 filtered vector query: three selectivity regimes, left to right",
        SEQ_NOTE,
        (
            L("A. The prompt's query: plan instead of post-filtering", "green",
              B("1. Parse", "Scope: running-shoes", "QU confidence 0.94"),
              B("2. Estimate", "≈188 eligible per shard", "≈1,500 in total"),
              B("3. Plan", "188 < 20,000", "exact_filtered everywhere"),
              B("4. Score + verify", "≈0.2 ms per shard", "Top 100, all eligible"),
              B("5. Fuse", "H01 RRF with lexical", "Filtered recall 100%")),
            L("B. An engine that only post-filters: bounded expansion", "blue",
              B("6. k' = 100", "3 eligible, σ ≈ 3%"),
              B("7. k' = 400", "≈12 eligible"),
              B("8. k' = 1,600", "≈48 ≥ 24: page is full"),
              B("9. k' = 3,200", "≈96; 4,000 cap is next"),
              B("10. Cap or deadline", "Exact fallback if local", "Else underfilled")),
            L("C. A broad filter (near me only): filter-aware ANN", "amber",
              B("11. σ ≈ 50%", "Most items qualify"),
              B("12. ef = max(100, k/σ)", "= 200 candidates"),
              B("13. Cost ≈ unfiltered", "Recall sampled by σ")),
        ),
    ),
    Diagram(
        "h03-nrt-indexing-architecture", "H03-near-real-time-indexing.md", ARCH,
        "H03 near-real-time indexing: version gates per authority",
        DISCLAIMER,
        (
            L("Ingest and project: Kafka Streams with exactly_once_v2 inside Kafka", "blue",
              B("Authorities", "Catalog, price, inventory", "Policy; outbox + CDC"),
              B("Four input topics", "48 partitions each", "Co-partitioned by key"),
              B("Version gates", "Per authority and key", "Drop late, duplicate"),
              B("State stores", "Latest per authority", "Changelog + standby"),
              B("Merge + emit", "HELD until catalog", "Emit on hash change"),
              note="Kafka transactions cover offsets, state and outputs. The search engine is "
                   "outside them, so the sinks are at-least-once."),
            L("Sinks: at-least-once delivery, idempotent version-conditional writes", "green",
              S(B("search.projection.v1", "read_committed"),
                B("search.availability.v1", "Store stock deltas")),
              S(B("Index writers", "Version = epoch·2^40 + seq"),
                B("Bitmap builders", "Gated per variant, store")),
              S(B("Serving index", "Stale write returns 409"),
                B("Availability bitmaps", "Snapshot + watermark")),
              B("Search serving", "H01 and H02 read both", "Freshness SLI")),
            L("Operations: lag, replay and repair", "amber",
              B("Lag + freshness", "Source-to-visible p99"),
              B("DLQ + replay", "Re-publish via the gates"),
              B("Reconciler", "4,096-bucket hash diff"),
              B("Gaps and epochs", "Suspect key → repair.v1"),
              arrows=False),
        ),
    ),
    Diagram(
        "h03-nrt-indexing-sequence", "H03-near-real-time-indexing.md", SEQ,
        "H03 out-of-order streams and crash replay, left to right",
        SEQ_NOTE,
        (
            L("A. Variant V123: independent streams arrive out of order", "green",
              B("1-2. Stock, then price", "No catalog yet", "HELD: nothing emitted"),
              B("3-4. Catalog (2,88), (2,90)", "VISIBLE", "Emit seq 1, then seq 2"),
              B("5-6. Late (2,89), dup price", "Older or equal: drop", "Metrics count both"),
              B("7-8. Delete (2,91)", "TOMBSTONED: seq 3", "Late stock: no emit"),
              B("9. Re-list (2,95)", "VISIBLE again: seq 4", "Uses stock from step 8")),
            L("B. Writer crash after the sink write, before the offset commit", "blue",
              B("10. Write offset 1,000", "V123 seq 2", "Version 7×2^40 + 2"),
              B("11. Crash", "Before committing 1,001"),
              B("12. New writer", "Resumes at 1,000", "Rewrite is idempotent"),
              B("13. Zombie after GC", "Sends seq 1 for V123", "Engine returns 409"),
              B("14. Advance watermark", "Contiguous durable", "offsets only")),
            L("C. Projector crash mid-transaction", "amber",
              B("15. Transaction aborts", "read_committed hides it"),
              B("16. Restore state", "Changelog or standby"),
              B("17. Reprocess", "From last committed input"),
              B("18. Same outputs", "Deterministic gates, merge")),
        ),
    ),
    Diagram(
        "h04-distributed-serving-architecture", "H04-distributed-serving.md", ARCH,
        "H04 distributed serving: one deadline across many shards and systems",
        DISCLAIMER,
        (
            L("Request path: admitted by priority, one propagated deadline", "green",
              B("Clients", "Shoppers, apps, bots"),
              B("Global LB + edge", "Admission control", "Priority classes"),
              B("Search API (JVM)", "Deadline manager", "Fan-out executor"),
              B("Merger + degrade policy", "Mandatory vs optional", "mode, coverage, degraded"),
              B("Response writer", "Netty writability", "Bounded buffers"),
              note="The API fans out to the dependencies below. Each call carries the "
                   "remaining budget as its gRPC timeout."),
            L("Dependencies: each client has a bulkhead, breaker, outlier ejection and hedge", "blue",
              B("QU + encoder", "Optional", "qu_skipped, lexical_only"),
              B("Lexical shard groups", "8 shards; mandatory", "for identifier queries"),
              B("ANN shard groups", "8 shards; optional", "Hedge after p95"),
              B("Features + reranker", "Optional", "Fallback: fused_order"),
              B("Hydration + policy", "Hydration degradable", "Local policy: mandatory"),
              arrows=False),
            L("Operations: detect, decide, drill", "amber",
              B("SLO burn alerts", "p99, errors, partial rate"),
              B("Kill switches", "Drop optional branches"),
              B("Game days", "Shard, zone, cache loss"),
              B("P0 runbook", "Mitigate, then diagnose"),
              arrows=False),
        ),
    ),
    Diagram(
        "h04-distributed-serving-sequence", "H04-distributed-serving.md", SEQ,
        "H04 one request under one 200 ms deadline, left to right",
        SEQ_NOTE,
        (
            L("A. Normal request with a winning hedge (times in ms from arrival)", "green",
              B("1. t = 0-25", "Admit; caches miss", "QU + encoder in parallel"),
              B("2. t = 25-85", "16 shard calls", "grpc-timeout ≈ 50 ms"),
              B("3. t = 50 → 60", "Hedge ANN shard 5", "Hedge wins; cancel primary"),
              B("4. t = 85-150", "Merge 4,000; rerank", "Hydrate visible page"),
              B("5. t = 150-170", "Serialize and write", "30 ms reserve unused")),
            L("B. ANN shard 5 slow on every replica", "blue",
              B("6. Branch deadline", "Cancel primary + hedge"),
              B("7. ANN is optional", "Lexical succeeded"),
              B("8. mode=partial", "coverage.ann = 7/8"),
              B("9. Breaker opens", "Slow calls > 50% in 10 s"),
              B("10. Cache for 10 s", "With its mode")),
            L("C. Redis cache lost, then D. slow channels", "amber",
              B("11. Hit rate → 0", "7,000 → 10,000 QPS", "+43% retrieval load"),
              B("12. Absorb", "L1 head-query cache", "Single-flight per key"),
              B("13. Shed", "Bots, deep pages first", "Kill switch: ANN, facets"),
              B("14. Slow replica", "Outlier ejection 30 s", "≤ 20% ejected"),
              B("15. Slow client", "Channel unwritable", "Pause; bounded buffer")),
        ),
    ),
    Diagram(
        "h05-index-migration-architecture", "H05-zero-downtime-migration.md", ARCH,
        "H05 zero-downtime migration: build G2 beside G1, switch one manifest",
        DISCLAIMER,
        (
            L("Source and build: one projection log feeds two independent generations", "blue",
              B("Authority topics", "Catalog, price,", "inventory, policy"),
              B("H03 projector", "Per-authority", "version gates"),
              B("Projection log", "Compacted by variant_id", "Versions + tombstones"),
              S(B("G1 live sink", "Own group; never stops"),
                B("G2 snapshot + live sink", "Bulk to O_s, sink from O_s")),
              S(B("G1: products_g1", "E1 vectors; serving"),
                B("G2: products_g2", "E2 vectors, hash cache")),
              note="The snapshot keeps tombstones inside 30-day retention and bulk writes use "
                   "external_gte, so a stale bulk write gets 409 instead of resurrecting a delete."),
            L("Verify: gates in order before any shopper sees G2", "amber",
              B("Reconciler", "4,096 bucket hashes", "Source vs G2"),
              B("Offline evaluation", "NDCG@10 ≥ G1 − 0.5%", "ANN recall@100 ≥ 0.95"),
              B("Golden identifiers", "100% at rank 1"),
              B("Shadow mirror, 5%", "2 days; no cache writes", "No impressions"),
              B("Diff store", "200 largest diffs", "Judged daily")),
            L("Serve: one versioned manifest picks G1 or G2 per request", "green",
              B("Rollout service", "canary 1 → 10 → 50%", "default_manifest 41 → 42"),
              B("Search API", "manifest_id in cache key", "Cursors carry manifest_id"),
              S(B("G1 + E1 query encoder", "Current rollback target"),
                B("G2 + E2 query encoder", "Never mixes vector spaces"))),
            L("Operations", "amber",
              B("Hourly snapshots", "Object storage + offsets"),
              B("Region by region", "48 hours apart"),
              B("Rollback switch", "Back on G1 within a minute"),
              B("Dual running", "≈13 days at ≈2× nodes"),
              arrows=False),
        ),
    ),
    Diagram(
        "h05-index-migration-sequence", "H05-zero-downtime-migration.md", SEQ,
        "H05 migration timeline: build, verify, cut over and roll back",
        SEQ_NOTE,
        (
            L("A. Build and catch up", "green",
              B("1. Create products_g2", "New mapping", "Refresh off, 0 replicas"),
              B("2. Record offsets O_s", "Export snapshot to O_s", "Tombstones included"),
              B("3. Start G2 live sink", "From O_s, in parallel", "with the bulk load"),
              B("4. Race: variant 44120931", "Delete v6 lands first", "Bulk v5 gets 409"),
              B("5-6. Vectors, then gate", "E2 coverage 100%", "Lag ≤ G1 lag + 5 s")),
            L("B. Verify and shadow: G2 still serves nobody", "blue",
              B("Reconcile", "4,096 bucket hashes", "match the source"),
              B("Offline evaluation", "NDCG@10 ≥ G1 − 0.5%", "ANN recall@100 ≥ 0.95"),
              B("Golden identifiers", "100% at rank 1"),
              B("Shadow 5%, 2 days", "Overlap, p99, zero results", "Eligibility violations 0"),
              B("Shadow is invisible", "No cache writes", "No impressions")),
            L("C. Canary and cutover", "green",
              B("1. canary 1 → 10 → 50%", "H08 guardrails each step", "10% and 50% hold ≥ 24 h"),
              B("2. Warm G2's cache", "Top 10k head queries", "Avoids +43% cold load"),
              B("3. default_manifest = 42", "One versioned write", "Pods converge in seconds"),
              B("4. Old cursors", "Carry manifest_id", "Finish on G1 ≤ 10 min")),
            L("D. Rollback: a guardrail trips at 50%", "amber",
              B("1. Trip", "Zero results +0.6 pp", "in furniture"),
              B("2. Switch back", "canary 0, manifest 41", "On G1 within a minute"),
              B("3. G1 is current", "Its sink never stopped", "E1 still deployed"),
              B("4. Cursors", "Invalidated only if", "G2's data is wrong"),
              B("5. Build G3", "Never patch a generation", "that served shoppers")),
        ),
    ),
    Diagram(
        "h06-feature-store-architecture", "H06-ranking-feature-store.md", ARCH,
        "H06 ranking feature store: one contract for serving and training",
        DISCLAIMER,
        (
            L("Feature production: one definition, online and offline outputs", "blue",
              S(B("Click, cart, order events", "Kafka, keyed by item"),
                B("Daily batch jobs", "Static, user, query-item")),
              S(B("Kafka Streams aggregators", "Version-gated rows"),
                B("Offline store", "event_ts + available_ts")),
              S(B("item-fast-features", "Compacted; ranker-local"),
                B("Snapshot builder + loader", "Item snapshots; Redis")),
              note="Aggregators also append to the offline store with available_ts, so training "
                   "only sees values that serving could have read."),
            L("Online ranking: 200 candidates, 28 ms left, typical 8 ms", "green",
              B("Search service", "Rank(200 candidates)", "28 ms remaining"),
              B("Feature assembler", "Local static + fast rows", "Redis: user, query-item"),
              B("GBDT ranker", "200 × 110 matrix", "NaN + mask; ≈1 ms"),
              B("Response", "Order + ranking_id", "missing_groups"),
              B("Served-feature log", "Async to Kafka", "Values actually used")),
            L("Training and governance", "amber",
              B("Registry + contracts", "Types, TTLs, owners"),
              B("Training join", "Served log, or F1 PIT", "event_ts, available_ts ≤ t"),
              B("Skew monitor", "Recompute 1% offline", "Block > 0.5% mismatch"),
              B("Model rollout", "Manifest via H05, H08"),
              arrows=False),
        ),
    ),
    Diagram(
        "h06-feature-store-sequence", "H06-ranking-feature-store.md", SEQ,
        "H06 ranking, degradation and a leak-free training row, left to right",
        SEQ_NOTE,
        (
            L("A. Normal ranking: typical 8 ms, p99 about 12 ms (times in ms)", "green",
              B("1. t = 0", "Rank: 200 candidates", "28 ms remaining"),
              B("2. t = 0.3", "Ids to ordinals", "Local static + fast rows"),
              B("3. t = 0.3-6", "Redis: user, query-item", "Hedge to a replica at 3 ms"),
              B("4-5. t = 6.5-7.5", "200 × 110 matrix, NaN", "GBDT scores in ≈1 ms"),
              B("6-7. t = 8, then async", "Order + ranking_id", "Publish served record")),
            L("B. Degraded: query-item store slow, fast features 40 minutes stale", "blue",
              B("1. qi get times out", "Group marked missing", "No retry: short deadline"),
              B("2. ctr_1h older than TTL", "30-minute TTL", "NaN + indicator"),
              B("3. Score anyway", "Trained with 5% dropout", "fallback: groups_missing"),
              B("4. Can't score at all", "Model or snapshot bad,", "or < 5 ms: fused_order")),
            L("C. Training row for rating_avg of v123 (21 Dec, UTC)", "amber",
              B("Rows r1, r2", "r1 10:00, avail 10:05: 4.1", "r2 11:00, avail 11:02: 4.3"),
              B("Late backfill r3", "Event 10:30, value 3.2", "Available 22 Dec 09:00"),
              B("Impression 10:45", "Event-time only: r3, leak", "F1: r1 = 4.1"),
              B("Impression 11:01", "Event-time only: r2, leak", "F1: r1 = 4.1"),
              B("Labels by ranking_id", "Logged values first", "F1 for new features"),
              arrows=False),
        ),
    ),
    Diagram(
        "h07-autocomplete-trending-architecture", "H07-autocomplete-trending.md", ARCH,
        "H07 autocomplete and trending: precomputed prefixes plus a live overlay",
        DISCLAIMER,
        (
            L("Serving: one keystroke, about 1 ms of server time", "green",
              B("Client", "Debounce, sequence numbers", "Abort stale requests"),
              B("CDN edge cache", "Global responses only", "Prefix, locale, region"),
              B("Suggest pods", "Prefix table in memory", "Trending trie merge"),
              B("Denylist + respond", "Blocked texts removed", "8 suggestions"),
              note="Personalized requests bypass the shared edge cache. Pods load the daily "
                   "generation and trending.v1 from the lanes below."),
            L("Trending: event-time windows on Kafka Streams", "blue",
              B("Edge collectors", "edge_ts, PII + bot filter", "Per-second pre-aggregation"),
              B("Kafka", "Keyed by query_hash", "Count + sparse HLL"),
              B("Windowed counting", "10-minute event time", "Sketch, then candidates"),
              B("Scorer", "Count ≥ 200, users ≥ 110", "Ratio ≥ 3; score ≥ 8"),
              B("trending.v1", "Versioned; pods apply", "within a minute")),
            L("Daily build: privacy floor, scoring and safety", "amber",
              B("Query log", "Lakehouse, normalized"),
              B("Spark build", "Floor: 50 users in 30 days", "Score, safety, top-10"),
              B("Validator", "Gates publication"),
              B("Object storage", "Generation registry", "Pods swap generations")),
        ),
    ),
    Diagram(
        "h07-autocomplete-trending-sequence", "H07-autocomplete-trending.md", SEQ,
        "H07 a keystroke, a trend and a lagging pipeline, left to right",
        SEQ_NOTE,
        (
            L('A. Typing "run"', "green",
              B("1. r, ru, run in 250 ms", "Send ru (seq 2), run (seq 3)", "Abort ru"),
              B("2. Edge lookup", "(run, en-US, north, 8)", "Miss: forward to a pod"),
              B('3. prefix["run"]', "running shoes 0.92", "running shoes women 0.81"),
              B("4. Trending blend", "running vest, score 48", "Bounded boost"),
              B("5-6. Respond", "Denylist; 8 in ≈1 ms", "Client ignores late seq 2")),
            L('B. "rain boots" starts trending in window [10:30, 10:40)', "blue",
              B("1. Pre-aggregate", "Per second at collectors", "Count + sparse HLL"),
              B("2. Estimate hits 150", "Becomes CANDIDATE", "Exact counter + HLL"),
              B("3. Window closes", "Stream time > 10:42", "2-minute grace"),
              B("4. Score", "Baseline 200, count 900", "700 / 14.5 = 48.3"),
              B("5. TRENDING", "≈610 users; safety passes", "Pods apply within 1 min")),
            L("C. Other queries, and a pipeline 30 minutes behind", "amber",
              B("air fryer liners", "40 → 520: score 67.9", "Trending"),
              B("socks", "3,000 → 3,400: score 7.3", "Popular, not rising"),
              B("Lag reaches 30 min", "Windows keep edge_ts", "No spike on drain"),
              B("Version age > 15 min", "Hide trending module", "Base suggestions serve"),
              arrows=False),
        ),
    ),
    Diagram(
        "h08-relevance-evaluation-architecture", "H08-relevance-evaluation.md", ARCH,
        "H08 relevance evaluation: offline gates, online experiments, guarded rollout",
        DISCLAIMER,
        (
            L("Offline evaluation: judged sets on a pinned index generation", "amber",
              B("Judged-set builder", "Head, torso, tail strata", "PII scrub; monthly refresh"),
              B("Judging tool", "Graded; 20% double-judged", "LLM pre-labels, audited"),
              B("Evaluator", "Candidate vs baseline", "Pinned generation"),
              B("Gate report", "NDCG@10, identifiers", "ANN recall@100 ≥ 0.95")),
            L("Online experiments: assign, serve, log, analyze", "blue",
              B("Config service", "Experiments + salts", "Push; 30 s poll fallback"),
              B("Gateway SDK", "In-process hash", "Bucket mod 10,000"),
              B("Search API", "Arm's manifest", "manifest_id in cache key"),
              B("Impressions, outcomes", "Kafka, by ranking_id", "Lake + completeness"),
              B("Daily analysis", "SRM, CUPED, delta method", "Scorecards")),
            L("Rollout control: stop fast, ramp slowly, hold back", "green",
              B("Guardrail monitor", "Kafka Streams", "Per arm, per minute"),
              B("Rollout controller", "Stop, ramp, holdback", "Versioned config writes"),
              B("Launch review", "Decision record", "Winning manifest default")),
        ),
    ),
    Diagram(
        "h08-relevance-evaluation-sequence", "H08-relevance-evaluation.md", SEQ,
        "H08 experiment request, guardrail stop and SRM check, left to right",
        SEQ_NOTE,
        (
            L("A. A treatment request and its outcome", "green",
              B("1. Assign", "murmur3 mod 10,000 = 3,517", "Treatment: 2,000-3,999"),
              B("2-3. Serve manifest 43", "43 is in the cache key", "ranking_id issued"),
              B("4. Impression", "search-impressions.v1", "served_variant = R8"),
              B("5. Outcomes", "Click position 1, cart v987", "Both carry ranking_id"),
              B("6. Trigger check", "Rescore with R7", "Top 10 differs: triggered")),
            L("B. A guardrail trips during the 1% canary", "blue",
              B("1. 1% traffic", "≈100 req/s at peak", "≈90,000 in 15 min"),
              B("2. p99 breach", "171 vs 142 ms: +20.4%", "R8 times out, falls back"),
              B("3. Stop at 10:15", "Third consecutive", "5-minute breach"),
              B("4. Allocation 0", "Gateways within 60 s", "Next request: manifest 42"),
              B("5. STOPPED", "Data after stop excluded", "Fix, restart, new salt")),
            L("C. Daily analysis finds a sample-ratio mismatch", "amber",
              B("1. 02:00 completeness", "Impressions vs requests", "Loss < 0.1%"),
              B("2. Aggregate", "Visitor-level", "sufficient statistics"),
              B("3. SRM check", "1,000,000 vs 990,000", "χ² = 50.25, p ≈ 1.4e-12"),
              B("4. Scorecard invalid", "Localize by stage", "Error path lost impressions"),
              B("5. Fix and rerun", "Impression on every path", "Exclude both arms")),
        ),
    ),
]


@dataclass
class Placed:
    box: Box
    x: int
    y: int
    w: int


def layout_lane(lane: Lane, top: int, stem: str) -> tuple[list[list[Placed]], int]:
    avail = WIDTH - 2 * MARGIN
    naturals = [max(MIN_BOX, slot.natural_width()) for slot in lane.slots]
    used = sum(naturals) + GAP * (len(naturals) - 1)
    if used > avail:
        raise ValueError(f"{stem}: lane '{lane.heading}' needs {used:.0f}px of {avail}px")
    extra = (avail - used) / len(naturals)
    lane_h = max(slot.height for slot in lane.slots)
    placed: list[list[Placed]] = []
    x = float(MARGIN)
    for slot, natural in zip(lane.slots, naturals):
        w = int(natural + extra)
        boxes = slot.boxes if isinstance(slot, Stack) else (slot,)
        y = top + (lane_h - slot.height) // 2
        column = []
        for box in boxes:
            column.append(Placed(box, int(x), y, w))
            y += box.height + 10
        placed.append(column)
        x += natural + extra + GAP
    return placed, lane_h


def arrows_between(left: list[Placed], right: list[Placed], stem: str) -> list[str]:
    def mid(p: Placed) -> int:
        return p.y + p.box.height // 2

    paths = []
    if len(left) > 1 and len(right) > 1:
        if len(left) != len(right):
            raise ValueError(f"{stem}: adjacent stacks need equal sizes")
        for a, b in zip(left, right):
            paths.append(f'<path d="M{a.x + a.w} {mid(a)}H{b.x - 2}"/>')
        return paths
    for a in left:
        for b in right:
            ya, yb = mid(a), mid(b)
            if abs(ya - yb) <= 2:
                paths.append(f'<path d="M{a.x + a.w} {ya}H{b.x - 2}"/>')
            else:
                paths.append(f'<path d="M{a.x + a.w} {ya}L{b.x - 2} {yb}"/>')
    return paths


def check_line(stem: str, text: str, size: int, bold: bool, limit: float) -> None:
    width = text_width(text, size, bold)
    if width > limit:
        raise ValueError(f"{stem}: '{text}' is {width:.0f}px, limit {limit:.0f}px")


def build_svg(diagram: Diagram) -> tuple[str, int]:
    stem = diagram.stem
    full = WIDTH - 2 * MARGIN
    check_line(stem, diagram.title, 28, True, full)
    check_line(stem, diagram.subtitle, 18, False, full)
    body: list[str] = [
        f'<text x="{MARGIN}" y="40" font-size="28" font-weight="bold">{escape(diagram.title)}</text>',
        f'<text x="{MARGIN}" y="78">{escape(diagram.subtitle)}</text>',
    ]
    y = 100
    for lane in diagram.lanes:
        check_line(stem, lane.heading, 22, True, full)
        fill, stroke = COLORS[lane.color]
        body.append(f'<text x="{MARGIN}" y="{y + 18}" font-size="22" '
                    f'font-weight="bold">{escape(lane.heading)}</text>')
        top = y + 40
        columns, lane_h = layout_lane(lane, top, stem)
        rects, texts = [], []
        for column in columns:
            for p in column:
                rects.append(f'<rect x="{p.x}" y="{p.y}" width="{p.w}" '
                             f'height="{p.box.height}" rx="10"/>')
                for i, line in enumerate(p.box.lines):
                    check_line(stem, line, 18, i == 0, p.w - 2 * PAD)
                    weight = ' font-weight="bold"' if i == 0 else ""
                    texts.append(f'<text x="{p.x + PAD}" y="{p.y + 29 + LINE_PITCH * i}"'
                                 f'{weight}>{escape(line)}</text>')
        body.append(f'<g fill="{fill}" stroke="{stroke}" stroke-width="2">')
        body.extend(rects)
        body.append("</g>")
        if lane.arrows:
            paths = []
            for left, right in zip(columns, columns[1:]):
                paths.extend(arrows_between(left, right, stem))
            body.append(f'<g stroke="{ARROW}" stroke-width="2.5" fill="none" '
                        f'marker-end="url(#arrow)">')
            body.extend(paths)
            body.append("</g>")
        body.extend(texts)
        bottom = top + lane_h
        if lane.note:
            check_line(stem, lane.note, 16, False, full)
            body.append(f'<text x="{MARGIN}" y="{bottom + 28}" font-size="16">'
                        f'{escape(lane.note)}</text>')
            y = bottom + 40
        else:
            y = bottom + 20
    height = max(MIN_HEIGHT, -(-(y + 10) // 10) * 10)
    head = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" '
        f'viewBox="0 0 {WIDTH} {height}">',
        f"<title>{escape(diagram.title)}</title>",
        '<defs><marker id="arrow" markerWidth="10" markerHeight="8" refX="9" refY="4" '
        f'orient="auto"><path d="M0 0L10 4L0 8Z" fill="{ARROW}"/></marker></defs>',
        f'<rect width="{WIDTH}" height="{height}" fill="#ffffff"/>',
        f'<g font-family="Arial,sans-serif" font-size="18" fill="{INK}">',
    ]
    return "\n".join(head + body + ["</g></svg>"]) + "\n", height


def heading_for(stem: str) -> str:
    code, *words = stem.split("-")
    return " ".join([code.upper(), *words])


def flow(lane: Lane) -> str:
    parts = []
    for slot in lane.slots:
        if isinstance(slot, Stack):
            parts.append("{" + " | ".join(box.lines[0] for box in slot.boxes) + "}")
        else:
            parts.append(slot.lines[0])
    return (" → " if lane.arrows else " · ").join(parts)


def build_text() -> str:
    out = [
        "# Round 3 text diagrams",
        "",
        "Generated by `render_diagrams.py` from the same specs as the SVG and PNG",
        "files, so the three formats agree. Edit the specs, not this file. Read each",
        "flow left to right: `→` is a logical dependency or step order, `{a | b}` is",
        "parallel work, and `·` separates independent boxes in a lane without arrows.",
        "",
        "All diagrams are original practice designs. Traffic, policies and",
        "technologies are assumptions, not Target internals.",
        "",
    ]
    for d in DIAGRAMS:
        answer_code = d.answer.split("-")[0]
        out += [
            f"## {heading_for(d.stem)}",
            "",
            f"**{d.title}.** [PNG]({d.stem}.png) · [SVG]({d.stem}.svg) · used in "
            f"[{answer_code}](../individual-solutions/{d.answer}#{d.section})",
            "",
        ]
        for lane in d.lanes:
            out += [f"**{lane.heading}**", "", f"`{flow(lane)}`", ""]
            for slot in lane.slots:
                for box in (slot.boxes if isinstance(slot, Stack) else (slot,)):
                    detail = "; ".join(box.lines[1:])
                    out.append(f"- **{box.lines[0]}**" + (f": {detail}" if detail else ""))
            if lane.note:
                out += ["", f"_{lane.note}_"]
            out.append("")
    return "\n".join(out).rstrip() + "\n"


def find_chrome() -> str | None:
    configured = os.environ.get("CHROME")
    if configured:
        return configured
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found
    mac = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
    return str(mac) if mac.exists() else None


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n" or data[12:16] != b"IHDR":
        raise ValueError(f"{path.name}: not a PNG")
    return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")


def render_png(chrome: str, svg: Path, png: Path, height: int) -> None:
    with tempfile.TemporaryDirectory() as profile:
        subprocess.run(
            [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
             "--no-default-browser-check", f"--user-data-dir={profile}",
             "--force-device-scale-factor=1", f"--window-size={WIDTH},{height}",
             f"--screenshot={png}", svg.as_uri()],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120,
        )
    if png_size(png) != (WIDTH, height):
        raise RuntimeError(f"{png.name}: expected {WIDTH}x{height}, got {png_size(png)}")


def check_outputs() -> list[str]:
    errors = []
    for d in DIAGRAMS:
        svg_text, height = build_svg(d)
        svg, png = OUT_DIR / f"{d.stem}.svg", OUT_DIR / f"{d.stem}.png"
        if not svg.exists() or svg.read_text(encoding="utf-8") != svg_text:
            errors.append(f"{svg.name}: missing or stale; rerun the renderer")
        else:
            ElementTree.fromstring(svg_text)
        if not png.exists():
            errors.append(f"{png.name}: missing")
        elif png_size(png) != (WIDTH, height):
            errors.append(f"{png.name}: size {png_size(png)} != {(WIDTH, height)}")
    text = OUT_DIR / "text-diagrams.md"
    if not text.exists() or text.read_text(encoding="utf-8") != build_text():
        errors.append("text-diagrams.md: missing or stale; rerun the renderer")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--no-png", action="store_true", help="write SVG and text only")
    parser.add_argument("--check", action="store_true", help="verify outputs; write nothing")
    args = parser.parse_args()
    if args.check:
        errors = check_outputs()
        for error in errors:
            print(f"ERROR: {error}")
        print("diagrams OK" if not errors else f"{len(errors)} diagram error(s)")
        return 1 if errors else 0
    built = [(d, *build_svg(d)) for d in DIAGRAMS]
    chrome = None if args.no_png else find_chrome()
    if not args.no_png and chrome is None:
        print("Chrome or Chromium not found; set CHROME or use --no-png", file=sys.stderr)
        return 2
    for d, svg_text, height in built:
        svg = OUT_DIR / f"{d.stem}.svg"
        svg.write_text(svg_text, encoding="utf-8")
        ElementTree.fromstring(svg_text)
        if chrome:
            render_png(chrome, svg, OUT_DIR / f"{d.stem}.png", height)
        print(f"{d.stem}: {WIDTH}x{height}")
    (OUT_DIR / "text-diagrams.md").write_text(build_text(), encoding="utf-8")
    print(f"wrote {len(built)} diagrams and text-diagrams.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
