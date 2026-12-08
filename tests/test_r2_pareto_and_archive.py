"""R2 dominance, crowding distance and shared archive tests."""

from __future__ import annotations

import unittest

import numpy as np

import tests  # noqa: F401  (puts src/ on the path)
from coastal_monitoring import (
    ExternalArchive, constraint_status, crowding_distance, dominates,
    feasibility_first_compare, load_r1_foundation, non_dominated_mask, should_replace_memory,
)

EXAMPLE = np.array([[0.15, 0.18], [0.45, 0.15], [0.85, 0.12],
                    [0.13, 0.88], [0.53, 0.81], [0.91, 0.84]]).ravel()


def feasible_layouts(count: int, seed: int = 3) -> np.ndarray:
    """Distinct, genuinely feasible placements (station 1 moved inside a safe box)."""
    rng = np.random.default_rng(seed)
    layouts = np.repeat(EXAMPLE[None], count, axis=0)
    layouts[:, 0] = 0.15 + rng.uniform(-0.02, 0.02, count)
    layouts[:, 1] = 0.30 + rng.uniform(-0.02, 0.02, count)
    assert constraint_status(layouts)[1].all()
    return layouts


class TestDominance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.r1 = load_r1_foundation()

    def test_dominance(self) -> None:
        self.assertTrue(dominates([0.1, 0.2, 0.3], [0.1, 0.3, 0.4]))
        self.assertFalse(dominates([0.1, 0.2, 0.3], [0.1, 0.2, 0.3]))
        self.assertFalse(dominates([0.1, 0.5, 0.3], [0.2, 0.4, 0.3]))

    def test_feasibility_first_matches_r1_prefer_candidate(self) -> None:
        rng = np.random.default_rng(4)
        for _ in range(2000):
            fa, fb = rng.uniform(size=3), rng.uniform(size=3)
            va, vb = rng.choice([0.0, 0.0, 0.01, 0.02]), rng.choice([0.0, 0.01, 0.03])
            mine = feasibility_first_compare(fa, va, fb, vb)
            self.assertEqual(mine > 0, self.r1.prefer_candidate(fa, va, fb, vb))
            self.assertEqual(mine < 0, self.r1.prefer_candidate(fb, vb, fa, va))

    def test_memory_tie_is_seeded_coin(self) -> None:
        draws = [should_replace_memory([0.2, 0.5, 0.3], 0, [0.5, 0.2, 0.3], 0,
                                       np.random.default_rng(s)) for s in range(40)]
        self.assertTrue(any(draws) and not all(draws))

    def test_crowding_matches_r1_and_handles_zero_range(self) -> None:
        values = np.random.default_rng(5).uniform(size=(50, 3))
        np.testing.assert_array_equal(crowding_distance(values), self.r1.sparsity_scores(values))
        np.testing.assert_array_equal(crowding_distance(np.ones((4, 3))), np.zeros(4))
        cd = crowding_distance(np.array([[0, 0.5, 2], [0.5, 0.5, 1], [1, 0.5, 0]], float))
        self.assertTrue(np.isinf(cd[[0, 2]]).all() and np.isclose(cd[1], 2.0))

    def test_non_dominated_mask(self) -> None:
        np.testing.assert_array_equal(
            non_dominated_mask(np.array([[0, 1, 0], [1, 0, 0], [1, 1, 0]], float)),
            [True, True, False])


class TestArchive(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.r1 = load_r1_foundation()

    def make(self, layouts: np.ndarray, seed: int = 0) -> ExternalArchive:
        archive = ExternalArchive(100, np.random.default_rng(seed))
        values = self.r1.objective_values(layouts)
        archive.admit(layouts, values, constraint_status(layouts)[1])
        return archive

    def test_duplicates_and_infeasible_rejected(self) -> None:
        collocated = np.tile([0.5, 0.5], 6)[None]
        layouts = np.vstack([np.repeat(EXAMPLE[None], 4, axis=0), collocated])
        archive = self.make(layouts)
        self.assertEqual(len(archive), 1)
        self.assertEqual(archive.rejected_dominated_or_duplicate, 3)
        self.assertEqual(archive.rejected_infeasible, 1)
        archive.validate(self.r1.objective_values)
        self.r1.check_front(archive)

    def test_admit_refuses_wrong_feasibility_flags(self) -> None:
        archive = ExternalArchive(100, np.random.default_rng(0))
        collocated = np.tile([0.5, 0.5], 6)[None]
        with self.assertRaises(ValueError):
            archive.admit(collocated, self.r1.objective_values(collocated), np.array([True]))

    def test_pruning_to_capacity_keeps_extremes_and_matches_r1(self) -> None:
        values = np.column_stack((np.linspace(0, 1, 115), np.linspace(1, 0, 115), np.zeros(115)))
        positions = np.repeat(EXAMPLE[None], 115, axis=0)
        ours = ExternalArchive(100, np.random.default_rng(33))
        ours.update(positions, values, np.zeros(115))
        theirs = self.r1.ParticleFront(100, np.random.default_rng(33))
        theirs.admit(positions, values, np.ones(115, dtype=bool))
        self.assertEqual(len(ours), 100)
        self.assertEqual(ours.pruned, 15)
        np.testing.assert_array_equal(ours.values, theirs.values)
        self.assertTrue((ours.values[:, 0] == 0).any() and (ours.values[:, 0] == 1).any())

    def test_validate_detects_mismatched_objectives(self) -> None:
        archive = self.make(feasible_layouts(5))
        archive.values = archive.values + 0.01  # corrupt the pairing
        with self.assertRaises(AssertionError):
            archive.validate(self.r1.objective_values)

    def test_empty_archive_fallback_is_least_violation(self) -> None:
        archive = ExternalArchive(100, np.random.default_rng(1))
        population = np.vstack([np.tile([0.5, 0.5], 6), EXAMPLE])
        violation = np.array([1.2, 0.025])
        np.testing.assert_array_equal(archive.guide(population, violation), EXAMPLE)
        leaders = archive.select_leaders(population, violation, 3)
        np.testing.assert_array_equal(leaders, np.repeat(EXAMPLE[None], 3, axis=0))

    def test_leaders_distinct_when_possible_and_safe_when_small(self) -> None:
        archive = ExternalArchive(100, np.random.default_rng(2))
        layouts = feasible_layouts(6)
        values = np.column_stack((np.linspace(0, 1, 6), np.linspace(1, 0, 6), np.zeros(6)))
        archive.update(layouts, values, np.zeros(6))
        for _ in range(200):
            self.assertEqual(len(np.unique(archive.select_leaders(layouts, np.zeros(6)), axis=0)), 3)
        small = ExternalArchive(100, np.random.default_rng(2))
        small.update(layouts[:2], values[:2], np.zeros(2))
        self.assertEqual(small.select_leaders(layouts, np.zeros(6)).shape, (3, 12))

    def test_guide_draws_like_r1_particle_front(self) -> None:
        layouts = feasible_layouts(20)
        values = self.r1.objective_values(layouts)
        for size in (1, 2, 7):
            ours = ExternalArchive(100, np.random.default_rng(9))
            theirs = self.r1.ParticleFront(100, np.random.default_rng(9))
            ours.update(layouts[:size], values[:size], np.zeros(size))
            theirs.admit(layouts[:size], values[:size], np.ones(size, dtype=bool))
            for _ in range(50):
                np.testing.assert_array_equal(ours.guide(layouts, np.zeros(20)),
                                              theirs.guide(layouts, np.zeros(20)))


if __name__ == "__main__":
    unittest.main()
