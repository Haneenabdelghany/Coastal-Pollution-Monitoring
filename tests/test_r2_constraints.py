"""Unit tests for R2 constraint evaluation and feasibility utilities."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest
import numpy as np

SRC_DIR = Path(__file__).resolve().parents[1] / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from coastal_monitoring.constraints import (
    DEFAULT_FORBIDDEN_ZONES,
    clip_positions,
    constraint_status,
    evaluate_constraints,
    is_feasible,
    total_violation,
)


FEASIBLE_EXAMPLE = np.array(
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


class TestR2Constraints(unittest.TestCase):
    def test_feasible_example_has_zero_violation(self) -> None:
        self.assertTrue(is_feasible(FEASIBLE_EXAMPLE))
        self.assertAlmostEqual(float(total_violation(FEASIBLE_EXAMPLE)), 0.0, places=12)
        report = evaluate_constraints(FEASIBLE_EXAMPLE)
        self.assertTrue(bool(report.in_bounds[0]))
        self.assertGreaterEqual(float(report.min_pair_distance[0]), 0.08)
        self.assertGreaterEqual(float(report.min_zone_distance[0]), 0.09)

    def test_collocated_stations_at_depot_match_analytic_15_pairs(self) -> None:
        collocated = np.tile([0.5, 0.5], 6)
        report = evaluate_constraints(collocated)
        # 15 pairs at distance 0 -> 15 * 0.08 = 1.20; depot (0.5, 0.5) is ~0.3535 from forbidden centers
        self.assertAlmostEqual(float(report.separation_violation[0]), 15 * 0.08, places=12)
        self.assertAlmostEqual(float(report.exclusion_violation[0]), 0.0, places=12)
        self.assertFalse(bool(report.is_feasible[0]))

    def test_exact_separation_threshold_and_tolerance(self) -> None:
        edge = np.array(
            [[0.0, 0.0], [0.08, 0.0], [0.5, 0.0], [1.0, 0.0], [0.0, 1.0], [1.0, 1.0]],
            dtype=float,
        ).ravel()
        self.assertTrue(is_feasible(edge))

        # Within 1e-9 numerical tolerance -> still feasible
        within_tol = edge.copy()
        within_tol[2] = 0.08 - 5e-10
        self.assertTrue(is_feasible(within_tol))

        # Exceeding 1e-9 tolerance -> infeasible
        violating = edge.copy()
        violating[2] = 0.08 - 1e-6
        self.assertFalse(is_feasible(violating))
        self.assertAlmostEqual(float(total_violation(violating)), 1e-6, places=11)

    def test_exact_forbidden_clearance_threshold(self) -> None:
        on_boundary = FEASIBLE_EXAMPLE.copy()
        on_boundary[:2] = DEFAULT_FORBIDDEN_ZONES[0] + np.array([0.09, 0.0])
        self.assertTrue(is_feasible(on_boundary))

        intruding = on_boundary.copy()
        intruding[0] -= 0.01
        self.assertFalse(is_feasible(intruding))
        self.assertGreaterEqual(float(total_violation(intruding)), 0.01 - 1e-12)

    def test_boundary_clipping_and_raw_out_of_bounds_rejection(self) -> None:
        outside = FEASIBLE_EXAMPLE.copy()
        outside[0] = -1e-10
        # Even tiny negative coordinate outside [0, 1] is rejected by raw check
        self.assertFalse(is_feasible(outside))

        far_outside = np.array([-0.3, 1.4] * 6, dtype=float)
        clipped = clip_positions(far_outside)
        self.assertTrue(np.all((clipped >= 0.0) & (clipped <= 1.0)))
        # Clipping puts stations onto corners (colliding), proving clipping != collision repair
        self.assertFalse(is_feasible(clipped))

    def test_batch_consistency_and_invalid_inputs(self) -> None:
        batch = np.vstack([FEASIBLE_EXAMPLE, np.tile([0.5, 0.5], 6)])
        viol, feas = constraint_status(batch)
        np.testing.assert_array_equal(feas, np.array([True, False]))
        np.testing.assert_allclose(viol, np.array([0.0, 15 * 0.08]), atol=1e-12)

        with self.assertRaises(ValueError):
            evaluate_constraints(np.zeros(10))
        with self.assertRaises(ValueError):
            evaluate_constraints(np.full(12, np.nan))


if __name__ == "__main__":
    unittest.main()
