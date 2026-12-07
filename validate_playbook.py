"""Validate original playbook structure, runnable examples and regression tests."""

import ast
from contextlib import redirect_stdout
import importlib
from io import StringIO
import math
from pathlib import Path
import re
import struct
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
    }
    for function, output in expected.items():
        stream = StringIO()
        with redirect_stdout(stream):
            function()
        assert stream.getvalue() == output, function.__name__
    print("Four end-to-end demos match documented outputs exactly")


if __name__ == "__main__":
    validate_documents()
    validate_diagrams_and_arithmetic()
    validate_demos()
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        importlib.import_module("practice.test_practice"),
    )
    count = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"{count} focused edge/replay/concurrency tests passed")
