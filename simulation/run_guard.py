"""Spot runs that were cut short inside run_phase4 and run_phase5.

Those two runners log the error, stop their step loop and still return a
result with no "completed" or "run_error" key. The log record is the only
sign, so the validation scripts collect it here.
"""

import logging
from contextlib import contextmanager
from typing import Iterator, List

RUNNER_LOGGERS = ('p4_', 'p5_')


class _Collect(logging.Handler):
    """Keep the error messages logged by the phase 4 and 5 runners."""

    def __init__(self) -> None:
        super().__init__(level=logging.ERROR)
        self.errors: List[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        if record.name.startswith(RUNNER_LOGGERS):
            self.errors.append(f"{record.name}: {record.getMessage()}")


@contextmanager
def runner_errors() -> Iterator[List[str]]:
    """Yield a list that fills with the runner errors logged in this block."""
    handler = _Collect()
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        yield handler.errors
    finally:
        root.removeHandler(handler)
