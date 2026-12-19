"""R2 shared optimization interface, built on the R1 foundation.

Role R2 - Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03

Every optimizer (R1's MOPSO, R2's MOGWO, R3's Random Search) uses the same pieces:

* ``EvaluationLedger(budget)``: counts every evaluated candidate, feasible or not,
  and refuses to exceed the budget. Its ``score`` method has the same contract as
  R1's ledger: ``values, violation, viable = ledger.score(population)``, with
  objectives from **R1's** ``objective_values`` and feasibility from R2's constraints;
* ``ExternalArchive(100, generator)``: the shared feasible Pareto archive.

``run_r1_mopso_with_shared_archive`` runs R1's *unmodified* ``optimize_particles``
with only two names swapped for R2's shared pieces (``ParticleFront`` -> R2 archive,
``constraint_status`` -> R2 constraints). R2 does not re-implement MOPSO.
"""

from __future__ import annotations

import numpy as np

from .archive import ExternalArchive
from .constraints import constraint_status
from .r1_bridge import R1Foundation, load_r1_foundation

POPULATION: int = 30
BUDGET: int = 3000
ARCHIVE_CAPACITY: int = 100
RUN_SEEDS: tuple[int, ...] = (0, 1, 2, 3, 4)


def r2_constraint_status_for_r1(vectors: np.ndarray, data: object = None):
    """R2 constraint check with the call signature of R1's ``constraint_status(vectors, data)``."""
    forbidden = load_r1_foundation().coast.excluded if data is None else data.excluded
    coast = load_r1_foundation().coast if data is None else data
    return constraint_status(
        vectors,
        forbidden=forbidden,
        coverage_points=coast.points,
        coverage_demand=coast.demand,
        coverage_radius=0.12,
    )


class EvaluationLedger:
    """Budget-enforcing evaluator shared by all optimizers."""

    def __init__(self, budget: int = BUDGET, foundation: R1Foundation | None = None,
                 batch: int = POPULATION) -> None:
        if budget < batch or budget % batch:
            raise ValueError(f"Budget must be a positive multiple of {batch}.")
        self.r1 = foundation or load_r1_foundation()
        self.budget = budget
        self.used = 0
        self.feasible = 0

    def score(self, population: np.ndarray):
        population = np.asarray(population, dtype=float)
        if self.used + len(population) > self.budget:
            raise RuntimeError("Evaluation budget would be exceeded.")
        values = self.r1.objective_values(population)
        violation, viable = constraint_status(population, forbidden=self.r1.coast.excluded)
        self.used += len(population)
        self.feasible += int(viable.sum())
        return values, violation, viable


def run_r1_mopso_with_shared_archive(seed: int, budget: int = BUDGET,
                                     foundation: R1Foundation | None = None):
    """Run R1's own ``optimize_particles`` using R2's archive and constraint checks."""
    r1 = foundation or load_r1_foundation()
    patched = r1.namespace_with(
        ParticleFront=ExternalArchive,
        constraint_status=r2_constraint_status_for_r1,
    )
    return patched.optimize_particles(seed, budget)
