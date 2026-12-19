"""R2 shared external Pareto archive (capacity 100).

Role R2 - Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03

* Only feasible candidates are admitted.
* A newcomer that an archived point weakly dominates (including an exact
  duplicate objective vector) is rejected; archived points it dominates are evicted.
* Above capacity, the member with the smallest crowding distance is removed, one at
  a time, ties broken with the archive's seeded generator. Objective extremes carry
  +inf crowding and therefore survive.
* Leaders come from two-candidate crowding tournaments. With an empty archive the
  least-violation member of the current population is the fallback leader.

The class also exposes R1's ``ParticleFront`` interface (constructor
``(capacity, generator)``, ``admit``, ``guide``, ``values``, ``locations``) and makes
the same random draws in the same order, so R1's unmodified MOPSO can run on it.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

from .constraints import DIMENSIONS, FEASIBILITY_TOL, constraint_status, evaluate_constraints
from .pareto import crowding_distance, dominates

DEFAULT_CAPACITY: int = 100


class ExternalArchive:
    """Feasible, mutually non-dominated, duplicate-free archive with paired storage."""

    def __init__(self, capacity: int | None = DEFAULT_CAPACITY,
                 generator: np.random.Generator | None = None,
                 tol: float = FEASIBILITY_TOL,
                 forbidden: np.ndarray | None = None,
                 coverage_points: np.ndarray | None = None,
                 coverage_demand: np.ndarray | None = None,
                 coverage_radius: float = 0.12,
                 minimum_coverage_fraction: float | None = None) -> None:
        if capacity is not None and capacity < 1:
            raise ValueError("Capacity must be a positive integer or None (unbounded).")
        self.capacity = capacity
        self.generator = generator if generator is not None else np.random.default_rng()
        self.tol = tol
        self.forbidden = forbidden
        self.coverage_points = coverage_points
        self.coverage_demand = coverage_demand
        self.coverage_radius = coverage_radius
        self.minimum_coverage_fraction = minimum_coverage_fraction
        self.locations = np.empty((0, DIMENSIONS))
        self.values = np.empty((0, 3))
        self.violations = np.empty(0)
        self._crowding = np.empty(0)
        self.rejected_infeasible = 0
        self.rejected_dominated_or_duplicate = 0
        self.evicted_dominated = 0
        self.pruned = 0

    def __len__(self) -> int:
        return len(self.values)

    # ------------------------------------------------------------------ admission
    def update(self, positions: np.ndarray, objectives: np.ndarray,
               violations: np.ndarray, feasible: np.ndarray | None = None) -> int:
        """Offer a batch of evaluated candidates; return how many were admitted."""
        positions = np.atleast_2d(np.asarray(positions, dtype=float))
        objectives = np.atleast_2d(np.asarray(objectives, dtype=float))
        violations = np.atleast_1d(np.asarray(violations, dtype=float))
        if not (len(positions) == len(objectives) == len(violations)):
            raise ValueError("positions, objectives and violations must have equal length.")
        if self.coverage_points is not None or self.minimum_coverage_fraction is not None:
            report = evaluate_constraints(
                positions,
                forbidden=self.forbidden if self.forbidden is not None else np.array([[0.25, 0.75], [0.75, 0.25]]),
                coverage_points=self.coverage_points,
                coverage_demand=self.coverage_demand,
                coverage_radius=self.coverage_radius,
                minimum_coverage_fraction=self.minimum_coverage_fraction,
            )
            violations = report.total_violation
        inside = ((positions >= 0) & (positions <= 1)).all(axis=1)
        ok = inside & (violations <= self.tol)
        if feasible is not None:
            ok &= np.asarray(feasible, dtype=bool)
        self.rejected_infeasible += int((~ok).sum())

        admitted = 0
        for location, value, violation in zip(positions[ok], objectives[ok], violations[ok]):
            if np.any((self.values <= value).all(axis=1)):
                self.rejected_dominated_or_duplicate += 1
                continue
            beaten = (value <= self.values).all(axis=1) & (value < self.values).any(axis=1)
            self.evicted_dominated += int(beaten.sum())
            keep = ~beaten
            self.locations = np.vstack((self.locations[keep], location))
            self.values = np.vstack((self.values[keep], value))
            self.violations = np.append(self.violations[keep], violation)
            admitted += 1

        while self.capacity is not None and len(self.values) > self.capacity:
            crowding = crowding_distance(self.values)
            tied = np.flatnonzero(crowding == crowding.min())
            drop = int(self.generator.choice(tied))
            self.locations = np.delete(self.locations, drop, axis=0)
            self.values = np.delete(self.values, drop, axis=0)
            self.violations = np.delete(self.violations, drop)
            self.pruned += 1
        self._crowding = crowding_distance(self.values)
        return admitted

    def admit(self, locations: np.ndarray, values: np.ndarray, viable: np.ndarray) -> int:
        """R1 ``ParticleFront.admit`` interface; violations are recomputed, never assumed."""
        violation, feasible = constraint_status(
            locations,
            forbidden=self.forbidden if self.forbidden is not None else np.array([[0.25, 0.75], [0.75, 0.25]]),
            coverage_points=self.coverage_points,
            coverage_demand=self.coverage_demand,
            coverage_radius=self.coverage_radius,
            minimum_coverage_fraction=self.minimum_coverage_fraction,
        )
        viable = np.asarray(viable, dtype=bool)
        if not np.array_equal(viable, feasible):
            raise ValueError("Caller's feasibility flags disagree with R2's constraint check.")
        return self.update(locations, values, violation, feasible)

    # ------------------------------------------------------------------ leaders
    def crowding_distances(self) -> np.ndarray:
        return self._crowding.copy()

    def _tournament(self, pool: np.ndarray) -> int:
        """Two-candidate crowding tournament over archive indices ``pool``.

        Draws exactly like R1's ``ParticleFront.guide`` (also for a one-member pool).
        """
        contenders = self.generator.choice(pool, size=min(2, len(pool)), replace=False)
        scores = self._crowding[contenders]
        return int(self.generator.choice(contenders[scores == scores.max()]))

    def guide(self, population: np.ndarray, violation: np.ndarray) -> np.ndarray:
        """One leader (MOPSO). Empty archive: least-violation member of the population."""
        if len(self.values) == 0:
            return np.asarray(population)[np.argmin(violation)].copy()
        return self.locations[self._tournament(np.arange(len(self.values)))].copy()

    def select_leaders(self, population: np.ndarray, violation: np.ndarray,
                       n_leaders: int = 3) -> np.ndarray:
        """``n_leaders`` leaders (MOGWO alpha, beta, delta), shape ``(n_leaders, 12)``.

        Distinct members when the archive holds at least ``n_leaders`` points, sampled
        with replacement when it holds fewer, and the least-violation fallback when empty.
        """
        size = len(self.values)
        if size == 0:
            fallback = np.asarray(population)[np.argmin(violation)]
            return np.repeat(fallback[None], n_leaders, axis=0)
        pool = np.arange(size)
        chosen = []
        for _ in range(n_leaders):
            winner = self._tournament(pool)
            chosen.append(winner)
            if size >= n_leaders:
                pool = pool[pool != winner]
        return self.locations[chosen].copy()

    # ------------------------------------------------------------------ checks
    def validate(self, objective_function: Callable[[np.ndarray], np.ndarray] | None = None,
                 forbidden: np.ndarray | None = None) -> None:
        """Assert every archive invariant.

        With ``objective_function`` (R1's ``objective_values``) the stored objective
        vectors are also re-computed from the stored positions, so a position and its
        objectives can never drift apart unnoticed.
        """
        n = len(self.values)
        assert self.locations.shape == (n, DIMENSIONS) and self.violations.shape == (n,)
        if self.capacity is not None:
            assert n <= self.capacity
        if n == 0:
            return
        kwargs = {} if forbidden is None else {"forbidden": forbidden}
        report = evaluate_constraints(self.locations, **kwargs)
        assert report.is_feasible.all(), "Archive holds an infeasible placement."
        np.testing.assert_array_equal(report.total_violation, self.violations)
        assert len(np.unique(self.values, axis=0)) == n, "Duplicate objective vectors."
        for i in range(n):
            for j in range(n):
                assert i == j or not dominates(self.values[i], self.values[j])
        if objective_function is not None:
            np.testing.assert_allclose(objective_function(self.locations), self.values,
                                       rtol=0, atol=1e-12)
