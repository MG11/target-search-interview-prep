"""Local delivered-prefix model; not a Kafka client or durable ownership store."""

from collections import deque
from threading import Lock


class PartitionProgress:
    def __init__(self, epoch: int, next_offset: int) -> None:
        if (type(epoch) is not int or epoch < 0
                or type(next_offset) is not int or next_offset < 0):
            raise ValueError("epoch and next_offset must be nonnegative integers")
        self.epoch = epoch
        self._next_offset = next_offset
        self._last_delivered = next_offset - 1
        self._pending: deque[int] = deque()
        self._completed: dict[int, bool] = {}
        self._lock = Lock()

    def delivered(self, offset: int) -> None:
        with self._lock:
            if type(offset) is not int or offset <= self._last_delivered:
                raise ValueError("delivered offsets must strictly increase")
            self._pending.append(offset)
            self._completed[offset] = False
            self._last_delivered = offset

    def complete(self, offset: int, epoch: int) -> int:
        with self._lock:
            if type(epoch) is not int or epoch != self.epoch:
                raise ValueError("completion belongs to a stale assignment epoch")
            if type(offset) is not int or offset not in self._completed:
                raise ValueError("completion must reference a pending delivered offset")
            self._completed[offset] = True
            while self._pending and self._completed[self._pending[0]]:
                completed = self._pending.popleft()
                del self._completed[completed]
                self._next_offset = completed + 1
            return self._next_offset

    @property
    def next_offset(self) -> int:
        with self._lock:
            return self._next_offset
