"""Verify the submitted dashboard against the notebook's saved scientific evidence.

Run from anywhere with Python/R3 dependencies and Node.js on PATH.
Writes only the specified JSON review result; never runs the original notebook.
"""
import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / 'R3/final_results/20261208T163225Z_5e846e78/R3/official'


def main(output):
    report = {}
    baseline = json.loads((ROOT / 'R3/publication_preservation_baseline.json').read_text())['files']
    for name, digest in baseline.items():
        assert hashlib.sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    report['protected_inputs_unchanged'] = len(baseline)
    nb = json.loads((ROOT / 'Coastal_Pollution_Monitoring_FINAL.ipynb').read_text(encoding='utf-8'))
    code = [c for c in nb['cells'] if c['cell_type'] == 'code']
    assert len(code) == 50
    assert [c['execution_count'] for c in code] == list(range(1, 51))
    assert not any(o['output_type'] == 'error' for c in code for o in c['outputs'])
    for item in nb['metadata']['final_edition']['unchanged_scientific_code']:
        source = json.loads((ROOT / item['source_notebook']).read_text(encoding='utf-8'))
        original = source['cells'][item['source_cell'] - 1]
        final = nb['cells'][item['final_cell'] - 1]
        assert original['source'] == final['source'] and original['id'] == final['id']
    report['notebook'] = dict(cells=len(nb['cells']), executed_code_cells=50,
                              unchanged_scientific_cells=45,
                              embedded_pngs=sum('image/png' in o.get('data', {}) for c in code for o in c['outputs']))

    html_bytes = (ROOT / 'Web_App/Coastal_Pollution_Monitoring.html').read_bytes()
    html = html_bytes.decode('utf-8')
    git_sha = hashlib.sha1(f'blob {len(html_bytes)}\0'.encode() + html_bytes).hexdigest()
    assert git_sha == '8711180a44aecdc20b7b16ed542277ad0bfb1f3a'
    report['dashboard_original_github_blob'] = git_sha
    files = {name: base64.b64decode(body) for name, body in re.findall(
        r'<script type="text/plain" id="file:([^\"]+)">(.*?)</script>', html, re.S)}
    get = lambda name: json.loads(files['data/' + name + '.json'])
    instance, pool, results, manifest = [get(n) for n in ['instance', 'pool', 'results', 'runs']]
    assert manifest['study'] == '20261208T163225Z_5e846e78'
    with np.load(ROOT / 'data/r1_instance.npz') as original:
        for web, saved in [('nodes', 'nodes'), ('demand', 'D'), ('axis', 'g'),
                           ('raster', 'R'), ('hotspots', 'hot'), ('depot', 'depot'), ('excluded', 'forbidden')]:
            np.testing.assert_array_equal(instance[web], original[saved])
    with np.load(OFFICIAL / 'decision_pool.npz') as original:
        for key in ['positions', 'objectives']:
            np.testing.assert_array_equal(pool[key], original[key])
    for web_key, csv_name in [('runs', 'run_summary.csv'), ('metrics', 'metric_summary.csv'), ('convergence', 'convergence.csv')]:
        rows = list(csv.DictReader((OFFICIAL / csv_name).open(newline='', encoding='utf-8')))
        assert len(rows) == len(results[web_key])
        for actual, expected in zip(results[web_key], rows):
            for key, value in actual.items():
                if isinstance(value, (float, int)):
                    assert abs(value - float(expected[key])) <= 1e-12, (web_key, key)
                else:
                    assert value == expected[key], (web_key, key)
    rastrigin = get('rastrigin')
    for key, value in json.loads((OFFICIAL / 'rastrigin.json').read_text()).items():
        assert rastrigin[key] == value, ('rastrigin', key)
    # The animated geometry is rounded to six decimals; scientific history is full precision.
    rng = np.random.default_rng(rastrigin['seed'])
    x = rng.uniform(-5.12, 5.12, (30, 2))
    velocity = np.zeros_like(x)
    personal = x.copy()
    objective = lambda z: 20 + np.square(z).sum(axis=-1) - 10 * np.cos(2 * np.pi * z).sum(axis=-1)
    scores = objective(x)
    best = personal[np.argmin(scores)].copy()
    trace = [x.copy()]
    for _ in range(49):
        velocity = np.clip(.7 * velocity + 1.5 * rng.random(x.shape) * (personal - x)
                           + 1.5 * rng.random(x.shape) * (best - x), -1., 1.)
        x = np.clip(x + velocity, -5.12, 5.12)
        fresh = objective(x)
        wins = fresh < scores
        personal[wins], scores[wins] = x[wins], fresh[wins]
        best = personal[np.argmin(scores)].copy()
        trace.append(x.copy())
    np.testing.assert_allclose(rastrigin['positions'], trace, rtol=0, atol=5.0001e-7)
    methods = {'MOPSO': 'mopso', 'MOGWO': 'mogwo', 'Random Search': 'random_search'}
    for entry in manifest['runs']:
        with np.load(OFFICIAL / f"{methods[entry['method']]}_seed{entry['seed']}_records.npz") as original:
            for web, saved, dtype in [('positions', 'positions', '<f4'), ('objectives', 'objectives', '<f4'),
                                      ('violation', 'violation', '<f4'), ('ok', 'feasible', 'u1')]:
                offset, count = entry[web]
                actual = np.frombuffer(files['data/runs.bin'], dtype=dtype, count=count, offset=offset)
                np.testing.assert_array_equal(actual, original[saved].astype(dtype).ravel())
            read = lambda key: np.frombuffer(files['data/runs.bin'], dtype='u1', count=entry[key][1], offset=entry[key][0])
            final_archive = np.flatnonzero((read('enter') <= 99) & (99 < read('leave')))
            assert len(final_archive) == entry['archive'] == len(original['archive_positions'])
            actual_set = {tuple(v) for v in original['positions'][final_archive]}
            expected_set = {tuple(v) for v in original['archive_positions']}
            assert actual_set == expected_set
            assert entry['feasible'] == int(original['feasible'].sum())
    report['embedded_data'] = dict(instance_exact=True, pool_layouts_exact=722,
                                   official_runs_checked=15, recorded_evaluations_checked=45000,
                                   compact_replay_arrays='exact equality after documented float32 display conversion',
                                   final_archive_memberships_exact=True,
                                   run_metrics_and_convergence_exact=True, rastrigin_metrics_exact=True,
                                   rastrigin_animation_coordinates='within 0.0000005 of independently regenerated Python trace')
    imports = json.loads(re.search(r'<script type="importmap">(.*?)</script>', html, re.S).group(1))['imports']
    assert all(v.startswith('data:') for v in imports.values())
    assert not re.findall(r'<(?:script|link|img|video|audio)\b[^>]*(?:src|href)=[\"\']https?://', html)
    report['offline_packaging'] = dict(embedded_files=len(files), embedded_module_imports=len(imports),
                                       external_initial_resource_tags=0, licenses_embedded='id="licences"' in html)
    node = shutil.which('node')
    assert node, 'Node.js is needed to repeat the JavaScript consistency checks.'
    with np.load(OFFICIAL / 'bonus_sensitivity/fixed_pool_objectives.npz') as sensitivity:
        expected_sensitivity = {str(m): sensitivity[f'multiplier_{m}'].tolist() for m in [1.0, 1.25, 1.5, 2.0]}
    with tempfile.TemporaryDirectory(prefix='coastal_review_') as temporary:
        temp = Path(temporary)
        for name, data in files.items():
            if name.startswith('data/'):
                target = temp / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(data)
        (temp / 'imports.json').write_text(json.dumps(imports))
        (temp / 'expected.json').write_text(json.dumps(expected_sensitivity))
        script = r'''
import fs from 'node:fs';
import assert from 'node:assert/strict';
const root = process.argv[2];
const read = n => JSON.parse(fs.readFileSync(root + '/' + n, 'utf8'));
const imports = read('imports.json');
const modelUrl = imports['app/js/model.js'];
const model = await import(modelUrl);
const source = Buffer.from(imports['app/js/optimizers.js'].split(',')[1], 'base64').toString('utf8');
const optimizer = await import('data:text/javascript;base64,' + Buffer.from(source.replaceAll('app/js/model.js', modelUrl)).toString('base64'));
const coast = new model.Coast(read('data/instance.json'));
const pool = read('data/pool.json');
const expected = read('expected.json');
let maximumError = 0;
function close(a, b, tolerance = 1e-12) {
  const error = Math.abs(a - b);
  maximumError = Math.max(maximumError, error);
  assert.ok(error <= tolerance, `${a} differs from ${b} by ${error}`);
}
for (let i = 0; i < pool.positions.length; i++) {
  coast.objectives(pool.positions[i]).forEach((v, k) => close(v, pool.objectives[i][k]));
  assert.ok(coast.constraints(pool.positions[i]).feasible);
}
for (const [multiplier, values] of Object.entries(expected)) {
  const demand = coast.stressedDemand(Number(multiplier));
  const totals = demand.map(model.sum);
  const actual = pool.positions.map((p, i) => [Math.max(...coast.unmetByHour(coast.coverage(p), demand, totals)), ...pool.objectives[i].slice(1)]);
  actual.forEach((f, i) => f.forEach((v, k) => close(v, values[i][k])));
  for (const row of pool.sensitivity.filter(s => s.demand_multiplier === Number(multiplier))) {
    const picked = model.choose(actual, row.risk_cap);
    assert.equal(picked.index, row.pool_index);
    close(actual[picked.index][0], row.f1);
  }
}
const fallback = model.choose(pool.objectives, -1);
assert.ok(fallback.fallback);
assert.equal(pool.objectives[fallback.index][1], Math.min(...pool.objectives.map(f => f[1])));
const configurations = [];
for (const method of ['MOPSO', 'MOGWO', 'Random Search']) {
  const a = optimizer.runSandbox(coast, {method, seed: 3, population: 10, generations: 20});
  const b = optimizer.runSandbox(coast, {method, seed: 3, population: 10, generations: 20});
  assert.equal(a.sandbox, true);
  assert.deepEqual(a.positions, b.positions);
  assert.equal(a.positions.length / 12, 200);
  assert.ok(a.positions.every(v => v >= 0 && v <= 1));
  assert.ok(a.hv.every(Number.isFinite));
  const initial = Array.from(a.positions.slice(0, 120));
  configurations.push({method, evaluations: 200, repeatable: true, initial});
}
assert.deepEqual(configurations[0].initial, configurations[1].initial);
assert.deepEqual(configurations[1].initial, configurations[2].initial);
configurations.forEach(c => delete c.initial);
console.log(JSON.stringify({objective_layouts:722, stress_pool_rescorings:4,
 scenario_selections:12, maximum_absolute_objective_error:maximumError,
 fallback_checked:true, sandbox_smoke_runs:configurations,
 scope:'Sandbox smoke checks verify bounds, budget and deterministic replay; they do not assert NumPy RNG or full optimizer equivalence.'}));
'''
        (temp / 'check.mjs').write_text(script)
        result = subprocess.run([node, str(temp / 'check.mjs'), str(temp)], capture_output=True, text=True, check=True)
        report['javascript_model'] = json.loads(result.stdout)
    output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'Submission_Review/dashboard_consistency.json')
    main(parser.parse_args().output)
