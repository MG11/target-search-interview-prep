"""Validate original playbook structure, runnable examples and regression tests."""

import ast
from contextlib import redirect_stdout
import importlib
from io import StringIO
import math
from pathlib import Path
import re
import runpy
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
            assert (path.parent / target_path).is_file(), (path, target)
            if "#" in target and target_path.endswith(".md"):
                anchor = unquote(target.split("#", 1)[1])
                headings = re.findall(
                    r"^#{1,6}\s+(.+)$", (path.parent / target_path).read_text(), re.M,
                )
                slugs = {
                    re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
                    for heading in headings
                }
                assert anchor in slugs, (path, target, "missing heading anchor")
        if path in questions:
            assert set(re.findall(r"\bS\d{2}\b", text)) <= source_ids, path
        for block in re.findall(r"^```python\n(.*?)^```", text, re.M | re.S):
            # Syntax only: the intentionally unsafe review example is never executed.
            ast.parse(block, filename=str(path))
    for path in ROOT.rglob("*.py"):
        compile(path.read_text(), str(path), "exec")
    print("36 historical answer files; frameworks, matrix, source IDs, links and Python compilation valid")


def validate_round_two() -> None:
    root = ROOT / "round-02-system-design"
    expected = {
        "P01-search-platform": "search",
        "P02-streaming-index": "streaming",
        "P03-serving-aggregation": "aggregation",
        "R01-distributed-logging": "logging",
        "R02-project-evolution": "project",
        "R03-chat": "chat",
        "R04-agentic-platform": "agentic",
        "R05-mcp-tools": "mcp",
        "R06-ecommerce": "ecommerce",
        "R07-twitter": "twitter",
    }
    answers = sorted((root / "individual-solutions").glob("[PR][0-9][0-9]-*.md"))
    assert {path.stem for path in answers} == set(expected)
    for path in answers:
        text = path.read_text()
        assert numbered_sections(path) == list(range(1, 16)), path
        assert "> **" in text, (path, "provenance header")
        assert "https://" in text or "](../../sources.md)" in text, (path, "source link")
        for kind in ("architecture", "sequence"):
            diagram = f"../diagrams/{expected[path.stem]}-{kind}.svg"
            assert f"]({diagram})" in text, (path, diagram)
        assert "follow-up" in text.lower(), path
        assert "worked example" in text.lower() or "worked race" in text.lower(), path
        assert "60-minute" in text and "55-60" in text, (path, "practice route")
        route = text.split("**60-minute", 1)[1].split("## 1.", 1)[0]
        intervals = [(int(start), int(end)) for start, end in
                     re.findall(r"\b(\d+)-(\d+)\b", route)]
        assert intervals[0][0] == 0 and intervals[-1][1] == 60, path
        assert all(start < end for start, end in intervals), path
        assert all(left[1] == right[0] for left, right in
                   zip(intervals, intervals[1:])), path
        assert "```mermaid" not in text, path
    coverage = (root / "coverage.md").read_text()
    assert re.findall(r"^\| (Q\d{2}) \|", coverage, re.M) == [
        f"Q{number:02d}" for number in range(1, 11)
    ]
    for path in answers:
        assert path.name in coverage, (path, "coverage")
        for index in (root / "README.md", root / "individual-solutions/README.md"):
            assert path.name in index.read_text(), (path, index)
    sources = (root / "sources.md").read_text()
    for letter in "ABCDEFGHIJKLMNOP":
        assert f"R2-{letter}" in sources, letter
    assert "eight report-derived" in coverage.lower()
    assert "two original-only" in coverage.lower()
    definitions = runpy.run_path(str(root / "render_diagrams.py"))
    rendered = definitions["outputs"]()
    assert len(rendered) == 20
    assert set((root / "diagrams").glob("*.svg")) == set(rendered)
    for path, content in rendered.items():
        assert path.read_text() == content, (path, "regenerate diagrams")
        svg = ET.fromstring(content)
        assert svg.attrib["width"] == "1600"
        assert svg.find("{http://www.w3.org/2000/svg}title") is not None
    assert 45 + 40 + 35 + 35 + 25 == 180
    assert 90 + 90 + 60 + 60 == 300
    assert 60 + 90 + 60 + 60 + 30 + 30 == 330
    assert 500_000 + 12_000_000 / 120 == 600_000
    assert math.isclose(100_000 * 3_000 * 365 / 1e9, 109.5)
    print("10 new standalone 15-section HLDs; 20 reproducible SVGs; coverage/indexes and arithmetic valid")


def validate_public_payload() -> None:
    forbidden_suffixes = {".pdf", ".zip", ".pyc", ".pyo", ".html", ".env"}
    patterns = [
        re.compile(r"(?:gh[pousr]_|github_pat_)[A-Za-z0-9_]{20,}"),
        re.compile(r"AKIA[A-Z0-9]{16}"),
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
        re.compile(r"[A-Za-z0-9_.+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    ]
    local_paths = ("/" + "Users" + "/", "/" + "home" + "/", "/" + "root" + "/")
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".git" in path.relative_to(ROOT).parts:
            continue
        assert path.suffix not in forbidden_suffixes, (path, "private/generated payload")
        assert not path.name.startswith(".env"), (path, "environment payload")
        assert not {"__pycache__", ".venv", "venv", "node_modules"}.intersection(path.parts), path
        if path.suffix not in {".md", ".py", ".svg"}:
            continue
        text = path.read_text()
        assert not any(prefix in text for prefix in local_paths), (path, "local path")
        assert not any(pattern.search(text) for pattern in patterns), (path, "secret/contact pattern")
    print("Public-payload scan: no secret/contact patterns, local paths, raw documents or caches")


def validate_diagrams_and_arithmetic() -> None:
    diagrams = ROOT / "diagrams"
    assert len(list(diagrams.glob("*.svg"))) == len(list(diagrams.glob("*.png"))) == 4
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
    print("Four SVG/PNG pairs and worked capacity/study-plan arithmetic valid")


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
    validate_round_two()
    validate_diagrams_and_arithmetic()
    validate_demos()
    validate_public_payload()
    suite = unittest.defaultTestLoader.loadTestsFromModule(
        importlib.import_module("practice.test_practice"),
    )
    count = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=1).run(suite)
    if not result.wasSuccessful():
        raise SystemExit(1)
    print(f"{count} focused edge/replay/concurrency tests passed")
