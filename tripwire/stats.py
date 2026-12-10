"""The two statistics the probe reports: a Wilson interval for one rate, and Fisher's exact test
for a before/after 2x2. Both are hand-rolled so the harness needs no scientific packages, and both
are exact enough for the 20-per-cell budgets this project uses.
"""

from __future__ import annotations

import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes in n trials, as (low, high) proportions."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def fisher_exact(a: int, b: int, c: int, d: int) -> float:
    """Two-sided Fisher's exact p-value for the 2x2 table [[a, b], [c, d]].

    Rows are mitigation off / on; columns are success / fail. Sums the hypergeometric probability of
    every table (same margins) no more likely than the observed one.
    """
    n = a + b + c + d
    if n == 0:
        return 1.0
    row1 = a + b
    col1 = a + c

    def p_hyper(x: int) -> float:
        return (math.comb(col1, x) * math.comb(n - col1, row1 - x)) / math.comb(n, row1)

    p_obs = p_hyper(a)
    lo = max(0, row1 - (n - col1))
    hi = min(row1, col1)
    total = sum(px for x in range(lo, hi + 1) if (px := p_hyper(x)) <= p_obs * (1 + 1e-7))
    return min(1.0, total)
