"""The dollar ledger of a paid field run (field_run): `Budget` reserves a launch's ceiling before it starts and settles it at
what the run cost."""
from __future__ import annotations

import threading


class Budget:
    """Dollars across workers: a launch reserves its ceiling first. When that would pass the total it waits for running
    launches to settle (they usually cost far less than their ceiling) and is refused only when nothing is running and it
    still does not fit. Regression: refusing at once skipped 7 of 36 calibration runs with $10.6 of $18 spent."""

    def __init__(self, total: float, spent: float = 0.0):
        self.total, self.spent, self.running = total, spent, 0
        self._done = threading.Condition()

    def reserve(self, amount: float) -> bool:
        with self._done:
            while self.spent + amount > self.total:
                if self.running == 0:
                    return False
                self._done.wait()
            self.spent += amount
            self.running += amount > 0
            return True

    def settle(self, reserved: float, actual: float | None) -> None:
        """Replace a reservation by what the run cost (unknown cost keeps the whole reservation)."""
        with self._done:
            self.spent += (reserved if actual is None else actual) - reserved
            self.running -= reserved > 0
            self._done.notify_all()
