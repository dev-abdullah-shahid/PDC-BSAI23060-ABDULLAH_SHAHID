"""
Circuit Breaker Pattern for LLM API calls.

States:
  CLOSED   → Normal operation. Requests flow through.
  OPEN     → Too many failures. Requests are blocked instantly (fail-fast).
  HALF_OPEN → Testing if the service recovered. One probe request allowed.
"""

import time
import threading
from enum import Enum


class State(Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreakerOpenError(Exception):
    """Raised when a call is attempted while the circuit is OPEN."""
    pass


class CircuitBreaker:
    def __init__(
        self,
        failure_threshold: int = 3,
        recovery_timeout: float = 15.0,
        success_threshold: int = 2,
    ):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.success_threshold = success_threshold

        self._state = State.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._opened_at: float | None = None
        self._lock = threading.Lock()

    @property
    def state(self) -> State:
        with self._lock:
            if self._state == State.OPEN:
                if time.time() - self._opened_at >= self.recovery_timeout:
                    self._state = State.HALF_OPEN
                    self._success_count = 0
            return self._state

    def call(self, func, *args, **kwargs):
        current_state = self.state

        if current_state == State.OPEN:
            raise CircuitBreakerOpenError(
                "Circuit breaker is OPEN. LLM service is unavailable."
            )

        try:
            result = func(*args, **kwargs)
            self._on_success()
            return result
        except Exception as exc:
            self._on_failure()
            raise exc

    def _on_success(self):
        with self._lock:
            if self._state == State.HALF_OPEN:
                self._success_count += 1
                if self._success_count >= self.success_threshold:
                    self._state = State.CLOSED
                    self._failure_count = 0
                    self._success_count = 0
            elif self._state == State.CLOSED:
                self._failure_count = 0

    def _on_failure(self):
        with self._lock:
            if self._state == State.HALF_OPEN:
                self._state = State.OPEN
                self._opened_at = time.time()
            elif self._state == State.CLOSED:
                self._failure_count += 1
                if self._failure_count >= self.failure_threshold:
                    self._state = State.OPEN
                    self._opened_at = time.time()

    def get_status(self) -> dict:
        s = self.state
        info = {"state": s.value, "failure_count": self._failure_count}
        if s == State.OPEN and self._opened_at:
            remaining = max(
                0, self.recovery_timeout - (time.time() - self._opened_at)
            )
            info["recovery_in_seconds"] = round(remaining, 1)
        return info