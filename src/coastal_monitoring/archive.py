"""Shared external Pareto archive and crowding-distance tournament leader selection.

Role R2 — Khaled Tahawy Mohamed Metwally (Student ID: 231003483) | Team S2-03

Implements Section 7.2 and Section 7.4 of the official project specification:
- Shared archive interface used identically across MOPSO, MOGWO, and Random Search.
- Default maximum capacity of 100 objective vectors (``capacity=None`` supported
  solely for cumulative convergence-history tracking in R3).
- Strict feasibility-only admission: infeasible points never enter the archive.
- Dominated points and exact duplicate objective vectors are removed.
- Over-capacity pruning iteratively removes the smallest crowding-distance point,
  preserving objective extremes (+inf) and breaking ties uniformly at random.
- Decision vectors (12-D) and objective vectors (3-D) are kept strictly paired.
- Leader selection via 2-candidate crowding-distance tournaments:
  * MOPSO: 1 leader per particle via binary crowding tournament.
  * MOGWO: 3 leaders (alpha, beta, delta) per wolf via binary crowding tournaments,
    distinct without replacement when archive size >= 3, and sampled with replacement
    when 1 <= archive size < 3.
  * Small-archive & empty-archive fallback:
    - Size 1: tournament safely returns the sole feasible archive member.
    - Size 0 (empty archive): returns the least-violation candidate tracked outside
      the feasible archive (or from the supplied current population).
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from .constraints import (
    DEFAULT_DIMENSIONS,
    DEFAULT_FEASIBILITY_TOL,
    DEFAULT_FORBIDDEN_ZONES,
    evaluate_constraints,
    reshape_stations,
)
from .pareto import (
    NUM_OBJECTIVES,
    crowding_distance,
    pareto_dominates,
    validate_objective_matrix,
    validate_objective_vector,
)

DEFAULT_ARCHIVE_CAPACITY: int = 100


@dataclass(frozen=True)
class Candidate:
    """Single paired decision-space and objective-space candidate record."""

    position: np.ndarray
    objectives: np.ndarray
    violation: float
    is_feasible: bool

    def __post_init__(self) -> None:
        pos = np.asarray(self.position, dtype=float)
        if pos.shape != (DEFAULT_DIMENSIONS,) or not np.isfinite(pos).all():
            raise ValueError(
                f"Candidate position must be finite with shape ({DEFAULT_DIMENSIONS},), got {pos.shape}."
            )
        validate_objective_vector(self.objectives)
        if not np.isfinite(self.violation) or self.violation < 0.0:
            raise ValueError("Candidate violation must be a non-negative finite float.")


@dataclass(frozen=True)
class CandidateBatch:
    """Aligned batch of evaluated candidates keeping 12-D vectors and 3-D objectives paired."""

    positions: np.ndarray
    objectives: np.ndarray
    violations: np.ndarray
    is_feasible: np.ndarray

    def __post_init__(self) -> None:
        stations, _ = reshape_stations(self.positions)
        n = len(stations)
        objs = validate_objective_matrix(self.objectives)
        viols = np.asarray(self.violations, dtype=float)
        feas = np.asarray(self.is_feasible, dtype=bool)
        if len(objs) != n or viols.shape != (n,) or feas.shape != (n,):
            raise ValueError(
                f"Mismatched CandidateBatch lengths: positions={n}, objectives={len(objs)}, "
                f"violations={viols.shape}, is_feasible={feas.shape}."
            )
        if not np.isfinite(viols).all() or np.any(viols < 0.0):
            raise ValueError("CandidateBatch violations must be non-negative finite values.")

    def __len__(self) -> int:
        return len(self.positions)


class ExternalArchive:
    """Shared feasible non-dominated Pareto archive with crowding-distance pruning."""

    def __init__(
        self,
        capacity: int | None = DEFAULT_ARCHIVE_CAPACITY,
        rng: np.random.Generator | int | None = None,
        feasibility_tol: float = DEFAULT_FEASIBILITY_TOL,
    ) -> None:
        if capacity is not None and (not isinstance(capacity, (int, np.integer)) or capacity < 1):
            raise ValueError("Archive capacity must be a positive integer or None.")
        if feasibility_tol < 0.0 or not np.isfinite(feasibility_tol):
            raise ValueError("feasibility_tol must be a non-negative finite float.")

        self.capacity: int | None = int(capacity) if capacity is not None else None
        self.feasibility_tol: float = float(feasibility_tol)
        if isinstance(rng, np.random.Generator):
            self.rng: np.random.Generator = rng
        else:
            self.rng = np.random.default_rng(rng)

        self._positions: np.ndarray = np.empty((0, DEFAULT_DIMENSIONS), dtype=float)
        self._objectives: np.ndarray = np.empty((0, NUM_OBJECTIVES), dtype=float)
        self._violations: np.ndarray = np.empty(0, dtype=float)
        self._crowding_cache: np.ndarray | None = np.empty(0, dtype=float)

        # Diagnostics counters (do not consume evaluation budget)
        self.duplicates_rejected: int = 0
        self.dominated_rejected: int = 0
        self.infeasible_rejected: int = 0
        self.dominated_evicted: int = 0
        self.pruned_count: int = 0

        # Tracked strictly outside the feasible archive for empty-archive leader fallback
        self._fallback_position: np.ndarray | None = None
        self._fallback_objectives: np.ndarray | None = None
        self._fallback_violation: float = np.inf

    def __len__(self) -> int:
        return len(self._objectives)

    @property
    def is_empty(self) -> bool:
        return len(self._objectives) == 0

    @property
    def positions(self) -> np.ndarray:
        """Read-only view of archived 12-D station configurations, shape (k, 12)."""
        view = self._positions.view()
        view.flags.writeable = False
        return view

    @property
    def locations(self) -> np.ndarray:
        """Alias for ``positions`` matching R1's ``ParticleFront.locations``."""
        return self.positions

    @property
    def objectives(self) -> np.ndarray:
        """Read-only view of archived 3-D objective vectors, shape (k, 3)."""
        view = self._objectives.view()
        view.flags.writeable = False
        return view

    @property
    def values(self) -> np.ndarray:
        """Alias for ``objectives`` matching R1's ``ParticleFront.values``."""
        return self.objectives

    @property
    def violations(self) -> np.ndarray:
        """Read-only view of archived constraint violations (all <= feasibility_tol)."""
        view = self._violations.view()
        view.flags.writeable = False
        return view

    @property
    def fallback_candidate(self) -> Candidate | None:
        """Least-violation candidate observed so far, kept outside the feasible archive."""
        if self._fallback_position is None or self._fallback_objectives is None:
            return None
        return Candidate(
            position=self._fallback_position.copy(),
            objectives=self._fallback_objectives.copy(),
            violation=float(self._fallback_violation),
            is_feasible=bool(self._fallback_violation <= self.feasibility_tol),
        )

    def crowding_distances(self) -> np.ndarray:
        """Return cached crowding distances for current archive members."""
        if self._crowding_cache is None:
            self._crowding_cache = crowding_distance(self._objectives)
        view = self._crowding_cache.view()
        view.flags.writeable = False
        return view

    def entries(self) -> list[Candidate]:
        """Return archive contents as an explicit list of paired Candidate objects."""
        return [
            Candidate(
                position=self._positions[i].copy(),
                objectives=self._objectives[i].copy(),
                violation=float(self._violations[i]),
                is_feasible=True,
            )
            for i in range(len(self._objectives))
        ]

    def copy(self) -> ExternalArchive:
        """Create an independent deep copy of the archive."""
        clone = ExternalArchive(
            capacity=self.capacity,
            rng=np.random.default_rng(),
            feasibility_tol=self.feasibility_tol,
        )
        clone.rng.bit_generator.state = self.rng.bit_generator.state
        clone._positions = self._positions.copy()
        clone._objectives = self._objectives.copy()
        clone._violations = self._violations.copy()
        clone._crowding_cache = (
            None if self._crowding_cache is None else self._crowding_cache.copy()
        )
        clone.duplicates_rejected = self.duplicates_rejected
        clone.dominated_rejected = self.dominated_rejected
        clone.infeasible_rejected = self.infeasible_rejected
        clone.dominated_evicted = self.dominated_evicted
        clone.pruned_count = self.pruned_count
        if self._fallback_position is not None and self._fallback_objectives is not None:
            clone._fallback_position = self._fallback_position.copy()
            clone._fallback_objectives = self._fallback_objectives.copy()
            clone._fallback_violation = self._fallback_violation
        return clone

    def update_batch(self, batch: CandidateBatch) -> int:
        """Insert qualifying candidates from a CandidateBatch into the archive."""
        return self.update(
            positions=batch.positions,
            objectives=batch.objectives,
            violations=batch.violations,
            is_feasible=batch.is_feasible,
        )

    def admit(
        self,
        locations: np.ndarray,
        values: np.ndarray,
        viable: np.ndarray,
        violations: np.ndarray | None = None,
    ) -> int:
        """R1-compatible alias for ``update``."""
        if violations is None:
            violations = np.where(np.asarray(viable, dtype=bool), 0.0, 1.0)
        return self.update(
            positions=locations,
            objectives=values,
            violations=violations,
            is_feasible=viable,
        )

    def update(
        self,
        positions: np.ndarray,
        objectives: np.ndarray,
        violations: np.ndarray,
        is_feasible: np.ndarray | None = None,
    ) -> int:
        """Update archive with a single candidate or batch of evaluated candidates."""
        stations, was_1d = reshape_stations(positions)
        pos_batch = stations.reshape(len(stations), DEFAULT_DIMENSIONS)
        obj_batch = (
            validate_objective_vector(objectives)[None, :]
            if was_1d and np.asarray(objectives).ndim == 1
            else validate_objective_matrix(objectives)
        )
        viol_batch = np.atleast_1d(np.asarray(violations, dtype=float))

        if len(obj_batch) != len(pos_batch) or viol_batch.shape != (len(pos_batch),):
            raise ValueError("positions, objectives, and violations must share batch size n.")
        if not np.isfinite(viol_batch).all() or np.any(viol_batch < 0.0):
            raise ValueError("violations must be non-negative finite scalars.")

        in_bounds = ((pos_batch >= 0.0) & (pos_batch <= 1.0)).all(axis=1)
        if is_feasible is None:
            feas_batch = in_bounds & (viol_batch <= self.feasibility_tol)
        else:
            feas_batch = (
                np.atleast_1d(np.asarray(is_feasible, dtype=bool))
                & in_bounds
                & (viol_batch <= self.feasibility_tol)
            )
            if feas_batch.shape != (len(pos_batch),):
                raise ValueError("is_feasible must match batch size n.")

        self.infeasible_rejected += int(np.count_nonzero(~feas_batch))

        # Track least-violation candidate outside the feasible archive
        if len(viol_batch) > 0:
            min_idx = int(np.argmin(viol_batch))
            if viol_batch[min_idx] < self._fallback_violation:
                self._fallback_violation = float(viol_batch[min_idx])
                self._fallback_position = pos_batch[min_idx].copy()
                self._fallback_objectives = obj_batch[min_idx].copy()

        admitted = 0
        changed = False
        for pos, obj, viol in zip(
            pos_batch[feas_batch], obj_batch[feas_batch], viol_batch[feas_batch]
        ):
            if len(self._objectives) > 0:
                exact_dup = np.all(self._objectives == obj, axis=1)
                if np.any(exact_dup):
                    self.duplicates_rejected += 1
                    continue

                dominated_by_existing = np.all(self._objectives <= obj, axis=1) & np.any(
                    self._objectives < obj, axis=1
                )
                if np.any(dominated_by_existing):
                    self.dominated_rejected += 1
                    continue

                dominated_by_new = np.all(obj <= self._objectives, axis=1) & np.any(
                    obj < self._objectives, axis=1
                )
                n_evicted = int(np.count_nonzero(dominated_by_new))
                self.dominated_evicted += n_evicted
                keep = ~dominated_by_new
                self._positions = np.vstack((self._positions[keep], pos))
                self._objectives = np.vstack((self._objectives[keep], obj))
                self._violations = np.append(self._violations[keep], viol)
            else:
                self._positions = pos[None, :].copy()
                self._objectives = obj[None, :].copy()
                self._violations = np.array([viol], dtype=float)

            admitted += 1
            changed = True

        # Prune smallest crowding-distance points sequentially until within capacity
        while self.capacity is not None and len(self._objectives) > self.capacity:
            cd = crowding_distance(self._objectives)
            min_cd = cd.min()
            tied = np.flatnonzero(cd == min_cd)
            drop_idx = int(self.rng.choice(tied))
            self._positions = np.delete(self._positions, drop_idx, axis=0)
            self._objectives = np.delete(self._objectives, drop_idx, axis=0)
            self._violations = np.delete(self._violations, drop_idx, axis=0)
            self.pruned_count += 1
            changed = True

        if changed:
            self._crowding_cache = crowding_distance(self._objectives)

        return admitted

    def _resolve_fallback_position(
        self,
        population: np.ndarray | None = None,
        violations: np.ndarray | None = None,
    ) -> np.ndarray:
        """Return least-violation 12-D position when the feasible archive is empty."""
        if population is not None and violations is not None:
            stations, _ = reshape_stations(population)
            pop_batch = stations.reshape(len(stations), DEFAULT_DIMENSIONS)
            viol_arr = np.atleast_1d(np.asarray(violations, dtype=float))
            if len(pop_batch) == 0 or viol_arr.shape != (len(pop_batch),):
                raise ValueError("Fallback population and violations must be non-empty and aligned.")
            best_idx = int(np.argmin(viol_arr))
            return pop_batch[best_idx].copy()

        if self._fallback_position is not None:
            return self._fallback_position.copy()

        raise RuntimeError(
            "Archive is empty and neither fallback population nor prior candidates exist."
        )

    def _binary_tournament_index(
        self,
        pool: np.ndarray,
        cd: np.ndarray,
        rng: np.random.Generator,
    ) -> int:
        """Run one 2-candidate crowding-distance tournament over archive indices in ``pool``."""
        if len(pool) == 1:
            return int(pool[0])
        contenders = rng.choice(pool, size=2, replace=False)
        scores = cd[contenders]
        winners = contenders[scores == scores.max()]
        return int(rng.choice(winners))

    def select_leader(
        self,
        population: np.ndarray | None = None,
        violations: np.ndarray | None = None,
        rng: np.random.Generator | None = None,
    ) -> np.ndarray:
        """Select a single 12-D leader via binary crowding-distance tournament (MOPSO)."""
        active_rng = self.rng if rng is None else rng
        n_arch = len(self._objectives)
        if n_arch == 0:
            return self._resolve_fallback_position(population=population, violations=violations)
        if n_arch == 1:
            return self._positions[0].copy()

        cd = self.crowding_distances()
        winner = self._binary_tournament_index(np.arange(n_arch), cd, active_rng)
        return self._positions[winner].copy()

    def guide(
        self,
        population: np.ndarray,
        violation: np.ndarray,
    ) -> np.ndarray:
        """R1-compatible alias for ``select_leader``."""
        return self.select_leader(population=population, violations=violation)

    def select_leaders(
        self,
        n_leaders: int = 3,
        population: np.ndarray | None = None,
        violations: np.ndarray | None = None,
        distinct: bool = True,
        rng: np.random.Generator | None = None,
    ) -> np.ndarray:
        """Select ``n_leaders`` (e.g. 3 for MOGWO alpha/beta/delta, 30 for MOPSO swarm)."""
        if n_leaders < 1:
            raise ValueError("n_leaders must be >= 1.")
        active_rng = self.rng if rng is None else rng
        n_arch = len(self._objectives)

        if n_arch == 0:
            fallback = self._resolve_fallback_position(
                population=population, violations=violations
            )
            return np.repeat(fallback[None, :], n_leaders, axis=0)

        if n_arch == 1:
            return np.repeat(self._positions[0:1], n_leaders, axis=0)

        cd = self.crowding_distances()
        all_indices = np.arange(n_arch)

        if distinct and n_arch >= n_leaders:
            remaining = all_indices.copy()
            chosen: list[int] = []
            for _ in range(n_leaders):
                winner = self._binary_tournament_index(remaining, cd, active_rng)
                chosen.append(winner)
                remaining = remaining[remaining != winner]
            return self._positions[chosen].copy()

        chosen = [
            self._binary_tournament_index(all_indices, cd, active_rng)
            for _ in range(n_leaders)
        ]
        return self._positions[chosen].copy()

    def validate(
        self,
        forbidden: np.ndarray = DEFAULT_FORBIDDEN_ZONES,
    ) -> None:
        """Assert all structural and mathematical archive invariants."""
        n = len(self._objectives)
        assert self._positions.shape == (n, DEFAULT_DIMENSIONS)
        assert self._objectives.shape == (n, NUM_OBJECTIVES)
        assert self._violations.shape == (n,)

        if self.capacity is not None:
            assert n <= self.capacity, f"Archive size {n} exceeds capacity {self.capacity}."

        if n == 0:
            return

        report = evaluate_constraints(
            self._positions,
            forbidden=forbidden,
            feasibility_tol=self.feasibility_tol,
        )
        assert np.all(report.is_feasible), "Archive contains an infeasible configuration."
        assert np.all(self._violations <= self.feasibility_tol)

        unique_objs = np.unique(self._objectives, axis=0)
        assert len(unique_objs) == n, "Archive contains duplicate objective vectors."

        for i in range(n):
            for j in range(n):
                if i != j:
                    assert not pareto_dominates(
                        self._objectives[i], self._objectives[j]
                    ), f"Archive point {i} dominates archive point {j}."
