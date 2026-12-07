from dataclasses import dataclass
import json
from threading import Lock
from typing import Iterable, Iterator


@dataclass(frozen=True)
class ProductEvent:
    product_id: str
    version: int
    title: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.product_id, str) or not self.product_id.strip():
            raise ValueError("id must be a nonempty string")
        if type(self.version) is not int or self.version < 0:
            raise ValueError("version must be a nonnegative integer")
        if self.title is not None and (
            not isinstance(self.title, str) or not self.title.strip()
        ):
            raise ValueError("title must be nonempty or null for a deletion")


@dataclass(frozen=True)
class ParseIssue:
    line_number: int
    reason: str


def parse_events(lines: Iterable[str]) -> Iterator[ProductEvent | ParseIssue]:
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            yield ParseIssue(number, "invalid JSON")
            continue
        if not isinstance(record, dict):
            yield ParseIssue(number, "record must be an object")
            continue
        if not {"id", "version", "title"} <= record.keys():
            yield ParseIssue(number, "id, version and title are required")
            continue
        try:
            event = ProductEvent(record["id"], record["version"], record["title"])
        except ValueError as error:
            yield ParseIssue(number, str(error))
            continue
        yield event


class VersionedIndex:
    """In-memory atomic latest-state simulation, not a durable search engine."""

    def __init__(self) -> None:
        self._events: dict[str, ProductEvent] = {}
        self._lock = Lock()

    def apply(self, event: ProductEvent) -> bool:
        with self._lock:
            previous = self._events.get(event.product_id)
            if (previous is not None and event.version == previous.version
                    and event != previous):
                raise ValueError("same source version has conflicting payload")
            if previous is not None and event.version <= previous.version:
                return False
            self._events[event.product_id] = event
            return True

    def get(self, product_id: str) -> ProductEvent | None:
        with self._lock:
            event = self._events.get(product_id)
            return event if event is not None and event.title is not None else None
