"""Shared optimization interfaces connecting R1 (MOPSO), R2 (MOGWO), and R3 (Random Search).

Role R2 — Khaled Tahawy Mohamed Metwally (Student ID: 231003483) | Team S2-03

Implements the shared interface contract across all three team roles:
- Canonical seed-2611 dataset loader & SHA-256 verifier compatible with Haneen's
  ``data/r1_instance.npz`` (R1: Haneen Magdy Ata El-Ghany | 231000549).
- Canonical three-objective evaluator ``evaluate_objectives`` returning ``[f1, f2, f3]``.
- ``EvaluationLedger`` counting every evaluated candidate (including initialization and
  infeasible proposals) and enforcing exact budget caps.
- Fair per-seed initial population generator ``generate_initial_population(seed)`` and
  isolated internal RNG streams ``make_stream_rng(seed, tag)``.
- Shared-interface adapters ``run_mopso_shared`` and ``run_random_search_shared``
  verifying plug-and-play compatibility of R2's constraints, Pareto dominance, crowding
  distance, and capacity-100 external archive with both MOPSO (R1) and Random Search (R3:
  Ziyad Yasser Atef Azzaz | 231002972).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
from pathlib import Path
from time import perf_counter
import numpy as np
import pandas as pd
from scipy.interpolate import RegularGridInterpolator

from .archive import CandidateBatch, ExternalArchive
from .constraints import (
    ConstraintReport,
    clip_positions,
    evaluate_constraints,
    reshape_stations,
)
from .pareto import should_replace_personal_best


@dataclass(frozen=True)
class OptimizationConfig:
    """Centralized official Team S2-03 configuration constants."""

    team_seed: int = 2611
    num_stations: int = 6
    dimensions: int = 12
    population_size: int = 30
    max_evaluations: int = 3000
    archive_capacity: int = 100
    run_seeds: tuple[int, ...] = (0, 1, 2, 3, 4)
    coverage_sigma: float = 0.12
    min_separation: float = 0.08
    min_clearance: float = 0.09
    feasibility_tol: float = 1e-9
    # Official MOPSO parameters (Section 8.1)
    mopso_inertia: float = 0.7
    mopso_c1: float = 1.5
    mopso_c2: float = 1.5
    mopso_velocity_limit: float = 0.2
    # Official MOGWO parameters (Section 8.2)
    mogwo_leaders: int = 3
    mogwo_a_start: float = 2.0
    mogwo_a_end: float = 0.0
    # Convergence checkpoints (Section 11.4)
    checkpoints: tuple[int, ...] = (
        300, 600, 900, 1200, 1500, 1800, 2100, 2400, 2700, 3000
    )

    @property
    def num_updates(self) -> int:
        return self.max_evaluations // self.population_size - 1


DEFAULT_CONFIG = OptimizationConfig()

# Deterministic stream tags decoupling initialization from internal algorithm randomness
STREAM_MOPSO_INTERNAL: int = 101
STREAM_MOGWO_INTERNAL: int = 202
STREAM_ARCHIVE_PRUNING: int = 901
STREAM_HISTORY_ARCHIVE: int = 903


@dataclass(frozen=True)
class CoastalInstance:
    """Immutable coastal pollution monitoring simulation dataset (Team seed 2611)."""

    nodes: np.ndarray
    D: np.ndarray
    g: np.ndarray
    R: np.ndarray
    hot: np.ndarray
    depot: np.ndarray
    forbidden: np.ndarray
    base: np.ndarray
    peak: np.ndarray
    seed: int = 2611
    _interpolator: RegularGridInterpolator = field(
        init=False, repr=False, compare=False
    )

    def __post_init__(self) -> None:
        interp = RegularGridInterpolator(
            (self.g, self.g), self.R, method="linear", bounds_error=True
        )
        object.__setattr__(self, "_interpolator", interp)

    # Aliases matching Haneen's R1 CoastalData attributes
    @property
    def points(self) -> np.ndarray:
        return self.nodes

    @property
    def demand(self) -> np.ndarray:
        return self.D

    @property
    def axis(self) -> np.ndarray:
        return self.g

    @property
    def raster(self) -> np.ndarray:
        return self.R

    @property
    def hotspots(self) -> np.ndarray:
        return self.hot

    @property
    def excluded(self) -> np.ndarray:
        return self.forbidden

    @property
    def base_demand(self) -> np.ndarray:
        return self.base

    @property
    def peak_hour(self) -> np.ndarray:
        return self.peak


def generate_coastal_instance(seed: int = DEFAULT_CONFIG.team_seed) -> CoastalInstance:
    """Generate the exact official synthetic dataset preserving Section 3 RNG order."""
    rng = np.random.default_rng(seed)
    nodes = rng.uniform(0.05, 0.95, size=(30, 2))
    base = rng.uniform(0.5, 1.5, size=30)
    peak = rng.integers(0, 24, size=30)

    t = np.arange(24)[:, None]
    dt = np.minimum(np.abs(t - peak), 24 - np.abs(t - peak))
    D = base[None, :] * (0.25 + np.exp(-(dt**2) / 18.0))

    hot = rng.uniform(0.15, 0.85, size=(4, 2))
    g = np.linspace(0.0, 1.0, 40)
    gx, gy = np.meshgrid(g, g, indexing="ij")
    xy = np.stack((gx, gy), axis=-1)

    bumps = np.exp(-np.sum((xy[:, :, None, :] - hot) ** 2, axis=-1) / (2.0 * 0.10**2)).max(
        axis=2
    )
    R = 0.6 * bumps + 0.2 * (np.sin(6.0 * np.pi * gx) ** 2 + np.sin(6.0 * np.pi * gy) ** 2)

    depot = np.array([0.5, 0.5], dtype=float)
    forbidden = np.array([[0.25, 0.75], [0.75, 0.25]], dtype=float)

    arrays = (nodes, D, g, R, hot, depot, forbidden, base, peak)
    for arr in arrays:
        arr.flags.writeable = False

    return CoastalInstance(*arrays, seed=int(seed))


def instance_digest(instance: CoastalInstance) -> str:
    """Compute SHA-256 content fingerprint matching R1's ``data_digest``."""
    digest = hashlib.sha256()
    digest.update(str(instance.seed).encode())
    for arr in (
        instance.nodes,
        instance.D,
        instance.g,
        instance.R,
        instance.hot,
        instance.depot,
        instance.forbidden,
        instance.base,
        instance.peak,
    ):
        digest.update(str((arr.shape, arr.dtype.str)).encode())
        digest.update(arr.tobytes())
    return digest.hexdigest()


def validate_instance(
    instance: CoastalInstance,
    expected_seed: int = DEFAULT_CONFIG.team_seed,
) -> None:
    """Validate all official shapes, bounds, finiteness, and immutability."""
    assert instance.seed == expected_seed
    assert instance.nodes.shape == (30, 2)
    assert instance.D.shape == (24, 30)
    assert instance.g.shape == (40,)
    assert instance.R.shape == (40, 40)
    assert instance.hot.shape == (4, 2)
    assert instance.depot.shape == (2,)
    assert instance.forbidden.shape == (2, 2)
    for arr in (instance.nodes, instance.D, instance.g, instance.R, instance.hot):
        assert np.isfinite(arr).all()
        assert not arr.flags.writeable
    assert np.all((instance.nodes >= 0.05) & (instance.nodes <= 0.95))
    assert np.all(instance.D > 0.0)
    assert np.all((instance.R >= 0.0) & (instance.R <= 1.0))
    np.testing.assert_array_equal(instance.depot, np.array([0.5, 0.5]))
    np.testing.assert_array_equal(
        instance.forbidden, np.array([[0.25, 0.75], [0.75, 0.25]])
    )


def load_coastal_instance(
    npz_path: str | Path | None = None,
    expected_seed: int = DEFAULT_CONFIG.team_seed,
    verify_against_generator: bool = True,
) -> CoastalInstance:
    """Load Haneen's ``data/r1_instance.npz`` (or ``instance.npz``) and verify seed-2611 integrity."""
    repo_root = Path(__file__).resolve().parents[2]
    cwd = Path.cwd()
    candidates = (
        [Path(npz_path)]
        if npz_path is not None
        else [
            cwd / "data" / "r1_instance.npz",
            repo_root / "data" / "r1_instance.npz",
            cwd / "data" / "instance.npz",
            repo_root / "data" / "instance.npz",
            cwd / "instance.npz",
            repo_root / "instance.npz",
        ]
    )
    chosen: Path | None = next((p for p in candidates if p.is_file()), None)
    canonical = generate_coastal_instance(expected_seed)

    if chosen is None:
        return canonical

    with np.load(chosen, allow_pickle=False) as stored:
        seed_key = "seed" if "seed" in stored else "team_seed"
        loaded_seed = int(stored[seed_key].item()) if seed_key in stored else expected_seed
        nodes = stored["nodes"].astype(float, copy=True)
        D = stored["D"].astype(float, copy=True)
        g = stored["g"].astype(float, copy=True)
        R = stored["R"].astype(float, copy=True)
        depot = stored["depot"].astype(float, copy=True)
        forbidden = stored["forbidden"].astype(float, copy=True)
        hot = (
            stored["hot"].astype(float, copy=True)
            if "hot" in stored
            else canonical.hot.copy()
        )
        base = (
            stored["base"].astype(float, copy=True)
            if "base" in stored
            else canonical.base.copy()
        )
        peak = stored["peak"].copy() if "peak" in stored else canonical.peak.copy()

    for arr in (nodes, D, g, R, hot, depot, forbidden, base, peak):
        arr.flags.writeable = False

    instance = CoastalInstance(
        nodes=nodes,
        D=D,
        g=g,
        R=R,
        hot=hot,
        depot=depot,
        forbidden=forbidden,
        base=base,
        peak=peak,
        seed=loaded_seed,
    )
    validate_instance(instance, expected_seed=expected_seed)
    if verify_against_generator:
        assert instance_digest(instance) == instance_digest(canonical), (
            f"Loaded instance {chosen} does not match official seed-{expected_seed} generator."
        )
    return instance


def evaluate_objectives(
    positions: np.ndarray,
    instance: CoastalInstance,
    demand_override: np.ndarray | None = None,
    config: OptimizationConfig = DEFAULT_CONFIG,
) -> np.ndarray:
    """Evaluate the three official minimization objectives ``[f1, f2, f3]`` (Section 5)."""
    stations, was_1d = reshape_stations(positions, num_stations=config.num_stations)
    if np.any(stations < 0.0) or np.any(stations > 1.0):
        raise ValueError("Objective evaluation requires station coordinates inside [0, 1].")

    demand = instance.D if demand_override is None else np.asarray(demand_override, dtype=float)
    if demand.shape != instance.D.shape or not np.isfinite(demand).all() or np.any(demand <= 0.0):
        raise ValueError(f"Expected positive finite demand matrix of shape {instance.D.shape}.")

    deltas = stations[:, :, None, :] - instance.nodes[None, None, :, :]
    nearest_sq = np.square(deltas).sum(axis=3).min(axis=1)
    unmet_node = -np.expm1(-nearest_sq / (2.0 * config.coverage_sigma**2))
    hourly_unmet = np.einsum("nj,tj->nt", unmet_node, demand) / demand.sum(axis=1)
    f1 = hourly_unmet.max(axis=1)

    station_risks = instance._interpolator(stations.reshape(-1, 2)).reshape(
        len(stations), config.num_stations
    )
    f2 = station_risks.mean(axis=1)

    depot_dists = np.linalg.norm(stations - instance.depot[None, None, :], axis=2)
    f3 = depot_dists.sum(axis=1) / (config.num_stations * np.sqrt(2.0))

    result = np.column_stack((f1, f2, f3))
    if not np.isfinite(result).all():
        raise RuntimeError("Non-finite objective value encountered.")
    return result[0] if was_1d else result


def generate_initial_population(
    run_seed: int,
    population_size: int = DEFAULT_CONFIG.population_size,
    dimensions: int = DEFAULT_CONFIG.dimensions,
) -> np.ndarray:
    """Generate the canonical uniform ``[0, 1]^12`` initial population for ``run_seed``."""
    rng = np.random.default_rng(run_seed)
    return rng.uniform(0.0, 1.0, size=(population_size, dimensions))


def make_stream_rng(run_seed: int, stream_tag: int) -> np.random.Generator:
    """Create an isolated, deterministic RNG stream decoupled from initialization."""
    return np.random.default_rng([int(run_seed), int(stream_tag)])


class EvaluationLedger:
    """Strict evaluation counter and batch evaluator shared across MOPSO, MOGWO, and Random Search."""

    def __init__(
        self,
        budget: int,
        instance: CoastalInstance,
        config: OptimizationConfig = DEFAULT_CONFIG,
        track_cumulative_history: bool = True,
        history_seed: int = 0,
    ) -> None:
        if budget < config.population_size or budget % config.population_size != 0:
            raise ValueError(
                f"Budget must be a positive multiple of {config.population_size}, got {budget}."
            )
        self.budget: int = int(budget)
        self.instance: CoastalInstance = instance
        self.config: OptimizationConfig = config
        self.used: int = 0
        self.feasible_count: int = 0
        self.best_feasible_objectives: np.ndarray = np.full(3, np.inf, dtype=float)
        self.history_archive: ExternalArchive | None = (
            ExternalArchive(
                capacity=None,
                rng=make_stream_rng(history_seed, STREAM_HISTORY_ARCHIVE),
                feasibility_tol=config.feasibility_tol,
            )
            if track_cumulative_history
            else None
        )
        self._records: list[dict[str, float | int]] = []

    @property
    def feasible_fraction(self) -> float:
        return 0.0 if self.used == 0 else self.feasible_count / self.used

    def evaluate_batch(self, positions: np.ndarray) -> tuple[CandidateBatch, ConstraintReport]:
        """Evaluate objectives and constraints on an in-bounds batch and advance counters."""
        stations, _ = reshape_stations(positions, num_stations=self.config.num_stations)
        flat = stations.reshape(len(stations), self.config.dimensions)
        if self.used + len(flat) > self.budget:
            raise RuntimeError(
                f"Evaluation budget overrun: attempted {self.used + len(flat)} > {self.budget}."
            )

        objectives = evaluate_objectives(flat, self.instance, config=self.config)
        report = evaluate_constraints(
            flat,
            forbidden=self.instance.forbidden,
            min_separation=self.config.min_separation,
            min_clearance=self.config.min_clearance,
            feasibility_tol=self.config.feasibility_tol,
            num_stations=self.config.num_stations,
        )

        self.used += len(flat)
        self.feasible_count += int(np.count_nonzero(report.is_feasible))
        if np.any(report.is_feasible):
            self.best_feasible_objectives = np.minimum(
                self.best_feasible_objectives,
                objectives[report.is_feasible].min(axis=0),
            )

        batch = CandidateBatch(
            positions=flat.copy(),
            objectives=objectives,
            violations=report.total_violation,
            is_feasible=report.is_feasible,
        )
        if self.history_archive is not None:
            self.history_archive.update_batch(batch)
        return batch, report

    def record_step(
        self,
        step_index: int,
        archive: ExternalArchive,
        population_positions: np.ndarray,
        report: ConstraintReport,
        extra: dict[str, float] | None = None,
    ) -> None:
        """Record iteration diagnostics for convergence and mechanism visualizations."""
        spread = float(np.std(population_positions, axis=0).mean())
        row: dict[str, float | int] = {
            "step": int(step_index),
            "evaluations": int(self.used),
            "archive_size": int(len(archive)),
            "cumulative_nondom_size": (
                int(len(self.history_archive)) if self.history_archive is not None else len(archive)
            ),
            "batch_feasible": int(np.count_nonzero(report.is_feasible)),
            "feasible_evaluations": int(self.feasible_count),
            "feasible_fraction": float(self.feasible_fraction),
            "best_f1": float(self.best_feasible_objectives[0]),
            "best_f2": float(self.best_feasible_objectives[1]),
            "best_f3": float(self.best_feasible_objectives[2]),
            "mean_violation": float(report.total_violation.mean()),
            "min_violation": float(report.total_violation.min()),
            "mean_separation_violation": float(report.separation_violation.mean()),
            "mean_exclusion_violation": float(report.exclusion_violation.mean()),
            "population_spread": spread,
        }
        if extra:
            row.update(extra)
        self._records.append(row)

    def to_dataframe(self) -> pd.DataFrame:
        return pd.DataFrame(self._records)


@dataclass
class OptimizationRunResult:
    """Standardized return container across MOPSO, MOGWO, and Random Search."""

    method: str
    seed: int
    evaluations: int
    feasible_evaluations: int
    seconds: float
    archive: ExternalArchive
    cumulative_archive: ExternalArchive | None
    progress: pd.DataFrame
    initial_positions: np.ndarray
    final_positions: np.ndarray
    metadata: dict[str, object] = field(default_factory=dict)

    @property
    def feasible_fraction(self) -> float:
        return self.feasible_evaluations / self.evaluations if self.evaluations > 0 else 0.0


def run_mopso_shared(
    seed: int,
    instance: CoastalInstance | None = None,
    config: OptimizationConfig = DEFAULT_CONFIG,
    budget: int | None = None,
    initial_positions: np.ndarray | None = None,
    single_rng_r1_compatible: bool = False,
) -> OptimizationRunResult:
    """Shared-interface MOPSO adapter verifying R1 <-> R2 compatibility."""
    active_instance = load_coastal_instance() if instance is None else instance
    total_budget = config.max_evaluations if budget is None else int(budget)
    start_clock = perf_counter()

    ledger = EvaluationLedger(
        budget=total_budget,
        instance=active_instance,
        config=config,
        track_cumulative_history=not single_rng_r1_compatible,
        history_seed=seed,
    )

    if single_rng_r1_compatible:
        shared_rng = np.random.default_rng(seed)
        mopso_rng = shared_rng
        archive = ExternalArchive(
            capacity=config.archive_capacity,
            rng=shared_rng,
            feasibility_tol=config.feasibility_tol,
        )
        init_pop = (
            shared_rng.uniform(0.0, 1.0, size=(config.population_size, config.dimensions))
            if initial_positions is None
            else clip_positions(initial_positions, num_stations=config.num_stations)
        )
    else:
        init_pop = (
            generate_initial_population(seed, config.population_size, config.dimensions)
            if initial_positions is None
            else clip_positions(initial_positions, num_stations=config.num_stations)
        )
        mopso_rng = make_stream_rng(seed, STREAM_MOPSO_INTERNAL)
        archive = ExternalArchive(
            capacity=config.archive_capacity,
            rng=make_stream_rng(seed, STREAM_ARCHIVE_PRUNING),
            feasibility_tol=config.feasibility_tol,
        )

    positions = init_pop.copy()
    velocities = np.zeros_like(positions)

    batch, report = ledger.evaluate_batch(positions)
    pbest_pos = batch.positions.copy()
    pbest_obj = batch.objectives.copy()
    pbest_viol = batch.violations.copy()
    pbest_feas = batch.is_feasible.copy()

    archive.update_batch(batch)
    ledger.record_step(
        step_index=0,
        archive=archive,
        population_positions=positions,
        report=report,
        extra={"max_speed": 0.0},
    )

    num_updates = total_budget // config.population_size - 1
    for step in range(1, num_updates + 1):
        leaders = np.stack(
            [
                archive.select_leader(
                    population=positions,
                    violations=batch.violations,
                    rng=archive.rng,
                )
                for _ in range(config.population_size)
            ],
            axis=0,
        )
        r1 = mopso_rng.random(positions.shape)
        r2 = mopso_rng.random(positions.shape)

        velocities = (
            config.mopso_inertia * velocities
            + config.mopso_c1 * r1 * (pbest_pos - positions)
            + config.mopso_c2 * r2 * (leaders - positions)
        )
        velocities = np.clip(
            velocities, -config.mopso_velocity_limit, config.mopso_velocity_limit
        )
        positions = clip_positions(positions + velocities, num_stations=config.num_stations)

        batch, report = ledger.evaluate_batch(positions)
        for idx in range(config.population_size):
            if should_replace_personal_best(
                new_obj=batch.objectives[idx],
                new_viol=float(batch.violations[idx]),
                old_obj=pbest_obj[idx],
                old_viol=float(pbest_viol[idx]),
                rng=mopso_rng,
                feasibility_tol=config.feasibility_tol,
                new_feasible=bool(batch.is_feasible[idx]),
                old_feasible=bool(pbest_feas[idx]),
            ):
                pbest_pos[idx] = batch.positions[idx]
                pbest_obj[idx] = batch.objectives[idx]
                pbest_viol[idx] = batch.violations[idx]
                pbest_feas[idx] = batch.is_feasible[idx]

        archive.update_batch(batch)
        ledger.record_step(
            step_index=step,
            archive=archive,
            population_positions=positions,
            report=report,
            extra={"max_speed": float(np.abs(velocities).max())},
        )

    elapsed = perf_counter() - start_clock
    assert ledger.used == total_budget
    return OptimizationRunResult(
        method="MOPSO",
        seed=int(seed),
        evaluations=ledger.used,
        feasible_evaluations=ledger.feasible_count,
        seconds=elapsed,
        archive=archive,
        cumulative_archive=ledger.history_archive,
        progress=ledger.to_dataframe(),
        initial_positions=init_pop.copy(),
        final_positions=positions.copy(),
        metadata={
            "velocity": velocities.copy(),
            "personal_best": pbest_pos.copy(),
            "velocity_limit": config.mopso_velocity_limit,
            "single_rng_r1_compatible": single_rng_r1_compatible,
        },
    )


def run_random_search_shared(
    seed: int,
    instance: CoastalInstance | None = None,
    config: OptimizationConfig = DEFAULT_CONFIG,
    budget: int | None = None,
    initial_positions: np.ndarray | None = None,
) -> OptimizationRunResult:
    """Shared-interface Uniform Random Search adapter verifying R2 <-> R3 compatibility.

    Generates uniform random candidates in ``[0, 1]^12`` in batches of ``population_size`` (30),
    without feasibility rejection sampling, routing every batch through the exact same
    ``EvaluationLedger``, ``evaluate_constraints``, and capacity-100 ``ExternalArchive``.
    """
    active_instance = load_coastal_instance() if instance is None else instance
    total_budget = config.max_evaluations if budget is None else int(budget)
    start_clock = perf_counter()

    ledger = EvaluationLedger(
        budget=total_budget,
        instance=active_instance,
        config=config,
        track_cumulative_history=True,
        history_seed=seed,
    )
    rng = np.random.default_rng(seed)
    archive = ExternalArchive(
        capacity=config.archive_capacity,
        rng=make_stream_rng(seed, STREAM_ARCHIVE_PRUNING),
        feasibility_tol=config.feasibility_tol,
    )

    num_batches = total_budget // config.population_size
    init_pop: np.ndarray | None = None
    positions: np.ndarray = np.empty((config.population_size, config.dimensions), dtype=float)

    for step in range(num_batches):
        if step == 0 and initial_positions is not None:
            positions = clip_positions(initial_positions, num_stations=config.num_stations)
            # Advance rng by one initial batch so subsequent draws remain deterministic
            _ = rng.uniform(0.0, 1.0, size=(config.population_size, config.dimensions))
        else:
            positions = rng.uniform(0.0, 1.0, size=(config.population_size, config.dimensions))

        if init_pop is None:
            init_pop = positions.copy()

        batch, report = ledger.evaluate_batch(positions)
        archive.update_batch(batch)
        ledger.record_step(
            step_index=step,
            archive=archive,
            population_positions=positions,
            report=report,
        )

    elapsed = perf_counter() - start_clock
    assert ledger.used == total_budget
    assert init_pop is not None
    return OptimizationRunResult(
        method="Random Search",
        seed=int(seed),
        evaluations=ledger.used,
        feasible_evaluations=ledger.feasible_count,
        seconds=elapsed,
        archive=archive,
        cumulative_archive=ledger.history_archive,
        progress=ledger.to_dataframe(),
        initial_positions=init_pop,
        final_positions=positions.copy(),
    )
