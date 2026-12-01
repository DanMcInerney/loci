"""The statistics of the T3 benchmark (field_report, field_bench): paired differences over tasks with a Student-t interval, the
seeded bootstrap beside it, the exact McNemar test, and the stop rule of quick's two looks (FIELD-MISSIONS.md §3; benchmarks/field/).

The unit is the task: one number per task (a mean of per-slot differences), so the n here is tasks, never questions."""
from __future__ import annotations

import math
import random

MARGIN = 0.05                    # "not better": the one-sided 90% upper bound is below this
GUARD = 0.05                     # the confident-error guardrail: a "better" whose paired confidently_wrong rose by more is not a win
PRIMARY = "score_post_loss_memory"
SATURATED = 0.95                 # an arm pair at or above this on a task (or at or below 1 - this) is an anchor; a family every arm answers at it is inert
FAILS_GUARD = "better (fails the confident-error guardrail)"
TYPE_I = 0.083                   # two looks at 5% each, at half and all of the information (Pocock-style approximation)


def t_interval(diffs: list[float], confidence: float = 0.95) -> tuple[float, float, float] | None:
    """(mean, low, high) of DIFFS by Student's t (two-sided), or None with fewer than two."""
    n = len(diffs)
    if n < 2:
        return None
    from scipy.stats import t
    mean = sum(diffs) / n
    half = float(t.ppf(0.5 + confidence / 2, n - 1)) * math.sqrt(sum((d - mean) ** 2 for d in diffs) / (n - 1) / n)
    return mean, mean - half, mean + half


def upper_bound(diffs: list[float], confidence: float = 0.90) -> float | None:
    """The one-sided upper confidence bound of the mean of DIFFS (Student's t), or None with fewer than two."""
    n = len(diffs)
    if n < 2:
        return None
    from scipy.stats import t
    mean = sum(diffs) / n
    return mean + float(t.ppf(confidence, n - 1)) * math.sqrt(sum((d - mean) ** 2 for d in diffs) / (n - 1) / n)


def sequential(diffs: list[float], planned: int | None = None, looks: tuple[int, ...] | None = None,
               guard: float | None = None) -> dict:
    """The stop rule on the per-task differences (arm minus baseline) of the tasks that count. PLANNED is how many pairs ran
    (anchors and failed runs leave DIFFS shorter); LOOKS are the pairs at each look, cumulative (quick's two: its tasks per
    template times 1 and times 2; field_bench.look_sizes), None for a profile with a single look. Decisions:
      better / worse   the 95% interval excludes 0 (stop at any look);
      not better       the one-sided 90% upper bound is below +0.05 (stop);
      extend           a look that is not the last, undecided: run the next block of pairs;
      inconclusive at quick   the last of quick's looks, undecided.
    A profile with no looks, or more pairs than its last look, is no sequential design: the interval alone decides, at 5%
    ("inconclusive" when it does not). GUARD is the paired rise of `confidently_wrong` (arm minus baseline, point estimate, None
    when unknown): a "better" with a rise above the guardrail is FAILS_GUARD, a stop that is not a win."""
    planned = len(diffs) if planned is None else planned
    look = next((i for i, size in enumerate(looks or (), 1) if planned <= size), None)
    out = {"n": len(diffs), "planned": planned, "look": look, "looks": list(looks) if looks else None,
           "type_i_error": TYPE_I if look else 0.05}
    out["guardrail"] = {"confidently_wrong": guard, "limit": GUARD, "fails": guard is not None and guard > GUARD}
    interval, upper = t_interval(diffs), upper_bound(diffs)
    out |= {"mean": interval[0] if interval else None, "lo": interval[1] if interval else None,
            "hi": interval[2] if interval else None, "upper90": upper}
    if interval and interval[1] > 0:
        out["decision"] = FAILS_GUARD if guard is not None and guard > GUARD else "better"
    elif interval and interval[2] < 0:
        out["decision"] = "worse"
    elif upper is not None and upper < MARGIN:
        out["decision"] = "not better"
    else:
        out["decision"] = "inconclusive" if look is None else "extend" if look < len(looks) else "inconclusive at quick"
    return out


def bootstrap(diffs: list[float], resamples: int, seed: int) -> tuple[float, float, float] | None:
    """Mean and 90% interval of DIFFS resampled with replacement (a fixed generator: the same data gives the same report)."""
    if len(diffs) < 2:
        return None
    rng, n = random.Random(seed), len(diffs)
    means = sorted(sum(diffs[rng.randrange(n)] for _ in range(n)) / n for _ in range(resamples))
    return sum(diffs) / n, means[int(0.05 * (resamples - 1))], means[math.ceil(0.95 * (resamples - 1))]


def mcnemar(arm_only: int, baseline_only: int) -> float:
    """Exact two-sided McNemar p from the discordant pairs (1.0 with none)."""
    n = arm_only + baseline_only
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, k) for k in range(min(arm_only, baseline_only) + 1)) / 2 ** n
    return min(1.0, 2 * tail)
