"""Reproduce original SVG diagrams using only the Python standard library."""

from html import escape
from pathlib import Path


ROOT = Path(__file__).resolve().parent
DIAGRAMS = {
    "search": (
        "Search: durable ingestion and bounded serving",
        [
            ["Catalog + outbox", "Authority; versions"],
            ["Kafka + normalizer", "Replay; validate"],
            ["Version-aware writer", "Tombstones; model tags"],
            ["Lexical / vector index", "Derived generations"],
            ["Gateway + policy/cache", "Deadline; complete key"],
            ["Parallel adapters", "Lexical required"],
            ["Fusion + bounded ranker", "Dedupe; safe eligibility"],
            ["Response", "Actual mode; PIT cursor"],
        ],
        ["Client", "Gateway", "Lexical", "Vector", "Ranker"],
        [(0, 1, "Validate policy / generation"),
         (1, 2, "Required call; client deadline"),
         (1, 3, "Optional parallel call"),
         (2, 1, "Eligible hits / lexical facets"),
         (3, 1, "Hits or optional timeout"),
         (1, 4, "Dedupe / fuse / bounded rerank"),
         (4, 1, "Ranked safe candidates"),
         (1, 0, "Results + actual mode + cursor")],
    ),
    "streaming": (
        "Indexing: all inputs share the atomic version gate",
        [
            ["Authority + outbox", "Committed full states"],
            ["Kafka", "Entity key; replay"],
            ["Normalizer / Streams", "Schema; bounded work"],
            ["Atomic index writer", "Version / tombstone gate"],
            ["Consistent snapshot", "Proven CDC boundary"],
            ["Same version gate", "Old backfill rejected"],
            ["Candidate generation", "Catch up; reconcile"],
            ["CAS registry", "Activate; live rollback"],
        ],
        ["Authority", "Kafka", "Consumer", "Index", "Offsets"],
        [(0, 1, "Committed change via outbox"),
         (1, 2, "Deliver event / partition offset"),
         (2, 3, "Atomic newer-version apply"),
         (3, 2, "Durable per-item outcome"),
         (2, 2, "Crash before offset commit"),
         (1, 2, "Replay after crash"),
         (2, 3, "Duplicate / stale observed no-op"),
         (3, 2, "Ack; preserve tombstone"),
         (2, 4, "Commit completed prefix after replay")],
    ),
    "logging": (
        "Logging: acceptance is not search visibility",
        [
            ["Agent + bounded spool", "Batch; event IDs"],
            ["Ingestion gateways", "Auth; quota; validate"],
            ["Replicated Kafka", "Durable acceptance"],
            ["Archive + index workers", "Independent consumers"],
            ["Object archive", "Manifest; checksums"],
            ["Derived log index", "Tenant / time shards"],
            ["Query gateway", "Auth; bounded fan-out"],
            ["Results / cursor", "Lag; partial explicit"],
        ],
        ["Agent", "Gateway", "Kafka", "Indexer", "Query"],
        [(0, 1, "Batch + stable event IDs"),
         (1, 2, "Append under durability policy"),
         (2, 1, "Replicated acknowledgment"),
         (1, 0, "202 accepted; not searchable"),
         (2, 3, "Consume / dedupe / index"),
         (3, 3, "Durable write; then offset"),
         (4, 3, "Bounded tenant/time query"),
         (3, 4, "Results + visibility watermark")],
    ),
    "project": (
        "Project evolution: explicit authority and projection boundary",
        [
            ["Caller + auth", "Contract; scoped key"],
            ["Existing service", "Validate / conditional write"],
            ["SQL + outbox", "Authority; transaction"],
            ["Kafka + projector", "Versioned full state"],
            ["Control / rollout", "Flags; owner; CAS"],
            ["New read projection", "Shadow; compare"],
            ["Bounded query API", "Policy; deadline"],
            ["Measured response", "Canary; rollback gates"],
        ],
        ["Client", "Service", "SQL", "Kafka", "Projection"],
        [(0, 1, "Scoped idempotent mutation"),
         (1, 2, "State + response + outbox txn"),
         (2, 1, "Commit / recorded response"),
         (1, 0, "Accepted authority state"),
         (2, 3, "Outbox relay; duplicate possible"),
         (3, 4, "Conditional newer-state apply"),
         (4, 3, "Durable outcome then progress"),
         (0, 4, "Policy-safe versioned read")],
    ),
    "aggregation": (
        "Serving aggregation: bounded parallelism, explicit degradation",
        [
            ["Client", "Query / policy"],
            ["Gateway + cache", "Validate; one deadline"],
            ["Source adapters", "Separate pools / quotas"],
            ["Required catalog", "Eligible lexical results"],
            ["Optional enrichment", "Offers / vectors / reviews"],
            ["Normalize + dedupe", "Provenance; versions"],
            ["Bounded ranker", "Remaining budget"],
            ["Response", "Actual coverage / mode"],
        ],
        ["Client", "Gateway", "Catalog", "Optional", "Ranker"],
        [(0, 1, "Request; establish deadline"),
         (1, 2, "Mandatory bounded request"),
         (1, 3, "Optional parallel request"),
         (2, 1, "Eligible base items"),
         (3, 1, "Data or typed timeout"),
         (1, 4, "Normalize / dedupe / rank"),
         (4, 1, "Immutable response assembly"),
         (1, 0, "Coverage + actual mode")],
    ),
    "agentic": (
        "Agent platform: durable orchestration, not unrestricted autonomy",
        [
            ["Tenant API + auth", "Versioned agent definition"],
            ["Run DB + outbox", "Durable steps; budgets"],
            ["Queue + scheduler", "Leased / fenced claims"],
            ["Sandboxed worker", "Bounded model loop"],
            ["Policy / approval", "Recheck tool authority"],
            ["Tool gateway", "Egress; scoped identity"],
            ["External provider", "Idempotency / reconcile"],
            ["Run events + result", "Audit; no secret payloads"],
        ],
        ["Caller", "Run DB", "Worker", "Policy", "Tool"],
        [(0, 1, "Create run; scoped idempotency"),
         (1, 2, "Queue durable runnable step"),
         (2, 1, "Claim step with fencing epoch"),
         (2, 3, "Proposed tool action"),
         (3, 2, "Allow / require human approval"),
         (2, 4, "Stable operation key / deadline"),
         (4, 2, "Success or ambiguous outcome"),
         (2, 1, "Persist result / UNKNOWN; no blind retry")],
    ),
    "mcp": (
        "MCP gateway: discovery does not grant invocation authority",
        [
            ["Agent client", "Tenant principal"],
            ["Registry + discovery", "Versioned tool metadata"],
            ["Policy + approvals", "Scopes; risk / consent"],
            ["Invocation ledger", "Key / hash / state"],
            ["Quota + scheduler", "Per-server bulkhead"],
            ["Protocol connector", "Negotiation; schemas"],
            ["Authorized MCP server", "Bounded tool execution"],
            ["Audit + result", "Redaction; provenance"],
        ],
        ["Agent", "Gateway", "Registry", "Policy", "Server"],
        [(0, 1, "Discover relevant tools"),
         (1, 2, "Authorized metadata query"),
         (2, 1, "Tool/schema revision"),
         (0, 1, "Invoke revision + stable key"),
         (1, 3, "Reauthorize; approval if needed"),
         (3, 1, "Scoped decision / short validity"),
         (1, 4, "Validate schema; bounded call"),
         (4, 1, "Result / UNKNOWN; audited response")],
    ),
    "twitter": (
        "Timelines: hybrid fan-out with current post and policy hydration",
        [
            ["Post API + authority", "Idempotency; versions"],
            ["SQL + outbox", "Post / policy truth"],
            ["Kafka + fan-out", "Bounded recipient chunks"],
            ["Feed pointer store", "Ordinary authors"],
            ["Celebrity author streams", "Bounded read-time merge"],
            ["Feed API", "Merge candidate pointers"],
            ["Current post + policy", "Hydrate; filter deletes"],
            ["Visible page", "Stable cursor; freshness"],
        ],
        ["Author", "Post DB", "Fan-out", "Feed API", "Policy"],
        [(0, 1, "Post + retry identity + outbox txn"),
         (1, 0, "Durably accepted post/version"),
         (1, 2, "Outbox / Kafka delivery"),
         (2, 2, "Idempotent recipient pointer chunks"),
         (3, 2, "Read pointers / merge celebrity streams"),
         (3, 4, "Hydrate current posts / membership"),
         (4, 3, "Exclude deleted / blocked / private"),
         (3, 3, "Return bounded page / cursor")],
    ),
    "ecommerce": (
        "Checkout: authoritative holds, durable orders and uncertain payments",
        [
            ["Catalog + search", "Advisory discovery"],
            ["Checkout + quote", "Auth; stable intent"],
            ["Inventory authority", "Conditional expiring holds"],
            ["Order DB + outbox", "Order / response / intent"],
            ["Payment adapter", "Stable provider attempt"],
            ["External provider", "Outside local ACID"],
            ["Webhook + reconciler", "UNKNOWN / ledger / CAS"],
            ["Kafka + downstream", "Fulfillment / notification"],
        ],
        ["Client", "Checkout", "Inventory", "Order DB", "Provider"],
        [(0, 1, "Stable checkout key + quote"),
         (1, 2, "Conditional hold; stable identity"),
         (1, 3, "Order + payment intent + outbox"),
         (3, 1, "Committed PENDING_PAYMENT"),
         (1, 4, "Authorize: stable attempt key"),
         (4, 1, "Success / rejection / UNKNOWN"),
         (1, 2, "Known auth success: allocate via CAS"),
         (1, 3, "Persist CAPTURE_PENDING + intent"),
         (1, 4, "Capture: stable operation key"),
         (4, 1, "Captured / failed / UNKNOWN"),
         (1, 3, "Confirm or reconcile; never guess")],
    ),
    "chat": (
        "Chat: ordered durable acceptance and repairable online delivery",
        [
            ["Client + gateway", "Auth; bounded buffers"],
            ["Conversation authority", "Membership; sequence"],
            ["Message DB + outbox", "Dedupe; durable history"],
            ["Kafka + delivery", "At-least-once fan-out"],
            ["Directory / presence", "Ephemeral leases"],
            ["Online gateways", "Device delivery / dedupe"],
            ["History sync API", "Current membership"],
            ["Device cursors", "Repair gaps; read receipt"],
        ],
        ["Sender", "Authority", "History DB", "Delivery", "Device"],
        [(0, 1, "Client ID + message; membership"),
         (1, 2, "Sequence + dedupe + outbox txn"),
         (2, 0, "Durably accepted sequence 42"),
         (2, 3, "Outbox / Kafka; duplicate possible"),
         (3, 4, "Online event; stable identity"),
         (4, 4, "Persist / dedupe / acknowledge"),
         (4, 1, "Reconnect sync after cursor"),
         (1, 4, "Authorized ordered missing history")],
    ),
}


def text(x: int, y: int, value: str, size: int = 18) -> str:
    return f'<text x="{x}" y="{y}" font-size="{size}">{escape(value)}</text>'


def frame(title: str, height: int) -> list[str]:
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="{height}" '
        f'viewBox="0 0 1600 {height}" role="img">',
        f"<title>{escape(title)}</title>",
        '<defs><marker id="arrow" markerWidth="10" markerHeight="8" refX="9" '
        'refY="4" orient="auto"><path d="M0 0L10 4L0 8Z" fill="#506078"/>'
        "</marker></defs>",
        f'<rect width="1600" height="{height}" fill="white"/>',
        '<g font-family="Arial,sans-serif" fill="#172b4d">',
        text(30, 42, title, 26),
        text(30, 76, "Original proposed design; not Target internals. "
             "Read numbered flows and contracts in the answer.", 17),
    ]


def arrow(x1: int, y1: int, x2: int, y2: int) -> str:
    return (f'<path d="M{x1} {y1}L{x2} {y2}" stroke="#506078" '
            'stroke-width="2" fill="none" marker-end="url(#arrow)"/>')


def architecture(title: str, nodes: list[list[str]]) -> str:
    parts = frame(title, 620)
    for i, labels in enumerate(nodes):
        x, y = 30 + (i % 4) * 395, 160 + (i // 4) * 220
        parts.append(f'<rect x="{x}" y="{y}" width="350" height="110" '
                     'rx="10" fill="#eaf2ff" stroke="#5479ab" stroke-width="2"/>')
        for line, label in enumerate(labels):
            parts.append(text(x + 14, y + 38 + 32 * line, label, 19 if line == 0 else 17))
        if i % 4 != 3:
            parts.append(arrow(x + 350, y + 55, x + 392, y + 55))
    parts.extend([
        text(30, 130, "Upper row: primary authority / ingestion boundary", 19),
        text(30, 350, "Lower row: related serving / control path (see answer for cross-row dependencies)", 19),
        text(30, 565, "Arrows show logical dependency flow, not shared transactions or guaranteed synchronous calls.", 18),
        "</g></svg>\n",
    ])
    return "\n".join(parts)


def sequence(title: str, actors: list[str], steps: list[tuple[int, int, str]]) -> str:
    height = max(900, 230 + 85 * len(steps))
    parts = frame(title + " - sequence", height)
    xs = [100 + i * 350 for i in range(len(actors))]
    for x, actor in zip(xs, actors):
        parts.extend([
            f'<rect x="{x - 85}" y="110" width="170" height="48" '
            'rx="8" fill="#eef8ef" stroke="#5f8865"/>',
            text(x - 70, 141, actor, 18),
            f'<path d="M{x} 160V{height - 60}" stroke="#97a4b5" stroke-dasharray="6 5"/>',
        ])
    for number, (a, b, label) in enumerate(steps, 1):
        y = 195 + (number - 1) * 85
        label_y = y + 15
        if a == b:
            x = xs[a]
            parts.append(f'<path d="M{x} {y}h45v25h-45" stroke="#506078" '
                         'fill="none" marker-end="url(#arrow)"/>')
            label_x = max(25, min(x - 150, 1000))
            label_y = y - 8
        else:
            parts.append(arrow(xs[a], y + 28, xs[b], y + 28))
            label_x = max(25, min(min(xs[a], xs[b]) + 15, 990))
        parts.append(text(label_x, label_y, f"{number}. {label}", 17))
    parts.extend(["</g></svg>\n"])
    return "\n".join(parts)


def outputs() -> dict[Path, str]:
    result = {}
    for slug, (title, nodes, actors, steps) in DIAGRAMS.items():
        result[ROOT / "diagrams" / f"{slug}-architecture.svg"] = architecture(title, nodes)
        result[ROOT / "diagrams" / f"{slug}-sequence.svg"] = sequence(title, actors, steps)
    return result


if __name__ == "__main__":
    for path, content in outputs().items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(content)
    print(f"Rendered {len(DIAGRAMS) * 2} original SVG diagrams")
