"""Integration tests for MOGWO and shared interfaces with MOPSO (R1) and Random Search (R3)."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest
import numpy as np
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = REPO_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from coastal_monitoring import (
    DEFAULT_CONFIG,
    EvaluationLedger,
    compute_a_parameter,
    evaluate_objectives,
    generate_coastal_instance,
    generate_initial_population,
    instance_digest,
    load_coastal_instance,
    run_mogwo,
    run_mopso_shared,
    run_random_search_shared,
)


class TestR2MOGWOAndSharedInterfaces(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.instance = load_coastal_instance()

    def test_r1_dataset_exact_equivalence(self) -> None:
        regenerated = generate_coastal_instance(2611)
        self.assertEqual(instance_digest(self.instance), instance_digest(regenerated))

    def test_linear_a_schedule_99_updates(self) -> None:
        schedule = [compute_a_parameter(k, total_updates=99) for k in range(99)]
        self.assertEqual(len(schedule), 99)
        self.assertAlmostEqual(schedule[0], 2.0, places=12)
        self.assertAlmostEqual(schedule[-1], 0.0, places=12)
        diffs = np.diff(schedule)
        np.testing.assert_allclose(diffs, np.full(98, -2.0 / 98.0), atol=1e-12)

    def test_evaluation_ledger_counts_infeasible_and_guards_budget(self) -> None:
        ledger = EvaluationLedger(budget=30, instance=self.instance)
        collocated_batch = np.tile([0.5, 0.5], (30, 6))
        batch, report = ledger.evaluate_batch(collocated_batch)
        self.assertEqual(ledger.used, 30)
        self.assertEqual(ledger.feasible_count, 0)
        self.assertFalse(np.any(report.is_feasible))
        self.assertEqual(len(batch), 30)

        with self.assertRaises(RuntimeError):
            ledger.evaluate_batch(collocated_batch)

    def test_mogwo_smoke_and_full_3000_budget_reproducibility(self) -> None:
        smoke_a = run_mogwo(seed=7, instance=self.instance, budget=300)
        smoke_b = run_mogwo(seed=7, instance=self.instance, budget=300)
        self.assertEqual(smoke_a.evaluations, 300)
        smoke_a.archive.validate(forbidden=self.instance.forbidden)
        np.testing.assert_array_equal(smoke_a.archive.positions, smoke_b.archive.positions)
        np.testing.assert_array_equal(smoke_a.archive.objectives, smoke_b.archive.objectives)

        full_run = run_mogwo(seed=0, instance=self.instance, budget=3000)
        self.assertEqual(full_run.evaluations, 3000)
        self.assertEqual(len(full_run.progress), 100)  # 1 init + 99 updates
        self.assertGreater(len(full_run.archive), 0)
        self.assertLessEqual(len(full_run.archive), DEFAULT_CONFIG.archive_capacity)
        full_run.archive.validate(forbidden=self.instance.forbidden)
        np.testing.assert_allclose(
            evaluate_objectives(full_run.archive.positions, self.instance),
            full_run.archive.objectives,
            atol=1e-12,
        )

    def test_shared_interfaces_across_mogwo_mopso_and_random_search(self) -> None:
        for seed in (0, 1):
            expected_init = generate_initial_population(seed)
            res_mogwo = run_mogwo(seed=seed, instance=self.instance, budget=300)
            res_mopso = run_mopso_shared(seed=seed, instance=self.instance, budget=300)
            res_rand = run_random_search_shared(seed=seed, instance=self.instance, budget=300)

            for res in (res_mogwo, res_mopso, res_rand):
                self.assertEqual(res.evaluations, 300)
                self.assertGreaterEqual(res.feasible_evaluations, 0)
                self.assertLessEqual(res.feasible_evaluations, 300)
                np.testing.assert_array_equal(res.initial_positions, expected_init)
                res.archive.validate(forbidden=self.instance.forbidden)

            self.assertLessEqual(
                float(np.abs(res_mopso.metadata["velocity"]).max()),
                DEFAULT_CONFIG.mopso_velocity_limit + 1e-12,
            )

    def test_bitwise_compatibility_with_haneen_r1_mopso_archive(self) -> None:
        r1_archive_csv = REPO_ROOT / "results" / "csv" / "r1_mopso_archive.csv"
        if not r1_archive_csv.is_file():
            self.skipTest("R1 baseline archive CSV not present.")

        r1_df = pd.read_csv(r1_archive_csv)
        compat_run = run_mopso_shared(
            seed=0,
            instance=self.instance,
            budget=3000,
            single_rng_r1_compatible=True,
        )
        self.assertEqual(compat_run.evaluations, 3000)
        self.assertEqual(compat_run.feasible_evaluations, 1063)
        self.assertEqual(len(compat_run.archive), len(r1_df))  # 56 archive points
        np.testing.assert_allclose(
            compat_run.archive.objectives,
            r1_df[["f1", "f2", "f3"]].to_numpy(),
            rtol=0.0,
            atol=1e-12,
        )
        coord_cols = [f"coordinate_{i}" for i in range(12)]
        np.testing.assert_allclose(
            compat_run.archive.positions,
            r1_df[coord_cols].to_numpy(),
            rtol=0.0,
            atol=1e-12,
        )


if __name__ == "__main__":
    unittest.main()
