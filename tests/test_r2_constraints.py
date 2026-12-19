"""R2 feasibility and constraint-violation tests, checked against R1's own function."""

from __future__ import annotations

import unittest

import numpy as np

import tests  # noqa: F401  (puts src/ on the path)
from coastal_monitoring import (
    clip_to_map, constraint_status, evaluate_constraints, load_r1_foundation,
)

EXAMPLE = np.array([[0.15, 0.18], [0.45, 0.15], [0.85, 0.12],
                    [0.13, 0.88], [0.53, 0.81], [0.91, 0.84]]).ravel()


def feasible(vector: np.ndarray) -> bool:
    return bool(constraint_status(vector[None])[1][0])


class TestConstraints(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.r1 = load_r1_foundation()

    def test_constants_match_r1_settings(self) -> None:
        from coastal_monitoring import FEASIBILITY_TOL, FORBIDDEN_CENTERS, MIN_CLEARANCE, MIN_SEPARATION
        s = self.r1.settings
        self.assertEqual((MIN_SEPARATION, MIN_CLEARANCE, FEASIBILITY_TOL),
                         (s.separation, s.clearance, s.feasible_tolerance))
        np.testing.assert_array_equal(FORBIDDEN_CENTERS, self.r1.coast.excluded)

    def test_bitwise_equal_to_r1_constraint_status(self) -> None:
        batch = np.random.default_rng(11).uniform(-0.05, 1.05, (5000, 12))
        mine, theirs = constraint_status(batch), self.r1.constraint_status(batch)
        np.testing.assert_array_equal(mine[0], theirs[0])
        np.testing.assert_array_equal(mine[1], theirs[1])

    def test_collocated_stations(self) -> None:
        report = evaluate_constraints(np.tile([0.5, 0.5], 6)[None])
        self.assertAlmostEqual(report.separation_violation[0], 15 * 0.08, places=12)
        self.assertEqual(report.exclusion_violation[0], 0.0)
        self.assertFalse(report.is_feasible[0])

    def test_exact_separation_and_clearance_thresholds(self) -> None:
        edge = np.array([[0, 0], [0.08, 0], [0.5, 0], [1, 0], [0, 1], [1, 1]], float).ravel()
        self.assertTrue(feasible(edge))
        edge[2] = 0.079
        self.assertFalse(feasible(edge))
        zone = EXAMPLE.copy()
        zone[:2] = [0.25 + 0.09, 0.75]
        self.assertTrue(feasible(zone))
        zone[0] -= 0.001
        self.assertFalse(feasible(zone))

    def test_tolerance_and_map_bounds(self) -> None:
        within = np.array([[0, 0], [0.08 - 5e-10, 0], [0.5, 0], [1, 0], [0, 1], [1, 1]]).ravel()
        self.assertTrue(feasible(within))
        outside = EXAMPLE.copy()
        outside[0] = -1e-10
        self.assertFalse(feasible(outside))

    def test_clipping_does_not_repair_collisions(self) -> None:
        clipped = clip_to_map(np.array([-0.25, 1.3] * 6)[None])
        self.assertTrue(((clipped >= 0) & (clipped <= 1)).all())
        self.assertFalse(constraint_status(clipped)[1][0])

    def test_rejects_malformed_input(self) -> None:
        for bad in (np.zeros((1, 10)), np.full((1, 12), np.nan)):
            with self.assertRaises(ValueError):
                constraint_status(bad)

    def test_optional_coverage_constraint_uses_existing_data_and_radius(self) -> None:
        batch = np.random.default_rng(17).uniform(0, 1, (100, 12))
        report = evaluate_constraints(
            batch,
            forbidden=self.r1.coast.excluded,
            coverage_points=self.r1.coast.points,
            coverage_demand=self.r1.coast.demand,
            coverage_radius=self.r1.settings.service_width,
            minimum_coverage_fraction=1.0,
        )
        self.assertTrue(((report.coverage_fraction >= 0) & (report.coverage_fraction <= 1)).all())
        self.assertTrue((report.coverage_violation >= 0).all())
        np.testing.assert_allclose(
            report.coverage_violation,
            np.maximum(1.0 - report.coverage_fraction, 0),
            rtol=0,
            atol=1e-12,
        )
        unbounded = evaluate_constraints(
            batch,
            forbidden=self.r1.coast.excluded,
            coverage_points=self.r1.coast.points,
            coverage_demand=self.r1.coast.demand,
            coverage_radius=self.r1.settings.service_width,
        )
        np.testing.assert_array_equal(unbounded.coverage_violation, np.zeros(100))


if __name__ == "__main__":
    unittest.main()
