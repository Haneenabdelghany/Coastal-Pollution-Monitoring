"""MOGWO and shared-interface tests: R2 on top of R1's foundation and MOPSO."""

from __future__ import annotations

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

import tests  # noqa: F401  (puts src/ on the path)
from coastal_monitoring import (
    EvaluationLedger, ExternalArchive, a_schedule, load_r1_foundation, run_mogwo,
    run_r1_mopso_with_shared_archive,
)


class TestR1Foundation(unittest.TestCase):
    def test_missing_instance_explains_how_to_restore_it(self) -> None:
        with TemporaryDirectory() as directory:
            missing = Path(directory) / "missing-instance.npz"
            with self.assertRaises(FileNotFoundError) as error:
                load_r1_foundation(data_path=missing)
            self.assertIn("Restore the committed data/r1_instance.npz", str(error.exception))
            self.assertIn("Coastal_Pollution_Monitoring_Integrated.ipynb", str(error.exception))
            self.assertFalse(missing.exists())

    def test_saved_instance_matches_r1_generator(self) -> None:
        r1 = load_r1_foundation()
        r1.verify()
        self.assertEqual(r1.coast.seed, 2611)

    def test_objectives_are_r1s_function(self) -> None:
        r1 = load_r1_foundation()
        ledger = EvaluationLedger(30, r1)
        batch = np.random.default_rng(1).uniform(size=(30, 12))
        values, _, _ = ledger.score(batch)
        np.testing.assert_array_equal(values, r1.objective_values(batch))


class TestLedger(unittest.TestCase):
    def test_counts_infeasible_and_guards_budget(self) -> None:
        ledger = EvaluationLedger(30)
        collocated = np.tile([0.5, 0.5], (30, 6))
        _, _, viable = ledger.score(collocated)
        self.assertEqual((ledger.used, ledger.feasible, viable.any()), (30, 0, False))
        with self.assertRaises(RuntimeError):
            ledger.score(collocated[:1])
        with self.assertRaises(ValueError):
            EvaluationLedger(45)


class TestMOGWO(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.r1 = load_r1_foundation()
        cls.result = run_mogwo(0)

    def test_a_schedule(self) -> None:
        values = np.array([a_schedule(k, 99) for k in range(99)])
        self.assertEqual((values[0], values[-1]), (2.0, 0.0))
        np.testing.assert_allclose(np.diff(values), -2 / 98, atol=1e-12)

    def test_exact_budget_and_progress(self) -> None:
        self.assertEqual(self.result.evaluations, 3000)
        self.assertEqual(len(self.result.progress), 100)
        self.assertEqual(self.result.progress.evaluations.iloc[0], 30)
        self.assertTrue(np.isnan(self.result.progress.a.iloc[0]))
        np.testing.assert_array_equal(self.result.progress.a.iloc[1:], self.result.a_values)
        best = self.result.progress[["best_f1", "best_f2", "best_f3"]].to_numpy()
        self.assertTrue((np.diff(best, axis=0) <= 1e-12).all())

    def test_archive_passes_r1_and_r2_checks(self) -> None:
        self.assertGreater(len(self.result.front), 0)
        self.r1.check_front(self.result.front)
        self.result.front.validate(self.r1.objective_values)

    def test_same_start_as_r1_mopso_and_deterministic(self) -> None:
        np.testing.assert_array_equal(self.result.initial_positions,
                                      np.random.default_rng(0).uniform(0, 1, (30, 12)))
        again = run_mogwo(0, budget=300)
        once = run_mogwo(0, budget=300)
        np.testing.assert_array_equal(again.front.values, once.front.values)
        np.testing.assert_array_equal(again.final_positions, once.final_positions)


class TestSharedInterfaces(unittest.TestCase):
    def test_r1_mopso_on_r2_archive_is_identical_to_r1(self) -> None:
        r1 = load_r1_foundation()
        original = r1.optimize_particles(0)
        shared = run_r1_mopso_with_shared_archive(0)
        self.assertIsInstance(shared.front, ExternalArchive)
        self.assertEqual((shared.evaluations, shared.feasible_evaluations),
                         (original.evaluations, original.feasible_evaluations))
        np.testing.assert_array_equal(shared.front.values, original.front.values)
        np.testing.assert_array_equal(shared.front.locations, original.front.locations)
        np.testing.assert_array_equal(shared.velocity, original.velocity)

    def test_uniform_sampling_probe_through_shared_interface(self) -> None:
        """Interface check only (budget + archive contract); the Random Search baseline is R3's."""
        r1 = load_r1_foundation()
        generator = np.random.default_rng(0)
        ledger = EvaluationLedger(300, r1)
        archive = ExternalArchive(100, generator)
        while ledger.used < ledger.budget:
            batch = generator.uniform(0, 1, (30, 12))
            values, _, viable = ledger.score(batch)
            archive.admit(batch, values, viable)
        self.assertEqual(ledger.used, 300)
        r1.check_front(archive)
        archive.validate(r1.objective_values)


if __name__ == "__main__":
    unittest.main()
