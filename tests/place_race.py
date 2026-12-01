"""A kit for the tests of several processes making one place at once (the loop's server and the agent's server start together in a
benchmark): real worker processes, started once, that are released together by a barrier and each open the same missing place and
write one note to it. The cost of starting a process is paid once, so a test can repeat the race many times."""
from __future__ import annotations

import multiprocessing
import queue
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

WAIT_S = 120                                            # the longest a worker or the test waits for the others before giving up


@dataclass(frozen=True)
class Outcome:
    """What one worker found: `status` is "ok" or "error"; `detail` the reply's first line, or the error it raised."""
    producer: str
    status: str
    detail: str


def _work(barrier, jobs, results) -> None:
    import loci  # imported before the first job, so the workers reach the barrier together

    while (job := jobs.get(timeout=WAIT_S)) is not None:
        place, producer = job
        try:
            barrier.wait(timeout=WAIT_S)
            with loci.open(place, create=True, producer=producer) as memory:
                reply = memory.remember({"note": f"written by {producer}"})
            results.put(Outcome(producer, "ok", reply.text.splitlines()[0]))
        except BaseException as error:  # noqa: BLE001  an error in a worker is a finding, reported to the test
            results.put(Outcome(producer, "error", f"{type(error).__name__}: {error}"))


@contextmanager
def racers(producers: tuple[str, ...]) -> Iterator[callable]:
    """Start one worker process per producer; yields `race(place) -> list[Outcome]`, which sends every worker to open `place` (a
    missing one) at the same moment and returns what each found, in producer order."""
    context = multiprocessing.get_context("spawn")
    barrier, results = context.Barrier(len(producers)), context.Queue()
    jobs = [context.Queue() for _ in producers]
    workers = [context.Process(target=_work, args=(barrier, queue_, results), daemon=True) for queue_ in jobs]
    for worker in workers:
        worker.start()

    def race(place: Path) -> list[Outcome]:
        for producer, jobs_ in zip(producers, jobs, strict=True):
            jobs_.put((str(place), producer))
        found = {}
        for _ in producers:
            try:
                outcome = results.get(timeout=WAIT_S)
            except queue.Empty:
                raise TimeoutError(f"the workers did not all answer for {place}") from None
            found[outcome.producer] = outcome
        return [found[producer] for producer in producers]

    try:
        yield race
    finally:
        for jobs_ in jobs:
            jobs_.put(None)
        for worker in workers:
            worker.join(timeout=30)
            if worker.is_alive():
                worker.terminate()
