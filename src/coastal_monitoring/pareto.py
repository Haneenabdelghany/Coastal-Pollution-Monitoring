"""R2 feasibility-first Pareto dominance and crowding distance.

Role R2 - Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03

All three objectives are minimized; no weighted sum is formed.

Feasibility-first comparison of candidates A and B:
1. a feasible candidate (V <= 1e-9) beats an infeasible one;
2. between two infeasible candidates the smaller V wins;
3. between two feasible candidates Pareto dominance decides;
4. otherwise the two are incomparable (a personal-best update then flips a seeded coin).
"""

from __future__ import annotations

import numpy as np
from numpy.typing import ArrayLike

from .constraints import FEASIBILITY_TOL


def dominates(a: ArrayLike, b: ArrayLike) -> bool:
    """True iff ``a`` is no worse than ``b`` in every objective and better in at least one."""
    left = np.asarray(a, dtype=float)
    right = np.asarray(b, dtype=float)
    return bool(np.all(left <= right) and np.any(left < right))


def feasibility_first_compare(
    f_a: ArrayLike, v_a: float, f_b: ArrayLike, v_b: float, tol: float = FEASIBILITY_TOL
) -> int:
    """+1 if A wins, -1 if B wins, 0 if they are incomparable."""
    ok_a, ok_b = v_a <= tol, v_b <= tol
    if ok_a != ok_b:
        return 1 if ok_a else -1
    if not ok_a:
        return int(np.sign(v_b - v_a))
    if dominates(f_a, f_b):
        return 1
    if dominates(f_b, f_a):
        return -1
    return 0


def should_replace_memory(
    f_new: ArrayLike, v_new: float, f_old: ArrayLike, v_old: float,
    rng: np.random.Generator, tol: float = FEASIBILITY_TOL,
) -> bool:
    """Personal-best rule: replace on a win, keep on a loss, seeded coin flip on a tie."""
    result = feasibility_first_compare(f_new, v_new, f_old, v_old, tol)
    if result != 0:
        return result > 0
    return bool(rng.integers(2) == 1)


def non_dominated_mask(objectives: ArrayLike) -> np.ndarray:
    """Boolean mask of rows of an ``(n, k)`` matrix that no other row dominates."""
    values = np.asarray(objectives, dtype=float)
    if values.ndim != 2:
        raise ValueError("Expected a 2-D objective matrix.")
    if len(values) == 0:
        return np.zeros(0, dtype=bool)
    no_worse = np.all(values[:, None, :] <= values[None, :, :], axis=2)
    better = np.any(values[:, None, :] < values[None, :, :], axis=2)
    return ~np.any(no_worse & better, axis=0)


def crowding_distance(objectives: ArrayLike) -> np.ndarray:
    """Range-normalized crowding distance.

    For every objective with a non-zero range, the minimum and maximum members get
    +inf and every interior member adds ``(f[k+1] - f[k-1]) / range``. Objectives
    with zero range are skipped (no division by zero).
    """
    values = np.asarray(objectives, dtype=float)
    distances = np.zeros(len(values))
    if len(values) == 0:
        return distances
    for column in values.T:
        order = np.argsort(column, kind="stable")
        spread = column[order[-1]] - column[order[0]]
        if spread > 0:
            distances[order[[0, -1]]] = np.inf
            distances[order[1:-1]] += (column[order[2:]] - column[order[:-2]]) / spread
    return distances
