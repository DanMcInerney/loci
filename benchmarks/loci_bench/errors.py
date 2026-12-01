"""The bench's one error type: loci's `LociError` shape (code, message, where, allowed), copied so that loci_bench never imports loci
(benchmarks talk to loci only through `loci serve`)."""
from __future__ import annotations

from typing import Any


class BenchError(Exception):
    """`code` is stable and machine-readable; `message` says what is wrong; `where` names the argument, field or file;
    `allowed` lists what would have been accepted."""

    def __init__(self, code: str, message: str, *, where: str | None = None, allowed: list[str] | None = None):
        self.code, self.message, self.where, self.allowed = code, message, where, list(allowed or [])
        super().__init__(str(self))

    def __str__(self) -> str:
        text = f"{self.code}: {self.message}"
        if self.where:
            text += f" (at {self.where})"
        if self.allowed:
            text += "; allowed: " + "; ".join(self.allowed)
        return text

    def as_dict(self) -> dict[str, Any]:
        return {"error": self.code, "message": self.message, "where": self.where, "allowed": self.allowed}

    def __reduce__(self) -> tuple:
        """Pickled whole, so an error raised in a worker process reaches its parent as it was raised."""
        return _restore, (self.code, self.message, self.where, self.allowed)


def _restore(code: str, message: str, where: str | None, allowed: list[str]) -> BenchError:
    return BenchError(code, message, where=where, allowed=allowed)
