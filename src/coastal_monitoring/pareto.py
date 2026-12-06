"""Pareto dominance, feasibility-first comparison, and crowding distance utilities.

Role R2 — Khaled Tahawy Mohamed Metwally (Student ID: 231003483) | Team S2-03

Implements Section 7.1 and Section 7.3 of the official project specification:
- Three-objective minimization Pareto dominance (no weighted sums or lexicographic collapse).
- Deb-style feasibility-first candidate comparison:
  1. Feasible (V <= 1e-9) strictly beats infeasible (V > 1e-9).
  2. Among two infeasible candidates, strictly smaller total violation V wins.
  3. Among two feasible candidates, Pareto dominance determines superiority.
  4. Mutually non-dominated feasible candidates (or equal-violation infeasible ones)
     are incomparable and resolved via seeded uniform random tie-breaking where a
     single personal-best memory must be chosen.
- Normalized crowding distance with boundary-extreme preservation (+inf) and safe
  handling of zero-range objectives.
"""

from __future__ import annotations

import numpy as np

from .constraints import DEFAULT_FEASIBILITY_TOL

NUM_OBJECTIVES: int = 3


def validate_objective_vector(vec: np.ndarray, num_objectives: int = NUM_OBJECTIVES) -> np.ndarray:
    """Validate a single finite 1-D objective vector of length ``num_objectives``."""
    arr = np.asarray(vec, dtype=float)
    if arr.shape != (num_objectives,):
        raise ValueError(
            f"Expected objective vector of shape ({num_objectives},), got {arr.shape}."
        )
    if not np.isfinite(arr).all():
        raise ValueError("Objective values must be finite.")
    return arr


def validate_objective_matrix(
    objectives: np.ndarray,
    num_objectives: int = NUM_OBJECTIVES,
) -> np.ndarray:
    """Validate a 2-D matrix of finite objective vectors of shape ``(n, num_objectives)``."""
    arr = np.asarray(objectives, dtype=float)
    if arr.ndim != 2 or arr.shape[1] != num_objectives:
        raise ValueError(
            f"Expected objective matrix of shape (n, {num_objectives}), got {arr.shape}."
        )
    if not np.isfinite(arr).all():
        raise ValueError("Objective matrix must contain only finite values.")
    return arr


def pareto_dominates(
    obj_a: np.ndarray,
    obj_b: np.ndarray,
    num_objectives: int = NUM_OBJECTIVES,
) -> bool:
    """Return True iff ``obj_a`` Pareto-dominates ``obj_b`` under minimization.

    Candidate A dominates candidate B when A is no worse than B in all objectives
    (A_m <= B_m for every m) and strictly better in at least one objective (A_m < B_m).
    """
    a = validate_objective_vector(obj_a, num_objectives=num_objectives)
    b = validate_objective_vector(obj_b, num_objectives=num_objectives)
    return bool(np.all(a <= b) and np.any(a < b))


def non_dominated_mask(
    objectives: np.ndarray,
    num_objectives: int = NUM_OBJECTIVES,
) -> np.ndarray:
    """Return a boolean mask marking non-dominated rows in an ``(n, 3)`` matrix."""
    mat = validate_objective_matrix(objectives, num_objectives=num_objectives)
    n = len(mat)
    if n == 0:
        return np.empty(0, dtype=bool)
    no_worse = np.all(mat[:, None, :] <= mat[None, :, :], axis=2)
    strictly_better = np.any(mat[:, None, :] < mat[None, :, :], axis=2)
    dominated_by_any = np.any(no_worse & strictly_better, axis=0)
    return ~dominated_by_any


def feasibility_dominates(
    obj_a: np.ndarray,
    viol_a: float,
    obj_b: np.ndarray,
    viol_b: float,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    feasible_a: bool | None = None,
    feasible_b: bool | None = None,
    num_objectives: int = NUM_OBJECTIVES,
) -> bool:
    """Return True iff candidate A strictly outranks candidate B under feasibility-first rules."""
    if not np.isfinite(viol_a) or not np.isfinite(viol_b):
        raise ValueError("Constraint violations must be finite scalars.")
    ok_a = (viol_a <= feasibility_tol) if feasible_a is None else bool(feasible_a)
    ok_b = (viol_b <= feasibility_tol) if feasible_b is None else bool(feasible_b)
    if ok_a != ok_b:
        return ok_a
    if not ok_a:
        return bool(viol_a < viol_b)
    return pareto_dominates(obj_a, obj_b, num_objectives=num_objectives)


def feasibility_first_compare(
    obj_a: np.ndarray,
    viol_a: float,
    obj_b: np.ndarray,
    viol_b: float,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    feasible_a: bool | None = None,
    feasible_b: bool | None = None,
    num_objectives: int = NUM_OBJECTIVES,
) -> int:
    """Three-way feasibility-first comparison (+1: A wins, -1: B wins, 0: incomparable/tie)."""
    if feasibility_dominates(
        obj_a, viol_a, obj_b, viol_b,
        feasibility_tol=feasibility_tol,
        feasible_a=feasible_a,
        feasible_b=feasible_b,
        num_objectives=num_objectives,
    ):
        return 1
    if feasibility_dominates(
        obj_b, viol_b, obj_a, viol_a,
        feasibility_tol=feasibility_tol,
        feasible_a=feasible_b,
        feasible_b=feasible_a,
        num_objectives=num_objectives,
    ):
        return -1
    return 0


def should_replace_personal_best(
    new_obj: np.ndarray,
    new_viol: float,
    old_obj: np.ndarray,
    old_viol: float,
    rng: np.random.Generator,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    new_feasible: bool | None = None,
    old_feasible: bool | None = None,
) -> bool:
    """Decide whether a new particle state replaces its personal best (pbest)."""
    cmp = feasibility_first_compare(
        new_obj,
        new_viol,
        old_obj,
        old_viol,
        feasibility_tol=feasibility_tol,
        feasible_a=new_feasible,
        feasible_b=old_feasible,
    )
    if cmp > 0:
        return True
    if cmp < 0:
        return False
    return bool(rng.integers(0, 2) == 1)


def crowding_distance(
    objectives: np.ndarray,
    num_objectives: int = NUM_OBJECTIVES,
) -> np.ndarray:
    """Compute normalized crowding distances across all objectives (Section 7.3).

    For each objective m:
    1. Sort archive points by objective m using a deterministic stable sort.
    2. Compute range ``span = f_m(max) - f_m(min)``.
    3. If ``span == 0``, skip objective m.
    4. Mark minimum and maximum boundary points with ``+np.inf``.
    5. For interior points ``k = 1 .. n-2``, add ``(f_m[k+1] - f_m[k-1]) / span``.
    """
    mat = validate_objective_matrix(objectives, num_objectives=num_objectives)
    n = len(mat)
    distances = np.zeros(n, dtype=float)
    if n == 0:
        return distances

    for m in range(num_objectives):
        col = mat[:, m]
        order = np.argsort(col, kind="stable")
        span = col[order[-1]] - col[order[0]]
        if span <= 0.0:
            continue
        distances[order[0]] = np.inf
        distances[order[-1]] = np.inf
        if n > 2:
            distances[order[1:-1]] += (col[order[2:]] - col[order[:-2]]) / span

    return distances
