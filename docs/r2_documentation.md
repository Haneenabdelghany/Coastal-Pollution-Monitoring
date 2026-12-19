# R2 Technical Documentation - MOGWO and Shared Optimization

Team S2-03 | dataset seed 2611 | R2: Khaled Tahawy Mohamed Metwally (231003483)

## 1. How R2 builds on R1

| Responsibility | Owner | Where R2 gets it |
|---|---|---|
| Seed-2611 data (30 points, 24x30 demand, 40x40 raster, depot, forbidden centers) | R1 | `data/r1_instance.npz`, checked against R1's `create_coastal_data` and `data_digest` |
| Objectives f1, f2, f3 | R1 | R1's `objective_values`, unchanged |
| MOPSO | R1 | R1's `optimize_particles`, unchanged |
| Feasibility checks and violation V | **R2** | `constraints.py` |
| Feasibility-first dominance, crowding distance | **R2** | `pareto.py` |
| Shared archive (capacity 100), leader selection, fallback | **R2** | `archive.py` |
| Shared evaluation ledger, MOPSO / Random Search integration | **R2** | `shared_interfaces.py` |
| MOGWO | **R2** | `mogwo.py` |
| Random Search baseline, Rastrigin, 15-run study, Hypervolume, decision/stress | R3 | not implemented by R2 |

`src/coastal_monitoring/r1_bridge.py` reads `Coastal_Pollution_Monitoring_Integrated.ipynb` with Python's `ast` module and executes only R1's
named definitions (`R1Settings`, `SETTINGS`, `CoastalData`, `create_coastal_data`, `data_digest`,
`coastal_map`, `station_batch`, `objective_values`, `constraint_status`, `strictly_dominates`,
`prefer_candidate`, `sparsity_scores`, `ParticleFront`, `check_front`, `ParticleResult`,
`EvaluationLedger`, `optimize_particles`) in a private module. No R1 cell is run and no R1 file is
written. If R1 renames one of these, the bridge stops with a clear error instead of silently diverging.

The integrated notebook checks that R2's core and seed-study cells preserve the R1 files. It refreshes the
hash snapshot after R1's separate reproducibility study, so that study's intentional output updates are not
mistaken for R2 modifications.

## 2. Constraints (`constraints.py`)

For six stations $s_i$ and forbidden centers $e_1=(0.25,0.75)$, $e_2=(0.75,0.25)$:

$$V(z)=\sum_{i<k}\max(0,0.08-\|s_i-s_k\|)+\sum_{i,h}\max(0,0.09-\|s_i-e_h\|)+\sum\big[\max(0,-z)+\max(0,z-1)\big]$$

$z$ is feasible iff it lies in $[0,1]^{12}$ and $V(z)\le10^{-9}$. Optimizers clip to the map before scoring,
so the map term is zero for their candidates; clipping repairs nothing else. The terms are summed in R1's
order, so `constraint_status` equals R1's `constraint_status` bit for bit (tested on 20,000 random candidates).

## 3. Dominance and crowding (`pareto.py`)

* Feasible beats infeasible; two infeasible candidates compare by smaller V; two feasible ones by Pareto
  dominance (no worse everywhere, strictly better somewhere). Incomparable personal-best ties use a seeded coin.
  Tested against R1's `prefer_candidate`.
* Crowding distance: per objective with non-zero range, extremes get +inf, interior members add
  $(f_{k+1}-f_{k-1})/\text{range}$; zero-range objectives are skipped. Equal to R1's `sparsity_scores`.

## 4. Shared archive (`archive.py`)

`ExternalArchive(capacity=100, generator)`:

* admits only feasible candidates; `admit()` recomputes the violation and refuses feasibility flags that
  disagree with R2's check (no placeholder violations are stored);
* rejects newcomers that an archived point weakly dominates (this includes exact duplicates) and evicts
  members a newcomer dominates;
* above capacity, removes the smallest crowding distance one point at a time (seeded tie-break), so the
  +inf extremes survive;
* `guide()` gives one leader (MOPSO) and `select_leaders()` three (MOGWO alpha, beta, delta) via two-candidate
  crowding tournaments, distinct when the archive holds at least three points;
* empty archive: the leader is the least-violation member of the current population;
* `validate(objective_function)` checks feasibility, stored violations, uniqueness, mutual non-dominance and
  recomputes every stored objective vector from its stored position.

It keeps R1's `ParticleFront` interface and random-draw order, which is what lets R1's MOPSO use it unchanged.

## 5. Shared interface (`shared_interfaces.py`)

* `EvaluationLedger(budget)`: `values, violation, viable = ledger.score(population)` (R1's contract). Values
  come from R1's `objective_values`; every candidate, feasible or not, is counted; overruns raise.
* `run_r1_mopso_with_shared_archive(seed)`: runs R1's own `optimize_particles` with `ParticleFront` and
  `constraint_status` replaced by R2's archive and constraints. The result is identical to R1's run
  (archive, coordinates, velocities, personal bests).
* Random Search (R3) uses the same two pieces:

```python
from coastal_monitoring import EvaluationLedger, ExternalArchive
generator = np.random.default_rng(seed)
ledger, archive = EvaluationLedger(3000), ExternalArchive(100, generator)
while ledger.used < ledger.budget:
    batch = generator.uniform(0, 1, (30, 12))
    values, violation, viable = ledger.score(batch)
    archive.admit(batch, values, viable)
```

## 6. MOGWO (`mogwo.py`)

`run_mogwo(seed)` has the same structure as R1's `optimize_particles`. It uses one generator
`default_rng(seed)`, whose first draw is the initial population, so it starts from the same 30 positions as
R1's MOPSO for that seed. The shared ledger and archive are used, and progress columns follow R1's order.
For update $k=0..98$, $a_k=2(1-k/98)$. Each wolf gets leaders $L_1,L_2,L_3$; with elementwise
$r_1,r_2\sim U(0,1)^{12}$:

$$A=2ar_1-a,\quad C=2r_2,\quad X_\ell=L_\ell-A\odot|C\odot L_\ell-v|,\quad v\leftarrow\operatorname{clip}\big((X_1+X_2+X_3)/3,0,1\big)$$

That is 30 + 99 x 30 = 3,000 evaluations. Generation 0 has no update, so its `a`, `exploring_share` and
`mean_abs_A` are recorded as missing (NaN).

## 7. Running

```powershell
python -m unittest discover -s tests -t . -v
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_Integrated.ipynb
```

The R2 sections write `results/csv/r2_*.csv` (10 tables), `results/figures/r2_*.png` (8 figures) and
`docs/r2_results.md`. A full integrated-notebook run also refreshes R1 tables, figures and `docs/r1_results.md`.
It overwrites the baseline CSV paths after taking working-tree snapshots; use a disposable copy to preserve
existing evidence. The committed R1/R2 baseline procedure is defined by the repository test suite and preservation JSON files.
