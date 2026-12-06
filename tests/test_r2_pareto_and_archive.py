"""Unit tests for R2 Pareto utilities, crowding distance, archive pruning, duplicates, and fallback."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest
import numpy as np

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from coastal_monitoring.archive import ExternalArchive
from coastal_monitoring.pareto import (
    crowding_distance,
    feasibility_dominates,
    feasibility_first_compare,
    non_dominated_mask,
    pareto_dominates,
    should_replace_personal_best,
)


FEASIBLE_POS = np.array(
    [
        [0.15, 0.18],
        [0.45, 0.15],
        [0.85, 0.12],
        [0.13, 0.88],
        [0.53, 0.81],
        [0.91, 0.84],
    ],
    dtype=float,
).ravel()


class TestR2ParetoAndArchive(unittest.TestCase):
    def test_pareto_dominance_and_mask(self) -> None:
        self.assertTrue(pareto_dominates([0.2, 0.3, 0.4], [0.2, 0.35, 0.4]))
        self.assertFalse(pareto_dominates([0.2, 0.3, 0.4], [0.2, 0.3, 0.4]))
        self.assertFalse(pareto_dominates([0.1, 0.5, 0.4], [0.2, 0.3, 0.4]))

        mat = np.array(
            [
                [0.2, 0.5, 0.3],
                [0.5, 0.2, 0.3],
                [0.4, 0.6, 0.4],  # dominated by row 0
                [0.5, 0.2, 0.5],  # dominated by row 1
            ]
        )
        mask = non_dominated_mask(mat)
        np.testing.assert_array_equal(mask, np.array([True, True, False, False]))

    def test_feasibility_first_comparison_and_tie_breaking(self) -> None:
        # Feasible beats infeasible even if infeasible has lower raw objectives
        self.assertTrue(feasibility_dominates([0.9, 0.9, 0.9], 0.0, [0.1, 0.1, 0.1], 0.02))
        self.assertEqual(
            feasibility_first_compare([0.9, 0.9, 0.9], 0.0, [0.1, 0.1, 0.1], 0.02), 1
        )

        # Two infeasible -> smaller violation wins
        self.assertTrue(feasibility_dominates([0.9, 0.9, 0.9], 0.01, [0.1, 0.1, 0.1], 0.05))
        self.assertEqual(
            feasibility_first_compare([0.9, 0.9, 0.9], 0.05, [0.1, 0.1, 0.1], 0.01), -1
        )

        # Mutually non-dominated feasible -> tie (0), random tie-break ~50%
        self.assertEqual(
            feasibility_first_compare([0.2, 0.6, 0.3], 0.0, [0.6, 0.2, 0.3], 0.0), 0
        )
        rng = np.random.default_rng(123)
        wins = sum(
            should_replace_personal_best([0.2, 0.6, 0.3], 0.0, [0.6, 0.2, 0.3], 0.0, rng)
            for _ in range(400)
        )
        self.assertGreater(wins, 150)
        self.assertLess(wins, 250)

    def test_crowding_distance_extremes_and_zero_range_objective(self) -> None:
        # Constant objective 1 (all 1.0) skipped; extremes get +inf; interior point gets 1.0 + 0 + 1.0 = 2.0
        pts = np.array([[0.0, 1.0, 2.0], [0.5, 1.0, 1.0], [1.0, 1.0, 0.0]])
        cd = crowding_distance(pts)
        self.assertTrue(np.isinf(cd[0]) and np.isinf(cd[2]))
        self.assertAlmostEqual(float(cd[1]), 2.0, places=12)

        # All-equal matrix -> all zero-range skipped -> zeros
        np.testing.assert_array_equal(crowding_distance(np.ones((4, 3))), np.zeros(4))

    def test_archive_duplicate_removal_and_infeasible_rejection(self) -> None:
        arch = ExternalArchive(capacity=100, rng=42)
        infeasible_pos = np.tile([0.5, 0.5], 6)

        # Infeasible candidates never enter archive
        admitted = arch.update(
            positions=np.vstack([infeasible_pos, infeasible_pos]),
            objectives=np.array([[0.05, 0.05, 0.05], [0.04, 0.04, 0.04]]),
            violations=np.array([1.2, 0.8]),
        )
        self.assertEqual(admitted, 0)
        self.assertEqual(len(arch), 0)
        self.assertEqual(arch.infeasible_rejected, 2)

        # Duplicate objective vectors rejected cleanly
        dup_positions = np.repeat(FEASIBLE_POS[None, :], 4, axis=0)
        dup_objectives = np.repeat([[0.4, 0.2, 0.3]], 4, axis=0)
        arch.update(dup_positions, dup_objectives, np.zeros(4))
        self.assertEqual(len(arch), 1)
        self.assertEqual(arch.duplicates_rejected, 3)
        arch.validate()

    def test_archive_pruning_preserves_extremes_and_enforces_capacity_100(self) -> None:
        arch = ExternalArchive(capacity=100, rng=77)
        t = np.linspace(0.0, 1.0, 135)
        # Strictly non-dominated trade-off curve across all 3 objectives
        objs = np.column_stack((t, 1.0 - t, (t - 0.5) ** 2))
        # Ensure strict mutual non-dominance by filtering
        nd_objs = objs[non_dominated_mask(objs)]
        self.assertGreater(len(nd_objs), 100)

        positions = np.repeat(FEASIBLE_POS[None, :], len(nd_objs), axis=0)
        arch.update(positions, nd_objs, np.zeros(len(nd_objs)))

        self.assertEqual(len(arch), 100)
        self.assertEqual(arch.pruned_count, len(nd_objs) - 100)
        arch.validate()

        # Verify global minima and maxima of all non-constant objectives were preserved
        for m in range(3):
            self.assertAlmostEqual(
                float(arch.objectives[:, m].min()), float(nd_objs[:, m].min()), places=12
            )
            self.assertAlmostEqual(
                float(arch.objectives[:, m].max()), float(nd_objs[:, m].max()), places=12
            )

    def test_leader_fallback_and_small_archive_tournaments(self) -> None:
        arch = ExternalArchive(capacity=100, rng=99)
        bad_pos = np.tile([0.5, 0.5], 6)
        less_bad_pos = FEASIBLE_EXAMPLE_NEAR = FEASIBLE_POS.copy()
        FEASIBLE_EXAMPLE_NEAR[2:4] = FEASIBLE_EXAMPLE_NEAR[0:2] + np.array([0.05, 0.0])  # violation 0.03

        pop = np.vstack([bad_pos, FEASIBLE_EXAMPLE_NEAR])
        viols = np.array([1.20, 0.03])

        # 1. Empty archive (size 0): returns least-violation candidate
        leader_1 = arch.select_leader(population=pop, violations=viols)
        np.testing.assert_array_equal(leader_1, FEASIBLE_EXAMPLE_NEAR)
        leaders_3 = arch.select_leaders(3, population=pop, violations=viols, distinct=True)
        self.assertEqual(leaders_3.shape, (3, 12))
        for row in leaders_3:
            np.testing.assert_array_equal(row, FEASIBLE_EXAMPLE_NEAR)

        # 2. Single-point archive (size 1): safely returns that sole point
        arch.update(FEASIBLE_POS, np.array([0.4, 0.2, 0.25]), np.array([0.0]))
        self.assertEqual(len(arch), 1)
        np.testing.assert_array_equal(arch.select_leader(), FEASIBLE_POS)
        leaders_single = arch.select_leaders(3, distinct=True)
        self.assertEqual(leaders_single.shape, (3, 12))
        for row in leaders_single:
            np.testing.assert_array_equal(row, FEASIBLE_POS)

        # 3. Two-point archive (size 2 < 3): MOGWO uses replacement safely
        pos_2 = FEASIBLE_POS.copy()
        pos_2[0] += 0.01
        arch.update(pos_2, np.array([0.35, 0.25, 0.25]), np.array([0.0]))
        self.assertEqual(len(arch), 2)
        leaders_two = arch.select_leaders(3, distinct=True)
        self.assertEqual(leaders_two.shape, (3, 12))

        # 4. Three-or-more archive (size >= 3): MOGWO selects 3 distinct leaders
        pos_3 = FEASIBLE_POS.copy()
        pos_3[0] += 0.02
        arch.update(pos_3, np.array([0.30, 0.30, 0.25]), np.array([0.0]))
        self.assertEqual(len(arch), 3)
        leaders_three = arch.select_leaders(3, distinct=True)
        self.assertEqual(len(np.unique(leaders_three, axis=0)), 3)


if __name__ == "__main__":
    unittest.main()
