"""Independent contracts and integration regression tests; no artifact writes."""
import itertools
import sys
import unittest

sys.dont_write_bytecode = True
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
import r3_core as c
from coastal_monitoring.shared_interfaces import run_r1_mopso_with_shared_archive
from coastal_monitoring.mogwo import run_mogwo
from coastal_monitoring.pareto import dominates, crowding_distance, feasibility_first_compare


class R3Contracts(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.r1 = c.load_r1_foundation()
        cls.random = c.observe_run('Random Search', 0, 3000)

    def test_01_random_budget_and_denominator(self):
        run = self.random
        self.assertEqual(len(run.positions), 3000)
        self.assertEqual(len(run.batch_ends), 100)
        self.assertEqual(run.result.feasible_evaluations, run.feasible.sum())
        self.assertEqual(run.feasible.mean(), run.feasible.sum()/3000)
        self.assertTrue(((run.positions >= 0) & (run.positions <= 1)).all())

    def test_02_ledger_infeasible_and_overrun(self):
        ledger = c.EvaluationLedger(30)
        ledger.score(np.tile([.5,.5], (30,6)))
        self.assertEqual((ledger.used, ledger.feasible), (30,0))
        with self.assertRaises(RuntimeError):
            ledger.score(np.zeros((1,12)))

    def test_03_rastrigin_exact_budget(self):
        result = c.rastrigin_pso()
        self.assertEqual(result['evaluations'], 1500)
        self.assertEqual(len(result['history']), 50)
        self.assertEqual(c.rastrigin(np.array([0.,0.])), 0.)
        self.assertAlmostEqual(c.rastrigin(np.array(result['best_position'])), result['best_value'])
        self.assertTrue((np.diff(np.array(result['history'])[:,1]) <= 0).all())

    def test_04_hv_empty_single_duplicate_dominated(self):
        self.assertEqual(c.hypervolume([]), 0.)
        self.assertAlmostEqual(c.hypervolume([[.1,.2,.3]]), 1.*.9*.8)
        self.assertAlmostEqual(c.hypervolume([[.1,.2,.3],[.1,.2,.3],[.5,.5,.5]]), .72)

    def test_05_hv_two_overlapping_boxes(self):
        # Unit reference: boxes .8*.6*.4 and .6*.8*.4; overlap .6*.6*.4.
        self.assertAlmostEqual(c.hypervolume([[.2,.4,.6],[.4,.2,.6]], [1,1,1]), .24)

    def test_06_hv_independent_inclusion_exclusion(self):
        rng = np.random.default_rng(67)
        for _ in range(8):
            points = rng.uniform(0,1,(5,3))
            expected = 0.
            for count in range(1,6):
                for subset in itertools.combinations(points, count):
                    expected += (-1)**(count+1)*np.prod(c.REFERENCE-np.max(subset,axis=0))
            self.assertAlmostEqual(c.hypervolume(points), expected, places=13)

    def test_07_hv_reference_filter_and_invalid(self):
        self.assertEqual(c.hypervolume([[1.2,.1,.1],[.1,1.1,.1]]), 0.)
        with self.assertRaises(ValueError):
            c.hypervolume([[np.nan,0,0]])

    def test_08_risk_cap_and_tie(self):
        values = np.array([[.1,.36,.1],[.2,.3,.4],[.2,.35,.2],[.4,.1,.1]])
        self.assertEqual(c.choose(values), (2,False))
        self.assertEqual(c.choose(values,[True,True,False,True]), (1,False))

    def test_09_risk_fallback_and_empty(self):
        self.assertEqual(c.choose([[.1,.5,.1],[.2,.4,.2]]), (1,True))
        with self.assertRaises(ValueError):
            c.choose([[.1,.5,.1]], [False])

    def test_10_exact_stress_slice(self):
        original = self.r1.coast.demand.copy()
        stress = c.stressed_data(self.r1.coast)
        expected = original.copy()
        expected[8:12,0:10] *= 1.5
        np.testing.assert_array_equal(stress.demand, expected)
        np.testing.assert_array_equal(self.r1.coast.demand, original)
        self.assertEqual(np.count_nonzero(stress.demand != original), 40)

    def test_11_stress_fixed_coordinates(self):
        front = self.random.result.front
        positions = front.locations.copy()
        provenance = [dict(method='Random Search',seed=0,archive_index=i) for i in range(len(front))]
        selection, stress = c.decision_analysis(positions,front.values,provenance)
        np.testing.assert_array_equal(positions,front.locations)
        np.testing.assert_array_equal(stress[:,1:],front.values[:,1:])
        self.assertTrue(selection['original']['feasible'])

    def test_12_history_checkpoints_and_unpruned(self):
        table = c.historical_hv(self.random)
        np.testing.assert_array_equal(table.evaluations,c.CHECKPOINTS)
        self.assertTrue((np.diff(table.historical_hv) >= -1e-12).all())
        self.assertGreaterEqual(table.historical_hv.iloc[-1]+1e-12,c.hypervolume(self.random.result.front.values))
        with self.assertRaises(ValueError):
            c.historical_hv(self.random,[301])

    def test_13_paired_initialization_and_independent_rng(self):
        for seed in (0,1):
            a=c.observe_run('MOPSO',seed,300)
            b=c.observe_run('MOGWO',seed,300)
            np.testing.assert_array_equal(a.positions[:30],b.positions[:30])
            initial, children=c.streams(seed)
            self.assertEqual(len(set(tuple(s.spawn_key) for s in children.values())),3)
            np.testing.assert_array_equal(a.positions[:30],initial)

    def test_14_observer_mopso_equivalence(self):
        original=run_r1_mopso_with_shared_archive(1,300)
        observed=c.observe_run('MOPSO',1,300,paired=False)
        np.testing.assert_array_equal(original.front.values,observed.result.front.values)
        np.testing.assert_array_equal(original.front.locations,observed.result.front.locations)
        np.testing.assert_array_equal(original.velocity,observed.result.velocity)

    def test_15_observer_mogwo_equivalence(self):
        original=run_mogwo(1,300)
        observed=c.observe_run('MOGWO',1,300,paired=False)
        np.testing.assert_array_equal(original.front.values,observed.result.front.values)
        np.testing.assert_array_equal(original.final_positions,observed.result.final_positions)

    def test_16_rng_adapter_contract_and_globals_unchanged(self):
        original_np=run_mogwo.__globals__['np']
        a=c.observe_run('MOGWO',2,300)
        b=c.observe_run('MOGWO',2,300)
        np.testing.assert_array_equal(a.positions,b.positions)
        self.assertIs(run_mogwo.__globals__['np'],original_np)
        bad=c.InitialGenerator(np.zeros((30,12)),8)
        with self.assertRaises(RuntimeError):
            bad.uniform(0,1,(1,12))

    def test_17_independent_objective_contract(self):
        data=self.r1.coast
        positions=np.random.default_rng(44).uniform(0,1,(7,12))
        stations=positions.reshape(-1,6,2)
        d=np.linalg.norm(stations[:,:,None,:]-data.points,axis=-1).min(axis=1)
        hourly=((1-np.exp(-d**2/(2*.12**2)))[:,None,:]*data.demand).sum(axis=2)/data.demand.sum(axis=1)
        actual=self.r1.objective_values(positions)
        np.testing.assert_allclose(actual[:,0],hourly.max(axis=1),rtol=0,atol=1e-14)
        self.assertGreater(np.max(abs(actual[:,0]-hourly.mean(axis=1))),1e-3)
        expected=np.linalg.norm(stations-data.depot,axis=2).sum(axis=1)/(6*np.sqrt(2))
        np.testing.assert_array_equal(actual[:,2],expected)

    def test_18_bilinear_ij_axes(self):
        # At one interior point, independently reconstruct its four raster weights.
        data=self.r1.coast
        x,y=.213,.617
        i,j=np.searchsorted(data.axis,[x,y])-1
        u=(x-data.axis[i])/(data.axis[i+1]-data.axis[i])
        v=(y-data.axis[j])/(data.axis[j+1]-data.axis[j])
        expected=((1-u)*(1-v)*data.raster[i,j]+u*(1-v)*data.raster[i+1,j]
                  +(1-u)*v*data.raster[i,j+1]+u*v*data.raster[i+1,j+1])
        self.assertAlmostEqual(self.r1.objective_values(np.tile([x,y],(1,6)))[0,1],expected,places=14)

    def test_19_constraints_in_bounds_contract(self):
        x=np.random.default_rng(98).uniform(0,1,(25,12))
        s=x.reshape(-1,6,2)
        violation=np.zeros(len(x))
        for i,j in itertools.combinations(range(6),2):
            violation+=np.maximum(0,.08-np.linalg.norm(s[:,i]-s[:,j],axis=1))
        violation+=np.maximum(0,.09-np.linalg.norm(s[:,:,None,:]-self.r1.coast.excluded,axis=3)).sum(axis=(1,2))
        report=c.evaluate_constraints(x)
        np.testing.assert_array_equal(report.total_violation,violation)
        np.testing.assert_array_equal(report.is_feasible,violation<=1e-9)

    def test_20_document_boundary_semantics(self):
        x=np.array([[.1,.1,.3,.1,.5,.1,.7,.1,.9,.1,1.1,.5]])
        report=c.evaluate_constraints(x)
        self.assertAlmostEqual(report.total_violation[0],.1)
        self.assertFalse(report.is_feasible[0])

    def test_21_shared_archive_invariants_extremes_and_fallback(self):
        x=self.random.positions[self.random.feasible][:120]
        # Synthetic, mutually nondominated vectors isolate pruning/extreme behavior.
        t=np.linspace(.1,.9,len(x))
        f=np.column_stack((t,1-t,np.full(len(x),.5)))
        a=c.ExternalArchive(10,np.random.default_rng(0))
        a.update(x,f,np.zeros(len(x)))
        self.assertEqual(len(a),10)
        self.assertIn(f[0,0],a.values[:,0]); self.assertIn(f[-1,0],a.values[:,0])
        a.update(x[:1],f[:1],np.zeros(1))
        a.validate()
        empty=c.ExternalArchive(100,np.random.default_rng(0))
        np.testing.assert_array_equal(empty.guide(x[:3],np.array([3,1,2])),x[1])

    def test_22_feasibility_pareto_crowding(self):
        self.assertEqual(feasibility_first_compare([1,1,1],0,[0,0,0],.1),1)
        self.assertEqual(feasibility_first_compare([1,1,1],.2,[0,0,0],.1),-1)
        self.assertFalse(dominates([1,1,1],[1,1,1]))
        distance=crowding_distance([[0,1,.5],[.5,.5,.5],[1,0,.5]])
        self.assertTrue(np.isinf(distance[[0,2]]).all())
        self.assertEqual(distance[1],2.)

    def test_23_quartile_convention(self):
        table=c.pd.DataFrame([dict(method='x',archive_size=v,final_hv=v,feasible_fraction=v,seconds=v) for v in [0,1,2,3,8]])
        summary=c.summarize(table)
        self.assertTrue((summary['median']==2).all())
        self.assertTrue((summary['iqr']==2).all())

    def test_24_preservation(self):
        self.assertEqual(c.verify_preservation()['checked'],67)


if __name__=='__main__':
    unittest.main(verbosity=2)
