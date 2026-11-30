from dataclasses import dataclass, replace
from enum import Enum
from threading import Lock
from typing import Mapping, Protocol


class Channel(str, Enum):
    EMAIL = "email"
    SMS = "sms"


class State(str, Enum):
    QUEUED = "queued"
    SENDING = "sending"
    ACCEPTED = "accepted"
    UNKNOWN = "unknown"
    FAILED = "failed"
    SUPPRESSED = "suppressed"


class ProviderUncertain(RuntimeError):
    pass


class ProviderRejected(RuntimeError):
    def __init__(self, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class Sender(Protocol):
    def send(self, key: str, recipient: str, body: str) -> str:
        """Return provider acceptance reference or raise a typed provider error."""
        ...


@dataclass(frozen=True)
class Intent:
    key: str
    recipient: str
    channel: Channel
    template: str
    variables: tuple[tuple[str, str], ...]


@dataclass(frozen=True)
class Delivery:
    intent: Intent
    state: State = State.QUEUED
    attempts: int = 0
    provider_ref: str | None = None
    retryable: bool = False


class RecordingSender:
    """Sandbox fake; accepted keys are deduplicated, no messages leave the process."""

    def __init__(self, outcomes: list[str] | None = None) -> None:
        self.calls = 0
        self._outcomes = list(outcomes or [])
        self._accepted: dict[str, str] = {}
        self._lock = Lock()

    def send(self, key: str, recipient: str, body: str) -> str:
        with self._lock:
            if key in self._accepted:
                return self._accepted[key]
            self.calls += 1
            outcome = self._outcomes.pop(0) if self._outcomes else "accept"
            if outcome == "uncertain":
                raise ProviderUncertain("provider outcome unknown")
            if outcome == "retryable":
                raise ProviderRejected("known rejection", retryable=True)
            if outcome == "reject":
                raise ProviderRejected("permanent rejection")
            if outcome != "accept":
                raise ValueError("unknown fake outcome")
            reference = f"fake-{self.calls}"
            self._accepted[key] = reference
            return reference


class NotificationService:
    """Single-process LLD simulation; in-memory state is not durable."""

    def __init__(
        self, senders: Mapping[Channel, Sender], templates: Mapping[str, str],
        preferences: Mapping[str, frozenset[Channel]], max_attempts: int = 3,
    ) -> None:
        if type(max_attempts) is not int or max_attempts <= 0:
            raise ValueError("max_attempts must be positive")
        self._senders = dict(senders)
        self._templates = dict(templates)
        self._preferences = dict(preferences)
        self._deliveries: dict[str, Delivery] = {}
        self._lock = Lock()
        self.max_attempts = max_attempts

    def submit(
        self, key: str, recipient: str, channel: Channel,
        template: str, variables: Mapping[str, str],
    ) -> Delivery:
        if (not isinstance(key, str) or not key
                or not isinstance(recipient, str) or not recipient
                or not isinstance(channel, Channel)):
            raise ValueError("key, recipient and a valid channel are required")
        if not isinstance(template, str) or not isinstance(variables, Mapping):
            raise ValueError("template must be a string and variables a mapping")
        if any(not isinstance(k, str) or not isinstance(v, str)
               for k, v in variables.items()):
            raise ValueError("template variables must be strings")
        if channel not in self._senders or template not in self._templates:
            raise ValueError("unsupported channel or template")
        try:
            self._templates[template].format_map(dict(variables))
        except (KeyError, ValueError, AttributeError, IndexError) as error:
            raise ValueError("invalid template variables or template") from error
        intent = Intent(key, recipient, channel, template, tuple(sorted(variables.items())))
        with self._lock:
            existing = self._deliveries.get(key)
            if existing is not None:
                if existing.intent != intent:
                    raise ValueError("same idempotency key with different payload")
                return existing
            delivery = Delivery(intent)
            self._deliveries[key] = delivery
            return delivery

    def get(self, key: str) -> Delivery:
        with self._lock:
            return self._deliveries[key]

    def dispatch(self, key: str) -> Delivery:
        with self._lock:
            delivery = self._deliveries[key]
            if delivery.state != State.QUEUED:
                return delivery
            intent = delivery.intent
            if intent.channel not in self._preferences.get(intent.recipient, frozenset()):
                result = replace(delivery, state=State.SUPPRESSED)
                self._deliveries[key] = result
                return result
            claimed = replace(delivery, state=State.SENDING, attempts=delivery.attempts + 1)
            self._deliveries[key] = claimed
        body = self._templates[intent.template].format_map(dict(intent.variables))
        try:
            reference = self._senders[intent.channel].send(key, intent.recipient, body)
        except ProviderUncertain:
            result = replace(claimed, state=State.UNKNOWN)
        except ProviderRejected as error:
            result = replace(claimed, state=State.FAILED, retryable=error.retryable)
        else:
            result = replace(claimed, state=State.ACCEPTED, provider_ref=reference)
        with self._lock:
            self._deliveries[key] = result
            return result

    def retry_known_failure(self, key: str) -> Delivery:
        with self._lock:
            delivery = self._deliveries[key]
            if (delivery.state != State.FAILED or not delivery.retryable
                    or delivery.attempts >= self.max_attempts):
                raise ValueError("only a bounded known retryable failure may be retried")
            result = replace(delivery, state=State.QUEUED, retryable=False)
            self._deliveries[key] = result
            return result
