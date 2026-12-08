"""R3 analysis; reuse R1/R2 through local dependency injection only."""
from __future__ import annotations

from dataclasses import dataclass, replace
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import sys
from time import perf_counter
from types import FunctionType, SimpleNamespace

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
import numpy as np
import pandas as pd
from coastal_monitoring.r1_bridge import load_r1_foundation
from coastal_monitoring.archive import ExternalArchive
from coastal_monitoring.constraints import evaluate_constraints
from coastal_monitoring.shared_interfaces import EvaluationLedger, r2_constraint_status_for_r1
from coastal_monitoring.mogwo import run_mogwo

METHODS = ('MOPSO', 'MOGWO', 'Random Search')
SEEDS = (0, 1, 2, 3, 4)
CHECKPOINTS = np.arange(300, 3001, 300)
REFERENCE = np.array([1.1, 1.1, 1.1])


def streams(seed):
    """Common initialization; three independent internal child streams."""
    children = np.random.SeedSequence([int(seed), 2611]).spawn(4)
    initial = np.random.default_rng(children[0]).uniform(0, 1, (30, 12))
    return initial, dict(zip(METHODS, children[1:]))


class InitialGenerator:
    """Serve an explicit initial batch once; delegate every internal RNG call."""
    def __init__(self, initial, internal):
        self.initial = initial.copy()
        self.internal = np.random.default_rng(internal)
        self.initial_calls = 0

    def uniform(self, low=0, high=1, size=None):
        if self.initial_calls == 0:
            if (low, high, size) != (0, 1, (30, 12)):
                raise RuntimeError('Optimizer initialization contract changed.')
            self.initial_calls += 1
            return self.initial.copy()
        return self.internal.uniform(low, high, size)

    def __getattr__(self, name):
        return getattr(self.internal, name)


class NumpyFacade:
    def __init__(self, generator, expected_seed):
        self.generator = generator
        self.calls = 0
        self.random = SimpleNamespace(default_rng=self.default_rng)
        self.expected_seed = expected_seed

    def default_rng(self, seed):
        assert seed == self.expected_seed and self.calls == 0
        self.calls += 1
        return self.generator

    def __getattr__(self, name):
        return getattr(np, name)


@dataclass
class ObservedRun:
    method: str
    seed: int
    budget: int
    seconds: float
    result: object
    positions: np.ndarray
    values: np.ndarray
    violations: np.ndarray
    feasible: np.ndarray
    batch_ends: np.ndarray
    initialization_sha256: str


def observe_run(method, seed, budget=3000, paired=True):
    """Invoke unchanged optimizer code in isolated globals; log actual score calls.

    paired=False retains original RNG behavior for equivalence tests. No existing
    module global, NumPy object or source file is patched.
    """
    r1 = load_r1_foundation()
    records = []

    class RecordingLedger(EvaluationLedger):
        def score(self, population):
            values, violation, viable = super().score(population)
            records.append((population.copy(), values.copy(), violation.copy(), viable.copy(), self.used))
            return values, violation, viable

    initial, internal = streams(seed)
    rng = InitialGenerator(initial, internal[method]) if paired else None
    facade = NumpyFacade(rng, seed) if paired else np
    clock = perf_counter()
    if method == 'MOPSO':
        local = r1.namespace_with(ParticleFront=ExternalArchive,
                                 constraint_status=r2_constraint_status_for_r1,
                                 EvaluationLedger=RecordingLedger)
        local.__dict__['np'] = facade
        result = local.optimize_particles(seed, budget)
    elif method == 'MOGWO':
        namespace = dict(run_mogwo.__globals__, np=facade, EvaluationLedger=RecordingLedger)
        local = FunctionType(run_mogwo.__code__, namespace, run_mogwo.__name__, run_mogwo.__defaults__)
        local.__kwdefaults__ = run_mogwo.__kwdefaults__
        result = local(seed, budget, r1)
    elif method == 'Random Search':
        generator = np.random.default_rng(internal[method] if paired else seed)
        # Separate candidate and archive streams; uniform draws are unaffected by pruning.
        archive_rng = np.random.default_rng(np.random.SeedSequence([seed, 2611, 100]))
        ledger, front = RecordingLedger(budget, r1), ExternalArchive(100, archive_rng)
        while ledger.used < budget:
            population = generator.uniform(0, 1, (30, 12))
            values, _, viable = ledger.score(population)
            front.admit(population, values, viable)
        result = SimpleNamespace(front=front, evaluations=ledger.used,
                                 feasible_evaluations=ledger.feasible)
    else:
        raise ValueError(method)
    seconds = perf_counter() - clock
    positions, values, violations, feasible = [np.concatenate([row[k] for row in records]) for k in range(4)]
    ends = np.array([row[4] for row in records])
    assert len(positions) == result.evaluations == budget
    assert feasible.sum() == result.feasible_evaluations
    np.testing.assert_array_equal(ends, np.arange(30, budget + 1, 30))
    if method != 'Random Search' and paired:
        assert facade.calls == rng.initial_calls == 1
        np.testing.assert_array_equal(positions[:30], initial)
    result.front.validate(r1.objective_values)
    return ObservedRun(method, seed, budget, seconds, result, positions, values,
                       violations, feasible, ends, hashlib.sha256(positions[:30].tobytes()).hexdigest())


def hypervolume(values, reference=REFERENCE):
    """Exact 3-D minimization box-union volume via x sweep and yz skyline area."""
    values = np.asarray(values, dtype=float).reshape(-1, 3)
    reference = np.asarray(reference, dtype=float)
    if reference.shape != (3,) or not np.isfinite(values).all() or not np.isfinite(reference).all():
        raise ValueError('Finite 3-D points and reference required.')
    points = values[(values < reference).all(axis=1)]
    if not len(points):
        return 0.0
    points = points[np.argsort(points[:, 0], kind='stable')]
    volume = 0.0
    for i, point in enumerate(points):
        right = points[i + 1, 0] if i + 1 < len(points) else reference[0]
        width = right - point[0]
        if width == 0:
            continue
        yz = points[:i + 1, 1:]
        yz = yz[np.argsort(yz[:, 0], kind='stable')]
        heights = reference[2] - np.minimum.accumulate(yz[:, 1])
        area = np.dot(np.diff(np.r_[yz[:, 0], reference[1]]), heights)
        volume += width * area
    return float(volume)


def historical_hv(run, checkpoints=CHECKPOINTS):
    """Replay actual evaluated batches to a separate unlimited shared archive."""
    checkpoints = np.asarray(checkpoints)
    if not ((checkpoints > 0) & (checkpoints <= run.budget) & (checkpoints % 30 == 0)).all():
        raise ValueError('Checkpoints must be observed batch endpoints within budget.')
    history = ExternalArchive(None, np.random.default_rng(987))
    rows = []
    for end in run.batch_ends:
        start = end - 30
        history.update(run.positions[start:end], run.values[start:end],
                       run.violations[start:end], run.feasible[start:end])
        if end in checkpoints:
            rows.append(dict(method=run.method, seed=run.seed, evaluations=int(end),
                             historical_nd_size=len(history), historical_hv=hypervolume(history.values)))
    table = pd.DataFrame(rows)
    assert len(table) == len(checkpoints)
    assert (np.diff(table.historical_hv) >= -1e-12).all()
    return table


def rastrigin(points):
    points = np.asarray(points)
    return 20 + np.square(points).sum(axis=-1) - 10 * np.cos(2 * np.pi * points).sum(axis=-1)


def rastrigin_pso(seed=2611, budget=1500):
    """2-D PSO, 30 initial +49 updates; declared assumptions w=.7,c1=c2=1.5,vmax=1."""
    if budget < 30 or budget % 30:
        raise ValueError('Budget must be a positive multiple of 30.')
    rng = np.random.default_rng(seed)
    x = rng.uniform(-5.12, 5.12, (30, 2))
    v = np.zeros_like(x)
    p = x.copy()
    score = rastrigin(x)
    used = 30
    best = p[np.argmin(score)].copy()
    history = [(used, float(score.min()))]
    for _ in range(budget // 30 - 1):
        v = .7 * v + 1.5 * rng.random(x.shape) * (p - x) + 1.5 * rng.random(x.shape) * (best - x)
        v = np.clip(v, -1., 1.)
        x = np.clip(x + v, -5.12, 5.12)
        f = rastrigin(x)
        used += len(x)
        wins = f < score
        p[wins], score[wins] = x[wins], f[wins]
        best = p[np.argmin(score)].copy()
        history.append((used, float(score.min())))
    return dict(seed=seed, evaluations=used, best_position=best.tolist(), best_value=float(score.min()),
                inertia=.7, cognitive=1.5, social=1.5, speed_limit=1., initial_velocity='zero',
                history=history)


def choose(values, feasible=None, risk_cap=.35):
    values = np.asarray(values)
    ok = np.ones(len(values), dtype=bool) if feasible is None else np.asarray(feasible)
    eligible = np.flatnonzero(ok & (values[:, 1] <= risk_cap))
    fallback = not len(eligible)
    if fallback:
        eligible = np.flatnonzero(ok)
        if not len(eligible):
            raise ValueError('No feasible decision candidates.')
        order = np.lexsort((eligible, values[eligible, 2], values[eligible, 0], values[eligible, 1]))
    else:
        order = np.lexsort((eligible, values[eligible, 2], values[eligible, 0]))
    return int(eligible[order[0]]), fallback


def stressed_data(data):
    demand = data.demand.copy()
    demand[8:12, 0:10] *= 1.5
    demand.flags.writeable = False
    return replace(data, demand=demand)


def decision_analysis(positions, values, provenance):
    r1 = load_r1_foundation()
    positions = np.asarray(positions)
    before = positions.copy()
    report = evaluate_constraints(positions)
    stressed = r1.objective_values(positions, stressed_data(r1.coast))
    np.testing.assert_array_equal(stressed[:, 1:], values[:, 1:])
    original_index, original_fallback = choose(values, report.is_feasible)
    stress_index, stress_fallback = choose(stressed, report.is_feasible)

    def record(index, fallback, objectives):
        return dict(pool_index=index, **provenance[index], risk_cap=.35, fallback=fallback,
                    stations=positions[index].reshape(6, 2).tolist(),
                    objectives=objectives[index].tolist(), total_violation=float(report.total_violation[index]),
                    feasible=bool(report.is_feasible[index]), in_bounds=bool(report.in_bounds[index]),
                    minimum_station_separation=float(report.min_pair_distance[index]),
                    minimum_exclusion_center_distance=float(report.min_zone_distance[index]),
                    minimum_exclusion_boundary_clearance=float(report.min_zone_distance[index] - .09))
    np.testing.assert_array_equal(positions, before)
    return dict(pool_rule='Every final feasible archive member, all 15 runs, no pooling for per-run metrics; duplicates retained with provenance.',
                pool_size=len(positions), original=record(original_index, original_fallback, values),
                stressed=record(stress_index, stress_fallback, stressed), selection_changed=original_index != stress_index,
                original_member_under_stress=stressed[original_index].tolist(),
                stressed_member_under_original=values[stress_index].tolist()), stressed


def summarize(table):
    rows = []
    for method, group in table.groupby('method', sort=False):
        for metric in ('archive_size', 'final_hv', 'feasible_fraction', 'seconds'):
            q1, median, q3 = np.quantile(group[metric], [.25, .5, .75], method='linear')
            rows.append(dict(method=method, metric=metric, median=median, q1=q1, q3=q3, iqr=q3-q1))
    return pd.DataFrame(rows)


def verify_preservation(destination=None):
    baseline = json.loads((ROOT / 'R3/preservation_baseline.json').read_text())
    missing, changed = [], []
    for name, digest in baseline['files'].items():
        path = ROOT / name
        if not path.is_file():
            missing.append(name)
        elif hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            changed.append(name)
    result = dict(checked=len(baseline['files']), changed=changed, missing=missing,
                  passed=not (missing or changed))
    if destination:
        Path(destination).write_text(json.dumps(result, indent=2) + '\n')
    assert result['passed'], result
    return result


def run_experiments(output, seeds=SEEDS, budget=3000, official=True):
    output = Path(output)
    # New directory per execution: no accidental overwriting of prior evidence.
    output.mkdir(parents=True, exist_ok=False)
    if official and (tuple(seeds) != SEEDS or budget != 3000):
        raise ValueError('Official protocol requires exactly seeds 0..4 and budget 3000.')
    config = dict(protocol='official' if official else 'development', seeds=list(seeds), budget=budget,
                  population=30, updates=budget//30-1, archive_capacity=100,
                  reference=REFERENCE.tolist(), checkpoints=CHECKPOINTS[CHECKPOINTS <= budget].tolist(),
                  initialization='SeedSequence([seed,2611]).spawn(4)[0]',
                  internal_streams=dict(zip(METHODS, ['child 1', 'child 2', 'child 3'])),
                  runtime_scope='wall time includes loader and observer copying; excludes validation/HV/postprocessing',
                  quartiles='NumPy method=linear; Hyndman-Fan type 7; IQR=Q3-Q1',
                  python=sys.version, platform=platform.platform(), numpy=np.__version__, pandas=pd.__version__)
    (output / 'configuration.json').write_text(json.dumps(config, indent=2) + '\n')
    versions = {}
    for package in ['numpy','scipy','pandas','matplotlib','nbformat','nbclient','ipykernel','reportlab','pypdf','PyMuPDF','Pillow']:
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            versions[package] = 'not installed in this interpreter'
    (output / 'dependency_versions.json').write_text(json.dumps(versions, indent=2)+'\n')
    summaries, curves, pool_x, pool_f, provenance = [], [], [], [], []
    completed = []
    (output / 'failures.json').write_text('[]\n')
    for seed in seeds:
        paired_initial = None
        for method in METHODS:
            slug = method.lower().replace(' ', '_') + f'_seed{seed}'
            try:
                run = observe_run(method, seed, budget)
                if method != 'Random Search':
                    if paired_initial is None:
                        paired_initial = run.positions[:30].copy()
                    np.testing.assert_array_equal(run.positions[:30], paired_initial)
                front = run.result.front
                np.savez_compressed(output / f'{slug}_records.npz', positions=run.positions, objectives=run.values,
                                    violation=run.violations, feasible=run.feasible, batch_ends=run.batch_ends,
                                    archive_positions=front.locations, archive_objectives=front.values,
                                    archive_violations=front.violations)
                archive_table = pd.DataFrame(np.column_stack((front.locations, front.values)),
                                             columns=[f'z{i}' for i in range(12)] + ['f1','f2','f3'])
                archive_table.to_csv(output / f'{slug}_archive.csv', index_label='archive_index')
                summary = dict(method=method, seed=seed, evaluations=budget, objective_calls=len(run.batch_ends),
                               feasible_evaluations=int(run.feasible.sum()), infeasible_evaluations=int((~run.feasible).sum()),
                               feasible_fraction=float(run.feasible.mean()), archive_size=len(front),
                               final_hv=hypervolume(front.values), seconds=run.seconds,
                               initialization_sha256=run.initialization_sha256)
                summaries.append(summary)
                curves.append(historical_hv(run, CHECKPOINTS[CHECKPOINTS <= budget]))
                pool_x.append(front.locations.copy())
                pool_f.append(front.values.copy())
                provenance.extend(dict(method=method, seed=seed, archive_index=i) for i in range(len(front)))
                completed.append(dict(method=method, seed=seed))
                pd.DataFrame(summaries).to_csv(output / 'run_summary.csv', index=False)
                (output / 'completion.json').write_text(json.dumps(dict(completed=completed), indent=2)+'\n')
                print(f'{method} seed {seed}: {budget} evaluations, {len(front)} archived, HV={summary["final_hv"]:.6f}', flush=True)
            except Exception as exc:
                failures = json.loads((output / 'failures.json').read_text())
                failures.append(dict(method=method, seed=seed, error=repr(exc)))
                (output / 'failures.json').write_text(json.dumps(failures, indent=2)+'\n')
                raise
    runs = pd.DataFrame(summaries)
    assert len(runs) == len(seeds)*3
    summarize(runs).to_csv(output / 'metric_summary.csv', index=False)
    pd.concat(curves, ignore_index=True).to_csv(output / 'convergence.csv', index=False)
    positions, values = np.concatenate(pool_x), np.concatenate(pool_f)
    decisions, stress = decision_analysis(positions, values, provenance)
    (output / 'selection.json').write_text(json.dumps(decisions, indent=2)+'\n')
    np.savez_compressed(output / 'decision_pool.npz', positions=positions, objectives=values, stressed_objectives=stress)
    pd.DataFrame(provenance).to_csv(output / 'decision_pool_provenance.csv', index_label='pool_index')
    (output / 'rastrigin.json').write_text(json.dumps(rastrigin_pso(), indent=2)+'\n')
    verify_preservation(output / 'preservation.json')
    return runs


def validate_outputs(output, official=True):
    """Reopen persisted evidence and reconstruct metric/history/decision contracts."""
    output = Path(output)
    table = pd.read_csv(output / 'run_summary.csv')
    history = pd.read_csv(output / 'convergence.csv')
    if official:
        assert len(table) == 15 and set(table.seed) == set(SEEDS)
        assert (table.evaluations == 3000).all() and (table.objective_calls == 100).all()
    for row in table.itertuples():
        slug = row.method.lower().replace(' ', '_') + f'_seed{row.seed}'
        with np.load(output / f'{slug}_records.npz', allow_pickle=False) as saved:
            assert len(saved['positions']) == row.evaluations
            assert saved['feasible'].sum() == row.feasible_evaluations
            assert np.isclose(saved['feasible'].mean(), row.feasible_fraction)
            assert len(saved['archive_objectives']) == row.archive_size <= 100
            assert np.isclose(hypervolume(saved['archive_objectives']), row.final_hv)
            curve = history[(history.method == row.method) & (history.seed == row.seed)]
            np.testing.assert_array_equal(curve.evaluations, CHECKPOINTS[CHECKPOINTS <= row.evaluations])
            assert (np.diff(curve.historical_hv) >= -1e-12).all()
            assert curve.historical_hv.iloc[-1] + 1e-12 >= row.final_hv
            replay = ObservedRun(row.method, row.seed, row.evaluations, row.seconds, None,
                                 saved['positions'], saved['objectives'], saved['violation'],
                                 saved['feasible'], saved['batch_ends'], row.initialization_sha256)
            reconstructed = historical_hv(replay, CHECKPOINTS[CHECKPOINTS <= row.evaluations])
            np.testing.assert_allclose(reconstructed.historical_hv, curve.historical_hv, rtol=0, atol=1e-12)
            np.testing.assert_array_equal(reconstructed.historical_nd_size, curve.historical_nd_size)
            archive_csv = pd.read_csv(output / f'{slug}_archive.csv')
            np.testing.assert_allclose(archive_csv[[f'z{i}' for i in range(12)]], saved['archive_positions'], rtol=0, atol=1e-15)
            np.testing.assert_allclose(archive_csv[['f1','f2','f3']], saved['archive_objectives'], rtol=0, atol=1e-15)
            np.testing.assert_allclose(load_r1_foundation().objective_values(saved['archive_positions']), saved['archive_objectives'], rtol=0, atol=1e-12)
        assert len(archive_csv) == row.archive_size
    for seed, group in table[table.method != 'Random Search'].groupby('seed'):
        assert group.initialization_sha256.nunique() == 1
    with np.load(output / 'decision_pool.npz', allow_pickle=False) as pool:
        original = load_r1_foundation().objective_values(pool['positions'])
        stressed = load_r1_foundation().objective_values(pool['positions'], stressed_data(load_r1_foundation().coast))
        np.testing.assert_allclose(original, pool['objectives'], rtol=0, atol=1e-12)
        np.testing.assert_array_equal(stressed, pool['stressed_objectives'])
    assert json.loads((output / 'failures.json').read_text()) == []
    verify_preservation()
    return dict(runs=len(table), evaluations=int(table.evaluations.sum()), result_files_reopened=True)
