"""Kaplan-Meier estimates of time to close.

Why not just take the median of closed requests? Because the slow ones are
still open. Among requests filed last month, the ones already closed are the
quick ones by definition, so a plain median makes the recent past look faster
than it was. Kaplan-Meier keeps the open requests in the count for as long as
we have watched them ("this one has been open at least 40 days").
"""
from __future__ import annotations

import math
from collections.abc import Sequence

Z = 1.959964  # 95% interval


def km_curve(durations: Sequence[float], closed: Sequence[bool]) -> list[tuple[float, float, float, float]]:
    """Survival curve as (time, share_still_open, lower, upper) at each closing time.

    Intervals are the log-minus-log kind, which stay inside 0..1.
    """
    order = sorted(range(len(durations)), key=lambda i: (durations[i], not closed[i]))
    at_risk = len(order)
    s = 1.0
    var_sum = 0.0  # Greenwood's running sum
    curve: list[tuple[float, float, float, float]] = []
    i = 0
    while i < len(order):
        t = durations[order[i]]
        d = c = 0
        while i < len(order) and durations[order[i]] == t:
            if closed[order[i]]:
                d += 1
            else:
                c += 1
            i += 1
        if d:
            s *= 1 - d / at_risk
            if at_risk > d:
                var_sum += d / (at_risk * (at_risk - d))
            if 0 < s < 1 and var_sum > 0:
                se = math.sqrt(var_sum) / abs(math.log(s))
                lo = s ** math.exp(Z * se)
                hi = s ** math.exp(-Z * se)
            else:
                lo = hi = s
            curve.append((t, s, lo, hi))
        at_risk -= d + c
    return curve


def quantile(curve: list[tuple[float, float, float, float]], share_closed: float) -> float | None:
    """First time by which `share_closed` of requests had closed, or None if not reached yet."""
    target = 1 - share_closed
    for t, s, _, _ in curve:
        if s <= target + 1e-12:
            return t
    return None


def quantile_interval(curve, share_closed: float) -> tuple[float | None, float | None]:
    """Brookmeyer-Crowley interval: the times where the curve's own interval crosses the target."""
    target = 1 - share_closed
    lo = next((t for t, _, low, _ in curve if low <= target + 1e-12), None)
    hi = next((t for t, _, _, high in curve if high <= target + 1e-12), None)
    return lo, hi


def wilson(successes: int, n: int) -> tuple[float, float]:
    """Wilson interval for a share. Behaves at 0% and 100%, unlike the textbook one."""
    if n == 0:
        return 0.0, 1.0
    p = successes / n
    denom = 1 + Z * Z / n
    centre = (p + Z * Z / (2 * n)) / denom
    half = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)
