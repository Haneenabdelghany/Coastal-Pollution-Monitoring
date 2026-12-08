"""R2 Multi-Objective Grey Wolf Optimizer (MOGWO).

Role R2 - Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03

* 30 wolves in [0, 1]^12, one batch of 30 initial candidates, then 99 updates:
  30 + 99 * 30 = 3,000 objective-vector evaluations (feasible or not).
* Three leaders (alpha, beta, delta) per wolf from the shared archive by crowding
  tournaments; least-violation wolf as fallback while the archive is empty.
* Control parameter a decreases linearly from 2 to 0 over the 99 updates:
  a_k = 2 (1 - k / 98), k = 0..98.
* For every leader L_l (elementwise, r1, r2 ~ U(0,1)^12):
      A_l = 2 a r1 - a,   C_l = 2 r2,   X_l = L_l - A_l * |C_l * L_l - v|
  and the wolf moves to clip((X_1 + X_2 + X_3) / 3, 0, 1).

Conventions follow R1's MOPSO so the two are comparable: one generator
``default_rng(seed)`` per run, whose first draw is the initial population (so MOGWO
and R1's MOPSO start from identical wolves/particles for the same seed), the shared
capacity-100 archive uses that generator, and objectives come from R1's
``objective_values`` through the shared ``EvaluationLedger``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from time import perf_counter

import numpy as np
import pandas as pd

from .archive import ExternalArchive
from .constraints import DIMENSIONS, clip_to_map
from .r1_bridge import R1Foundation, load_r1_foundation
from .shared_interfaces import ARCHIVE_CAPACITY, BUDGET, POPULATION, EvaluationLedger

N_LEADERS: int = 3
A_START: float = 2.0
A_END: float = 0.0


def a_schedule(update: int, total_updates: int) -> float:
    """Linear control parameter: 2.0 at the first update, 0.0 at the last."""
    if not 0 <= update < total_updates:
        raise ValueError("update index out of range")
    if total_updates == 1:
        return A_START
    return A_START + (A_END - A_START) * update / (total_updates - 1)


@dataclass
class WolfStep:
    """Intermediate quantities of one pack update (used for figures and checks)."""

    a: float
    leaders: np.ndarray        # (wolves, 3, 12)
    proposals: np.ndarray      # (wolves, 3, 12): X_1, X_2, X_3
    new_positions: np.ndarray  # (wolves, 12), clipped
    exploring_share: float     # share of |A| entries > 1
    mean_abs_A: float


def wolf_update(wolves: np.ndarray, violation: np.ndarray, archive: ExternalArchive,
                a: float, generator: np.random.Generator) -> WolfStep:
    """Move every wolf once toward its three archive leaders."""
    n = len(wolves)
    leaders = np.empty((n, N_LEADERS, DIMENSIONS))
    proposals = np.empty_like(leaders)
    abs_A = np.empty_like(leaders)
    for w in range(n):
        leaders[w] = archive.select_leaders(wolves, violation, N_LEADERS)
        r1 = generator.random((N_LEADERS, DIMENSIONS))
        r2 = generator.random((N_LEADERS, DIMENSIONS))
        A = 2.0 * a * r1 - a
        C = 2.0 * r2
        proposals[w] = leaders[w] - A * np.abs(C * leaders[w] - wolves[w])
        abs_A[w] = np.abs(A)
    return WolfStep(
        a=a, leaders=leaders, proposals=proposals,
        new_positions=clip_to_map(proposals.mean(axis=1)),
        exploring_share=float((abs_A > 1).mean()), mean_abs_A=float(abs_A.mean()),
    )


@dataclass
class MOGWOResult:
    seed: int
    evaluations: int
    feasible_evaluations: int
    seconds: float
    front: ExternalArchive
    progress: pd.DataFrame
    initial_positions: np.ndarray
    final_positions: np.ndarray
    a_values: np.ndarray = field(default_factory=lambda: np.empty(0))

    @property
    def feasible_fraction(self) -> float:
        return self.feasible_evaluations / self.evaluations


def run_mogwo(seed: int, budget: int = BUDGET,
              foundation: R1Foundation | None = None) -> MOGWOResult:
    """One MOGWO run with an exact evaluation budget (default 3,000)."""
    # Same structure as R1's optimize_particles; only the position update differs.
    r1 = foundation or load_r1_foundation()
    clock = perf_counter()
    generator = np.random.default_rng(seed)
    ledger = EvaluationLedger(budget, r1)
    front = ExternalArchive(ARCHIVE_CAPACITY, generator)
    population = generator.uniform(0, 1, (POPULATION, DIMENSIONS))
    initial = population.copy()
    values, violation, viable = ledger.score(population)
    front.admit(population, values, viable)
    total_updates = budget // POPULATION - 1
    a_values = np.array([a_schedule(k, total_updates) for k in range(total_updates)])
    best_seen = np.full(3, np.inf)
    history = []
    for generation in range(budget // POPULATION):
        diagnostics = (np.nan, np.nan, np.nan)  # generation 0 has no wolf update
        if generation > 0:
            a = float(a_values[generation - 1])
            step = wolf_update(population, violation, front, a, generator)
            population = step.new_positions
            values, violation, viable = ledger.score(population)
            front.admit(population, values, viable)
            diagnostics = (a, step.exploring_share, step.mean_abs_A)
        if viable.any():
            best_seen = np.minimum(best_seen, values[viable].min(axis=0))
        history.append((ledger.used, len(front.values), ledger.feasible / ledger.used,
                        *best_seen, *diagnostics,
                        float(violation.mean()), float(population.std(axis=0).mean())))
    assert ledger.used == budget
    progress = pd.DataFrame(history, columns=[
        "evaluations", "archive_size", "feasible_fraction", "best_f1", "best_f2", "best_f3",
        "a", "exploring_share", "mean_abs_A", "mean_violation", "population_spread",
    ])
    return MOGWOResult(seed, ledger.used, ledger.feasible, perf_counter() - clock, front,
                       progress, initial, population.copy(), a_values)
