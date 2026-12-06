"""Constraint evaluation and feasibility utilities for Coastal Pollution Monitoring.

Role R2 — Khaled Tahawy Mohamed Metwally (Student ID: 231003483) | Team S2-03

Implements Section 6 of the official project specification:
1. Map boundaries: 0 <= x_i <= 1, 0 <= y_i <= 1 (enforced via coordinate clipping
   after optimizer position updates, and explicitly checked on raw inputs).
2. Minimum station-to-station separation: ||v_i - v_j||_2 >= 0.08 for all 1 <= i < j <= 6.
3. Forbidden-zone clearance: ||v_i - forbidden_k||_2 >= 0.09 for both official
   exclusion centers (0.25, 0.75) and (0.75, 0.25).
4. Total violation V and exact feasibility rule V <= 1e-9 (with map-bound compliance).
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

DEFAULT_NUM_STATIONS: int = 6
DEFAULT_DIMENSIONS: int = 2 * DEFAULT_NUM_STATIONS
DEFAULT_MIN_SEPARATION: float = 0.08
DEFAULT_MIN_CLEARANCE: float = 0.09
DEFAULT_FEASIBILITY_TOL: float = 1e-9
DEFAULT_FORBIDDEN_ZONES: np.ndarray = np.array(
    [[0.25, 0.75], [0.75, 0.25]], dtype=float
)
DEFAULT_FORBIDDEN_ZONES.flags.writeable = False


@dataclass(frozen=True)
class ConstraintReport:
    """Detailed batch constraint diagnostics for n candidate configurations."""

    total_violation: np.ndarray
    is_feasible: np.ndarray
    in_bounds: np.ndarray
    separation_violation: np.ndarray
    exclusion_violation: np.ndarray
    boundary_violation: np.ndarray
    min_pair_distance: np.ndarray
    min_zone_distance: np.ndarray


def reshape_stations(
    positions: np.ndarray,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> tuple[np.ndarray, bool]:
    """Validate finite station decision vectors and reshape to (n, num_stations, 2).

    Accepts either a single 1-D vector of length ``2 * num_stations`` (12) or a
    2-D batch of shape ``(n, 2 * num_stations)``.
    """
    arr = np.asarray(positions, dtype=float)
    expected_dim = 2 * num_stations
    was_1d = arr.ndim == 1
    if was_1d:
        if arr.shape != (expected_dim,):
            raise ValueError(
                f"Expected a 1-D decision vector of length {expected_dim}, got shape {arr.shape}."
            )
        arr = arr[None, :]
    elif arr.ndim != 2 or arr.shape[1] != expected_dim:
        raise ValueError(
            f"Expected a 2-D batch of shape (n, {expected_dim}), got shape {arr.shape}."
        )

    if not np.isfinite(arr).all():
        raise ValueError("Decision coordinates must contain only finite real values.")

    return arr.reshape(len(arr), num_stations, 2), was_1d


def clip_positions(
    positions: np.ndarray,
    lower: float = 0.0,
    upper: float = 1.0,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> np.ndarray:
    """Clip station coordinates into [lower, upper] while preserving input shape.

    Clipping enforces map boundaries [0, 1]^12 after velocity or wolf position
    updates; it does not repair station collisions or exclusion-zone intrusions.
    """
    if lower >= upper:
        raise ValueError(f"Expected lower < upper, got [{lower}, {upper}].")
    stations, was_1d = reshape_stations(positions, num_stations=num_stations)
    clipped = np.clip(stations, lower, upper).reshape(len(stations), 2 * num_stations)
    return clipped[0] if was_1d else clipped


def compute_boundary_violation(
    positions: np.ndarray,
    lower: float = 0.0,
    upper: float = 1.0,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute coordinate out-of-bounds deficits and map-compliance flags.

    For clipped optimizer candidates in [0, 1]^12, boundary deficits are identically
    zero and ``in_bounds`` is True.
    """
    stations, was_1d = reshape_stations(positions, num_stations=num_stations)
    in_bounds = ((stations >= lower) & (stations <= upper)).all(axis=(1, 2))
    deficits = (
        np.maximum(lower - stations, 0.0) + np.maximum(stations - upper, 0.0)
    ).sum(axis=(1, 2))
    if was_1d:
        return deficits[0], in_bounds[0]
    return deficits, in_bounds


def compute_separation_violation(
    positions: np.ndarray,
    min_separation: float = DEFAULT_MIN_SEPARATION,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute pairwise inter-station separation violation sum_{i<j} max(0, min_sep - d_ij)."""
    if min_separation < 0.0 or not np.isfinite(min_separation):
        raise ValueError("min_separation must be a non-negative finite number.")
    stations, was_1d = reshape_stations(positions, num_stations=num_stations)
    n_candidates = len(stations)
    if num_stations < 2:
        zeros = np.zeros(n_candidates, dtype=float)
        infs = np.full(n_candidates, np.inf, dtype=float)
        return (zeros[0], infs[0]) if was_1d else (zeros, infs)

    idx_i, idx_j = np.triu_indices(num_stations, k=1)
    pair_deltas = stations[:, idx_i, :] - stations[:, idx_j, :]
    pair_distances = np.linalg.norm(pair_deltas, axis=2)
    violation = np.maximum(0.0, min_separation - pair_distances).sum(axis=1)
    min_pair_dist = (
        pair_distances.min(axis=1)
        if n_candidates > 0
        else np.empty(0, dtype=float)
    )
    if was_1d:
        return violation[0], min_pair_dist[0]
    return violation, min_pair_dist


def compute_exclusion_violation(
    positions: np.ndarray,
    forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    min_clearance: float = DEFAULT_MIN_CLEARANCE,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> tuple[np.ndarray, np.ndarray]:
    """Compute exclusion-zone clearance violation sum_{i,k} max(0, min_clearance - d_ik)."""
    if min_clearance < 0.0 or not np.isfinite(min_clearance):
        raise ValueError("min_clearance must be a non-negative finite number.")
    zones = np.asarray(forbidden, dtype=float)
    if zones.ndim != 2 or zones.shape[1] != 2 or len(zones) == 0 or not np.isfinite(zones).all():
        raise ValueError(
            f"Expected finite forbidden centers of shape (m, 2) with m >= 1, got {zones.shape}."
        )

    stations, was_1d = reshape_stations(positions, num_stations=num_stations)
    n_candidates = len(stations)
    zone_distances = np.linalg.norm(stations[:, :, None, :] - zones[None, None, :, :], axis=3)
    violation = np.maximum(0.0, min_clearance - zone_distances).sum(axis=(1, 2))
    min_zone_dist = (
        zone_distances.min(axis=(1, 2))
        if n_candidates > 0
        else np.empty(0, dtype=float)
    )
    if was_1d:
        return violation[0], min_zone_dist[0]
    return violation, min_zone_dist


def evaluate_constraints(
    positions: np.ndarray,
    forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    min_separation: float = DEFAULT_MIN_SEPARATION,
    min_clearance: float = DEFAULT_MIN_CLEARANCE,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    lower: float = 0.0,
    upper: float = 1.0,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> ConstraintReport:
    """Evaluate all spatial constraints and return a structured ConstraintReport.

    Within the unit square ``[0, 1]^12``, ``boundary_violation == 0`` and
    ``total_violation`` equals the exact official formula:
        V = sum_{i<j} max(0, 0.08 - d_ij) + sum_{i,k} max(0, 0.09 - d_ik).
    A candidate is feasible iff all coordinates lie inside ``[lower, upper]`` AND
    ``total_violation <= feasibility_tol`` (1e-9).
    """
    if feasibility_tol < 0.0 or not np.isfinite(feasibility_tol):
        raise ValueError("feasibility_tol must be a non-negative finite number.")

    stations, _ = reshape_stations(positions, num_stations=num_stations)
    flat_batch = stations.reshape(len(stations), 2 * num_stations)

    bound_viol, in_bounds = compute_boundary_violation(
        flat_batch, lower=lower, upper=upper, num_stations=num_stations
    )
    sep_viol, min_pair = compute_separation_violation(
        flat_batch, min_separation=min_separation, num_stations=num_stations
    )
    excl_viol, min_zone = compute_exclusion_violation(
        flat_batch, forbidden=forbidden, min_clearance=min_clearance, num_stations=num_stations
    )

    total = sep_viol + excl_viol + bound_viol
    feasible = in_bounds & (total <= feasibility_tol)
    return ConstraintReport(
        total_violation=total,
        is_feasible=feasible,
        in_bounds=in_bounds,
        separation_violation=sep_viol,
        exclusion_violation=excl_viol,
        boundary_violation=bound_viol,
        min_pair_distance=min_pair,
        min_zone_distance=min_zone,
    )


def total_violation(
    positions: np.ndarray,
    forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    min_separation: float = DEFAULT_MIN_SEPARATION,
    min_clearance: float = DEFAULT_MIN_CLEARANCE,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> float | np.ndarray:
    """Return total constraint violation V (scalar for 1-D input, (n,) array for 2-D)."""
    _, was_1d = reshape_stations(positions, num_stations=num_stations)
    report = evaluate_constraints(
        positions,
        forbidden=forbidden,
        min_separation=min_separation,
        min_clearance=min_clearance,
        num_stations=num_stations,
    )
    return float(report.total_violation[0]) if was_1d else report.total_violation


def constraint_status(
    positions: np.ndarray,
    forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    min_separation: float = DEFAULT_MIN_SEPARATION,
    min_clearance: float = DEFAULT_MIN_CLEARANCE,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> tuple[np.ndarray, np.ndarray]:
    """Compatibility helper matching R1's ``(violation, feasible)`` batch tuple."""
    report = evaluate_constraints(
        positions,
        forbidden=forbidden,
        min_separation=min_separation,
        min_clearance=min_clearance,
        feasibility_tol=feasibility_tol,
        num_stations=num_stations,
    )
    return report.total_violation, report.is_feasible


def is_feasible(
    positions: np.ndarray,
    forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    min_separation: float = DEFAULT_MIN_SEPARATION,
    min_clearance: float = DEFAULT_MIN_CLEARANCE,
    feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    num_stations: int = DEFAULT_NUM_STATIONS,
) -> bool | np.ndarray:
    """Return feasibility flag(s) (bool for 1-D input, bool array for 2-D batch)."""
    _, was_1d = reshape_stations(positions, num_stations=num_stations)
    report = evaluate_constraints(
        positions,
        forbidden=forbidden,
        min_separation=min_separation,
        min_clearance=min_clearance,
        feasibility_tol=feasibility_tol,
        num_stations=num_stations,
    )
    return bool(report.is_feasible[0]) if was_1d else report.is_feasible
