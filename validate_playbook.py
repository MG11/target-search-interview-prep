"""Validate original playbook structure, runnable examples and regression tests."""

import ast
from contextlib import redirect_stdout
import importlib
import importlib.util
from io import StringIO
import math
from pathlib import Path
import re
import struct
import sys
import unittest
from urllib.parse import unquote
import xml.etree.ElementTree as ET

from practice import demo


ROOT = Path(__file__).resolve().parent


def numbered_sections(path: Path) -> list[int]:
    return [int(value) for value in re.findall(r"^## (\d+)\.", path.read_text(), re.M)]


def validate_documents() -> None:
    questions = sorted((ROOT / "questions").glob("[A-Z][0-9][0-9]-*.md"))
    assert len(questions) == 34, len(questions)
    ids = {path.name.split("-")[0] for path in questions}
    matrix = (ROOT / "questions/README.md").read_text()
    matrix_ids = re.findall(r"^\| ([A-Z]\d{2}) \|", matrix, re.M)
    assert len(matrix_ids) == len(ids) and set(matrix_ids) == ids
    candidate = {"T09", "J03", "J04", "J05", "C01", "C02", "C08",
                 "L01", "D01", "B01", "B06"}
    tagged = {"C03", "C04", "C05", "C06", "C07"}
    official = {"B02", "B05", "B07", "B08"}
    assert candidate | tagged | official <= ids
    assert not (candidate & tagged or candidate & official or tagged & official)
    synthesis = ids - candidate - tagged - official
    assert tuple(map(len, (candidate, tagged, official, synthesis))) == (11, 5, 4, 14)

    for path in questions:
        category = path.name[0]
        expected = {"T": 7, "J": 7, "C": 5, "L": 12, "M": 9, "D": 6, "B": 4}[category]
        assert numbered_sections(path) == list(range(1, expected + 1)), path
    hlds = sorted(ROOT.glob("0*.md"))
    assert len(hlds) == 2
    for path in hlds:
        assert numbered_sections(path) == list(range(1, 16)), path
        intervals = re.findall(r"\| (\d+)-(\d+) \|", path.read_text())
        assert sum(int(end) - int(start) for start, end in intervals) == 60

    source_ids = set(re.findall(r"^\| (S\d{2}) \|", (ROOT / "sources.md").read_text(), re.M))
    assert source_ids == {f"S{number:02d}" for number in range(1, 13)}
    for path in ROOT.rglob("*.md"):
        text = path.read_text()
        assert len(re.findall(r"^```", text, re.M)) % 2 == 0, path
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if target.startswith(("https://", "http://", "#")):
                continue
            target_path = unquote(target.split("#")[0])
            resolved = path.parent / target_path
            assert resolved.is_file(), (path, target)
            if "#" in target and resolved.suffix == ".md":
                fragment = unquote(target.split("#", 1)[1])
                headings = re.findall(r"^#{1,6}\s+(.+)$", resolved.read_text(), re.M)
                anchors = {
                    re.sub(r"[^\w\s-]", "", heading.lower()).replace(" ", "-")
                    for heading in headings
                }
                assert fragment in anchors, (path, target)
        if path in questions:
            assert set(re.findall(r"\bS\d{2}\b", text)) <= source_ids, path
        for block in re.findall(r"^```python\n(.*?)^```", text, re.M | re.S):
            # Syntax only: the intentionally unsafe review example is never executed.
            ast.parse(block, filename=str(path))
    for path in ROOT.rglob("*.py"):
        ast.parse(path.read_text(), filename=str(path))
    print("36 answer files; category frameworks, matrix, source IDs, links and Python syntax valid")


def validate_diagrams_and_arithmetic() -> None:
    diagrams = ROOT / "diagrams"
    expected = {
        "search-architecture", "search-sequence",
        "reviews-architecture", "reviews-sequence",
    }
    detailed = {
        "product-search": ROOT / "01-product-search.md",
        "ratings-reviews": ROOT / "02-ratings-reviews.md",
        "search-fundamentals": ROOT / "questions/T01-search-fundamentals.md",
        "hybrid-search": ROOT / "questions/T02-hybrid-search.md",
        "kafka-correctness": ROOT / "questions/T03-kafka-correctness.md",
        "kafka-streams": ROOT / "questions/T04-kafka-streams.md",
        "consumer-lag": ROOT / "questions/T05-consumer-lag.md",
        "redis-cache": ROOT / "questions/T06-redis.md",
        "search-migration": ROOT / "questions/T07-search-migration.md",
        "tail-latency": ROOT / "questions/T08-tail-latency.md",
        "cap-consistency": ROOT / "questions/T09-cap.md",
        "notifications": ROOT / "questions/L01-notifications.md",
        "rate-limiter": ROOT / "questions/M01-rate-limiter.md",
    }
    expected.update(f"{name}-detailed" for name in detailed)
    assert {path.stem for path in diagrams.glob("*.svg")} == expected
    assert {path.stem for path in diagrams.glob("*.png")} == expected
    for name, answer in detailed.items():
        assert re.search(
            rf"!\[[^\]]+\]\([^)\n]*diagrams/{name}-detailed\.png\)",
            answer.read_text(),
        ), answer
        if name in {"notifications", "rate-limiter"}:
            assert re.findall(r"^#### (\d+)\.", answer.read_text(), re.M) == [
                str(number) for number in range(1, 16)
            ], answer
    for svg in diagrams.glob("*.svg"):
        ET.parse(svg)
        data = svg.with_suffix(".png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        width, height = struct.unpack(">II", data[16:24])
        assert width == 1600 and height >= 600
    assert math.isclose(10_000_000 * 768 * 4 / 1e9, 30.72)
    assert math.isclose((50 * 2.5 + 30.72) * 2, 311.44)
    assert math.isclose(1000 * 2000 * 86400 * 3 * 3 / 1e12, 1.5552)
    assert math.isclose(10_000_000 * 2000 * 365 / 1e12, 7.3)
    assert 5000 + 600_000 / 300 == 7000
    assert 90 + 75 + 75 + 60 + 60 + 45 + 30 + 45 == 480
    assert math.isclose(0.99 ** 10, 0.9043820750088044)
    assert math.isclose((12 - 4 + 2 - 5) / (3 - 1), 2.5)
    print("17 SVG/PNG pairs, 13 diagram-answer mappings and worked arithmetic valid")


def validate_round_three() -> None:
    round_dir = ROOT / "round-03-search-hld"
    for name in ("README.md", "framework.md", "sources.md", "concepts.md",
                 "coverage.md", "mock-interview.md", "study-plan.md",
                 "final-day.md", "review.md", "individual-solutions/README.md",
                 "diagrams/text-diagrams.md", "diagrams/render_diagrams.py"):
        assert (round_dir / name).is_file(), name
    answers = sorted((round_dir / "individual-solutions").glob("H*.md"))
    assert [path.name[:3] for path in answers] == [f"H0{n}" for n in range(1, 9)]
    provenance = "> **Provenance:** ENGINEERING SYNTHESIS. **Practice only**"
    embedded: set[str] = set()
    for path in answers:
        text = path.read_text()
        assert numbered_sections(path) == list(range(1, 16)), path
        route = text.split("## 60-minute interview route", 1)[1].split("\n## ", 1)[0]
        intervals = re.findall(r"^\| (\d+)-(\d+) \|", route, re.M)
        assert sum(int(end) - int(start) for start, end in intervals) == 60, path
        assert text.count(provenance) == 1, path
        assert "## Interviewer follow-ups" in text and "## Two-minute spoken close" in text
        stems = re.findall(r"!\[[^\]]+\]\(\.\./diagrams/([a-z0-9-]+)\.png\)", text)
        assert len(stems) == len(set(stems)) == 2, path
        for stem in stems:
            assert f"(../diagrams/{stem}.svg)" in text, (path, stem)
        embedded.update(stems)
        assert text.count("## Prerequisites\n") == 1, path
        before, after = text.split("## Prerequisites\n", 1)
        prerequisites, _, following = after.partition("\n## ")
        assert following.startswith("60-minute interview route\n"), path
        assert "## 60-minute interview route" not in before, path
        assert "](../concepts.md#c" in prerequisites, path
        own = int(path.name[2])
        assert all(int(n) < own for n in re.findall(r"\]\(H0(\d)-", prerequisites)), path
        checks = prerequisites.split("**Self-check**\n", 1)[1]
        assert re.findall(r"^(\d)\. ", checks, re.M) == ["1", "2", "3"], path

    readme = (round_dir / "README.md").read_text()
    headings = ("## Priority checklist", "## Fundamentals to refresh",
                "## Ready-for-round criteria")
    positions = [readme.index(heading) for heading in headings]
    assert positions == sorted(positions)
    checklist = re.findall(
        r"^- \[ \] \*\*(\d)\. \[[^\]]+\]\(individual-solutions/(H0\d)-", readme, re.M,
    )
    assert checklist == [(str(n), f"H0{n}") for n in range(1, 9)], checklist
    prerequisite_links = re.findall(
        r"^  - Prerequisites \(\[full list and self-check\]"
        r"\(individual-solutions/(H0\d)-[a-z0-9-]+\.md#prerequisites\)\):",
        readme, re.M,
    )
    assert prerequisite_links == [f"H0{n}" for n in range(1, 9)], prerequisite_links
    for nav, link in (("README.md", "round-03-search-hld/README.md#priority-checklist"),
                      ("rounds/README.md", "../round-03-search-hld/README.md#priority-checklist")):
        assert f"]({link})" in (ROOT / nav).read_text(), nav

    concepts = (round_dir / "concepts.md").read_text()
    assert re.findall(r"^## C(\d+)\. ", concepts, re.M) == [str(n) for n in range(1, 11)]
    for section in re.split(r"^## C\d+\. ", concepts, flags=re.M)[1:]:
        steps = re.findall(r"^\*\*(\d)\. [A-Z]", section, re.M)
        assert steps == [str(n) for n in range(1, 8)], section[:60]

    diagrams = round_dir / "diagrams"
    svgs = {path.stem for path in diagrams.glob("*.svg")}
    assert len(embedded) == 16 and svgs == embedded
    assert {path.stem for path in diagrams.glob("*.png")} == embedded
    for stem in sorted(embedded):
        ET.parse(diagrams / f"{stem}.svg")
        data = (diagrams / f"{stem}.png").read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n", stem
        width, height = struct.unpack(">II", data[16:24])
        assert width == 1600 and height >= 600, stem
    spec = importlib.util.spec_from_file_location(
        "round3_render_diagrams", diagrams / "render_diagrams.py",
    )
    renderer = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = renderer
    spec.loader.exec_module(renderer)
    assert renderer.check_outputs() == []

    stream = StringIO()
    with redirect_stdout(stream):
        demo.search_hld_demo()
    assert f"```text\n{stream.getvalue()}```" in (ROOT / "practice/README.md").read_text()
    assert math.ceil(100 / 0.03) == 3334
    assert 100 + 400 + 1600 + 3200 == 5300
    assert round(1 - 0.99 ** 8, 3) == 0.077
    assert math.ceil(math.e / 1e-4) * 5 * 4 == 543_660
    print("Round 3: 8 HLDs with prerequisites, checklist order, C1-C10, 16 SVG/PNG pairs, renderer and arithmetic valid")


def validate_demos() -> None:
    expected = {
        demo.coding_demo: (
            "rotting: 4\nzigzag: [[1], [3, 2]]\n"
            "anagrams: [['eat', 'tea', 'ate'], ['tan', 'nat'], ['bat']]\n"
            "decoded: accaccacc\ncodec: 1,2,#,#,3,#,#\n"
            "inverted: 1,3,#,#,2,#,#\ncolors: [0, 0, 1, 1, 2, 2]\n"
            "brackets: True\ntop-k: ['bag', 'shoe']\n"
        ),
        demo.notifications_demo: "accepted\ncalls=1\nunknown\nsuppressed\n",
        demo.limiter_demo: "True\nTrue\nFalse\nTrue\n",
        demo.ingestion_demo: "line 2: invalid JSON\nNone\n",
        demo.search_hld_demo: (
            "rrf: A=0.031778 C=0.016393 B=0.016129\n"
            "filtered page: bounded_expansion hits=24 examined=2100 eligible=48 underfilled=False\n"
            "filtered rerank: exact_filtered hits=100 examined=5300 eligible=303 underfilled=False\n"
            "filtered no-exact: bounded_expansion hits=96 examined=5300 eligible=96 underfilled=True\n"
            "gate: applied/HELD applied/HELD applied/VISIBLE#1 applied/VISIBLE#2 stale/VISIBLE "
            "duplicate/VISIBLE applied/TOMBSTONED#3 applied/TOMBSTONED applied/VISIBLE#4\n"
            "as-of: 10:45=4.1 11:01=4.1 12:00=4.3\n"
            "count-min: width=27183 depth=5 bytes=543660 error_at_500k=50\n"
            "space-saving: tv=40(err 0) q96=20(err 19)\n"
            "ndcg@3: R7=0.6885 R8=0.8839 vector=0.3806\n"
            "vector recall@3=1.00 mrr=0.611\n"
        ),
    }
    for function, output in expected.items():
        stream = StringIO()
        with redirect_stdout(stream):
            function()
        assert stream.getvalue() == output, function.__name__
    print("Five end-to-end demos match documented outputs exactly")


if __name__ == "__main__":
    validate_documents()
    validate_diagrams_and_arithmetic()
    validate_round_three()
    validate_demos()
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        importlib.import_module("practice.test_practice"),
    )
    count = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"{count} focused edge/replay/concurrency tests passed")
