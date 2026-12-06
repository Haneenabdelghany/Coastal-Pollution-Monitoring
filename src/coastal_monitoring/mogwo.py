"""Multi-Objective Grey Wolf Optimizer (MOGWO) for Coastal Pollution Monitoring.

Role R2 — Khaled Tahawy Mohamed Metwally (Student ID: 231003483) | Team S2-03

Implements Section 8.2 of the official project specification:
- Population: 30 wolves in [0, 1]^12 (six 2-D coastal monitoring stations).
- Archive leaders: 3 leaders (alpha, beta, delta) selected per wolf from the shared
  capacity-100 external Pareto archive via 2-candidate crowding-distance tournaments
  (distinct without replacement when archive size >= 3; sampled with replacement when
  1 <= archive size < 3; least-violation wolf fallback when archive is empty).
- Linear control schedule: ``a`` decreases linearly from ``2.0`` to ``0.0`` across
  the ``99`` position updates (``a_k = 2 * (1 - k / 98)`` for ``k = 0 .. 98``).
- Encircling & hunting equations (elementwise in R^12 for each leader l in {1, 2, 3}):
      A_l = 2 * a * r_{1,l} - a
      C_l = 2 * r_{2,l}
      X_l = leader_l - A_l * |C_l * leader_l - v|
      v_new = clip((X_1 + X_2 + X_3) / 3, 0, 1)
  where r_{1,l}, r_{2,l} ~ Uniform(0, 1)^12 are drawn independently per wolf and leader.
- Exact evaluation budget: 30 initial + 99 * 30 updates = 3,000 evaluations per run,
  with all feasible and infeasible proposals counted identically by ``EvaluationLedger``.
"""

from __future__ import annotations

from dataclasses import dataclass
from time import perf_counter
import numpy as np

from .archive import ExternalArchive
from .constraints import clip_positions, reshape_stations
from .shared_interfaces import (
    DEFAULT_CONFIG,
    STREAM_ARCHIVE_PRUNING,
    STREAM_MOGWO_INTERNAL,
    CoastalInstance,
    EvaluationLedger,
    OptimizationConfig,
    OptimizationRunResult,
    generate_initial_population,
    load_coastal_instance,
    make_stream_rng,
)


@dataclass(frozen=True)
class WolfStepDiagnostics:
    """Detailed intermediate tensors from a single MOGWO update step."""

    a_value: float
    leaders: np.ndarray           # shape (n_wolves, 3, 12)
    leader_proposals: np.ndarray  # shape (n_wolves, 3, 12) -> X_1, X_2, X_3
    unclipped_positions: np.ndarray
    clipped_positions: np.ndarray
    exploration_fraction: float   # fraction of |A| entries strictly exceeding 1.0
    mean_abs_A: float


def compute_a_parameter(
    update_index: int,
    total_updates: int = 99,
    a_start: float = 2.0,
    a_end: float = 0.0,
) -> float:
    """Compute linearly decreasing encircling coefficient ``a`` for ``update_index``.

    For ``total_updates == 99`` and ``update_index in {0, ..., 98}``:
    - ``update_index == 0``  -> ``a = 2.0``
    - ``update_index == 98`` -> ``a = 0.0``
    """
    if total_updates < 1:
        raise ValueError(f"total_updates must be >= 1, got {total_updates}.")
    if not (0 <= update_index < total_updates):
        raise ValueError(
            f"update_index {update_index} out of range [0, {total_updates - 1}]."
        )
    if total_updates == 1:
        return float(a_start)
    fraction = update_index / (total_updates - 1)
    return float(a_start + fraction * (a_end - a_start))


def mogwo_wolf_update(
    positions: np.ndarray,
    violations: np.ndarray,
    archive: ExternalArchive,
    a_value: float,
    wolf_rng: np.random.Generator,
    n_leaders: int = DEFAULT_CONFIG.mogwo_leaders,
    num_stations: int = DEFAULT_CONFIG.num_stations,
) -> WolfStepDiagnostics:
    """Perform one full-population MOGWO position update across all wolves."""
    stations, _ = reshape_stations(positions, num_stations=num_stations)
    n_wolves = len(stations)
    dims = 2 * num_stations
    current = stations.reshape(n_wolves, dims)

    leaders_all = np.empty((n_wolves, n_leaders, dims), dtype=float)
    proposals_all = np.empty((n_wolves, n_leaders, dims), dtype=float)
    abs_a_sum = 0.0
    explore_count = 0
    total_entries = n_wolves * n_leaders * dims

    for w in range(n_wolves):
        leaders = archive.select_leaders(
            n_leaders=n_leaders,
            population=current,
            violations=violations,
            distinct=True,
            rng=archive.rng,
        )
        r1 = wolf_rng.random((n_leaders, dims))
        r2 = wolf_rng.random((n_leaders, dims))

        coeff_A = 2.0 * a_value * r1 - a_value
        coeff_C = 2.0 * r2
        distance_to_leaders = np.abs(coeff_C * leaders - current[w, None, :])
        x_leaders = leaders - coeff_A * distance_to_leaders

        leaders_all[w] = leaders
        proposals_all[w] = x_leaders
        abs_A = np.abs(coeff_A)
        abs_a_sum += float(abs_A.sum())
        explore_count += int(np.count_nonzero(abs_A > 1.0))

    unclipped = proposals_all.mean(axis=1)
    clipped = clip_positions(unclipped, lower=0.0, upper=1.0, num_stations=num_stations)
    return WolfStepDiagnostics(
        a_value=float(a_value),
        leaders=leaders_all,
        leader_proposals=proposals_all,
        unclipped_positions=unclipped,
        clipped_positions=clipped,
        exploration_fraction=explore_count / total_entries if total_entries > 0 else 0.0,
        mean_abs_A=abs_a_sum / total_entries if total_entries > 0 else 0.0,
    )


def run_mogwo(
    seed: int,
    instance: CoastalInstance | None = None,
    config: OptimizationConfig = DEFAULT_CONFIG,
    budget: int | None = None,
    initial_positions: np.ndarray | None = None,
) -> OptimizationRunResult:
    """Execute Multi-Objective Grey Wolf Optimizer (MOGWO) on the coastal instance."""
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
    wolf_rng = make_stream_rng(seed, STREAM_MOGWO_INTERNAL)
    archive = ExternalArchive(
        capacity=config.archive_capacity,
        rng=make_stream_rng(seed, STREAM_ARCHIVE_PRUNING),
        feasibility_tol=config.feasibility_tol,
    )

    init_pop = (
        generate_initial_population(seed, config.population_size, config.dimensions)
        if initial_positions is None
        else clip_positions(initial_positions, num_stations=config.num_stations)
    )
    positions = init_pop.copy()

    batch, report = ledger.evaluate_batch(positions)
    archive.update_batch(batch)
    ledger.record_step(
        step_index=0,
        archive=archive,
        population_positions=positions,
        report=report,
        extra={
            "a_value": config.mogwo_a_start,
            "exploration_fraction": 0.5,
            "mean_abs_A": config.mogwo_a_start / 2.0,
        },
    )

    total_updates = total_budget // config.population_size - 1
    a_schedule: list[float] = []
    for update_idx in range(total_updates):
        a_val = compute_a_parameter(
            update_index=update_idx,
            total_updates=total_updates,
            a_start=config.mogwo_a_start,
            a_end=config.mogwo_a_end,
        )
        a_schedule.append(a_val)
        step_diag = mogwo_wolf_update(
            positions=positions,
            violations=batch.violations,
            archive=archive,
            a_value=a_val,
            wolf_rng=wolf_rng,
            n_leaders=config.mogwo_leaders,
            num_stations=config.num_stations,
        )
        positions = step_diag.clipped_positions
        batch, report = ledger.evaluate_batch(positions)
        archive.update_batch(batch)
        ledger.record_step(
            step_index=update_idx + 1,
            archive=archive,
            population_positions=positions,
            report=report,
            extra={
                "a_value": a_val,
                "exploration_fraction": step_diag.exploration_fraction,
                "mean_abs_A": step_diag.mean_abs_A,
            },
        )

    elapsed = perf_counter() - start_clock
    assert ledger.used == total_budget
    return OptimizationRunResult(
        method="MOGWO",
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
            "a_schedule": np.array(a_schedule, dtype=float),
            "n_leaders": config.mogwo_leaders,
            "num_updates": total_updates,
        },
    )
