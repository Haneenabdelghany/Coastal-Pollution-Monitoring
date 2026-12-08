"""Coastal Pollution Monitoring - R2 package (MOGWO & shared optimization).

Team S2-03 | dataset seed 2611
R2: Khaled Tahawy Mohamed Metwally (231003483)

Builds on R1 (Haneen Magdy Ata El-Ghany, 231000549): the dataset, the three
objectives and MOPSO are R1's and are used through :mod:`.r1_bridge`, unchanged.
R2 owns feasibility/violation, feasibility-first dominance, crowding distance,
the shared capacity-100 archive, the shared evaluation ledger and MOGWO.
"""

from .archive import DEFAULT_CAPACITY, ExternalArchive
from .constraints import (
    FEASIBILITY_TOL, FORBIDDEN_CENTERS, MIN_CLEARANCE, MIN_SEPARATION,
    ConstraintReport, clip_to_map, constraint_status, evaluate_constraints,
)
from .mogwo import MOGWOResult, a_schedule, run_mogwo, wolf_update
from .pareto import (
    crowding_distance, dominates, feasibility_first_compare, non_dominated_mask,
    should_replace_memory,
)
from .r1_bridge import R1Foundation, load_r1_foundation, r1_objectives
from .shared_interfaces import (
    ARCHIVE_CAPACITY, BUDGET, POPULATION, RUN_SEEDS, EvaluationLedger,
    run_r1_mopso_with_shared_archive,
)

__all__ = [
    "ARCHIVE_CAPACITY", "BUDGET", "ConstraintReport", "DEFAULT_CAPACITY", "EvaluationLedger",
    "ExternalArchive", "FEASIBILITY_TOL", "FORBIDDEN_CENTERS", "MIN_CLEARANCE",
    "MIN_SEPARATION", "MOGWOResult", "POPULATION", "R1Foundation", "RUN_SEEDS",
    "a_schedule", "clip_to_map", "constraint_status", "crowding_distance", "dominates",
    "evaluate_constraints", "feasibility_first_compare", "load_r1_foundation",
    "non_dominated_mask", "r1_objectives", "run_mogwo", "run_r1_mopso_with_shared_archive",
    "should_replace_memory", "wolf_update",
]
