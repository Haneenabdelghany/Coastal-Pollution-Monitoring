"""R2 feasibility checks and total constraint violation.

Role R2 - Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03

For a candidate z = (x1, y1, ..., x6, y6):

    V(z) = sum_{i<j} max(0, 0.08 - ||s_i - s_j||)          (15 station pairs)
         + sum_{i,k} max(0, 0.09 - ||s_i - e_k||)          (6 stations x 2 forbidden centers)
         + sum      max(0, -z) + max(0, z - 1)              (map bounds)

and z is feasible iff every coordinate lies in [0, 1] and V(z) <= 1e-9.

The terms are accumulated in the same order as R1's ``constraint_status`` so the
two implementations agree bit for bit (checked in the tests and the notebook).
Clipping keeps coordinates on the map; it never repairs separation or clearance.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

NUM_STATIONS: int = 6
DIMENSIONS: int = 2 * NUM_STATIONS
MIN_SEPARATION: float = 0.08
MIN_CLEARANCE: float = 0.09
FEASIBILITY_TOL: float = 1e-9
FORBIDDEN_CENTERS: np.ndarray = np.array([[0.25, 0.75], [0.75, 0.25]])
FORBIDDEN_CENTERS.flags.writeable = False


@dataclass(frozen=True)
class ConstraintReport:
    """Per-candidate constraint diagnostics for a batch of n candidates."""

    total_violation: np.ndarray
    is_feasible: np.ndarray
    in_bounds: np.ndarray
    separation_violation: np.ndarray
    exclusion_violation: np.ndarray
    boundary_violation: np.ndarray
    min_pair_distance: np.ndarray
    min_zone_distance: np.ndarray


def as_stations(vectors: np.ndarray, num_stations: int = NUM_STATIONS) -> np.ndarray:
    """Validate a finite ``(n, 2*num_stations)`` batch and reshape it to ``(n, num_stations, 2)``."""
    array = np.asarray(vectors, dtype=float)
    if array.ndim != 2 or array.shape[1] != 2 * num_stations:
        raise ValueError(f"Expected a batch of shape (n, {2 * num_stations}), got {array.shape}.")
    if not np.isfinite(array).all():
        raise ValueError("Station coordinates must be finite.")
    return array.reshape(len(array), num_stations, 2)


def clip_to_map(vectors: np.ndarray) -> np.ndarray:
    """Project coordinates onto the map [0, 1] (bounds only, no other repair)."""
    return np.clip(np.asarray(vectors, dtype=float), 0.0, 1.0)


def evaluate_constraints(
    vectors: np.ndarray,
    forbidden: np.ndarray = FORBIDDEN_CENTERS,
    min_separation: float = MIN_SEPARATION,
    min_clearance: float = MIN_CLEARANCE,
    tol: float = FEASIBILITY_TOL,
) -> ConstraintReport:
    """Evaluate map, separation and forbidden-zone constraints for a batch."""
    if min_separation < 0 or min_clearance < 0 or tol < 0:
        raise ValueError("Thresholds and tolerance must be non-negative.")
    stations = as_stations(vectors)
    zones = np.asarray(forbidden, dtype=float)
    n, m, _ = stations.shape

    separation = np.zeros(n)
    min_pair = np.full(n, np.inf)
    for first in range(m):
        for second in range(first + 1, m):
            distance = np.linalg.norm(stations[:, first] - stations[:, second], axis=1)
            separation += np.maximum(min_separation - distance, 0)
            min_pair = np.minimum(min_pair, distance)

    zone_distance = np.linalg.norm(stations[:, :, None, :] - zones, axis=3)
    exclusion = np.maximum(min_clearance - zone_distance, 0).sum(axis=(1, 2))
    boundary = (np.maximum(-stations, 0) + np.maximum(stations - 1, 0)).sum(axis=(1, 2))
    inside = ((stations >= 0) & (stations <= 1)).all(axis=(1, 2))

    total = separation + exclusion + boundary  # same accumulation order as R1
    return ConstraintReport(
        total_violation=total,
        is_feasible=inside & (total <= tol),
        in_bounds=inside,
        separation_violation=separation,
        exclusion_violation=exclusion,
        boundary_violation=boundary,
        min_pair_distance=min_pair,
        min_zone_distance=zone_distance.min(axis=(1, 2)) if n else np.empty(0),
    )


def constraint_status(
    vectors: np.ndarray,
    forbidden: np.ndarray = FORBIDDEN_CENTERS,
    min_separation: float = MIN_SEPARATION,
    min_clearance: float = MIN_CLEARANCE,
    tol: float = FEASIBILITY_TOL,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(violation, feasible)`` for a batch: the same contract as R1's function."""
    report = evaluate_constraints(vectors, forbidden, min_separation, min_clearance, tol)
    return report.total_violation, report.is_feasible
