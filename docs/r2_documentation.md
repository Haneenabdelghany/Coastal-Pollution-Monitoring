# Role R2 Technical Documentation, Visualization Guide & Team Handoff

**Course:** Swarm Intelligence  
**Team:** S2–03 | **Dataset Seed:** `2611` | **Normalized Simulation Units (CPU Only)**  
**Role R2 Owner:** Khaled Tahawy Mohamed Metwally — Student ID `231003483`  
**Collaborating Team Roles:**
- **R1:** Haneen Magdy Ata El-Ghany (`231000549`) — Foundation, seed-`2611` dataset, 3 objective functions, data visualizations & MOPSO
- **R2:** Khaled Tahawy Mohamed Metwally (`231003483`) — MOGWO, feasibility & constraint violation, feasibility-first Pareto dominance, crowding distance, capacity-100 shared external archive, MOPSO & Random Search interface integration
- **R3:** Ziyad Yasser Atef Azzaz (`231002972`) — Uniform Random Search baseline, Rastrigin sanity check, 15-run comparative protocol, Hypervolume, decision & demand-stress analysis

---

## 1. Architecture & Repository Layout for R2

All R2 reusable logic is implemented as a clean, typed Python package under `src/coastal_monitoring/` and demonstrated end-to-end in `Coastal_Pollution_Monitoring_R2.ipynb`. All R2 outputs are prefixed with `r2_` so Haneen's committed R1 files (`Coastal_Pollution_Monitoring_R1.ipynb`, `data/r1_instance.npz`, `docs/r1_*.md`, `results/csv/r1_*.csv`, `results/figures/r1_*.png`) remain 100% untouched.

```text
Coastal-Pollution-Monitoring/
├── Coastal_Pollution_Monitoring_R2.ipynb        # Self-contained executable R2 notebook
├── src/
│   └── coastal_monitoring/
│       ├── __init__.py                          # Public package exports
│       ├── constraints.py                       # Map bounds, clipping, separation, clearance & V(z)
│       ├── pareto.py                            # Minimization dominance, feasibility-first & crowding
│       ├── archive.py                           # Capacity-100 shared archive, pruning & leader fallback
│       ├── shared_interfaces.py                 # Seed-2611 bridge, EvaluationLedger, MOPSO & RS adapters
│       └── mogwo.py                             # Multi-Objective Grey Wolf Optimizer (30 wolves, 99 updates)
├── tests/
│   ├── test_r2_constraints.py                   # Boundary, separation, clearance & tolerance tests
│   ├── test_r2_pareto_and_archive.py            # Dominance, crowding, duplicates, pruning & fallback tests
│   └── test_r2_mogwo_and_interfaces.py          # MOGWO budget/schedule + MOPSO & Random Search parity tests
├── docs/
│   ├── r2_documentation.md                      # This architecture, math, visual & handoff reference
│   ├── r2_discussion.md                         # Khaled's 5-minute oral defense & live-demo guide
│   └── r2_results.md                            # Auto-generated numerical execution & validation report
└── results/
    ├── csv/r2_*.csv                             # 10 verified R2 numerical tables
    └── figures/r2_*.png                         # 8 verified R2 visualizations
```

---

## 2. Mathematical Specification of R2 Modules

### 2.1 Constraints & Feasibility (`src/coastal_monitoring/constraints.py`)

Each candidate $z = (x_1, y_1, \dots, x_6, y_6) \in [0, 1]^{12}$ represents six monitoring stations $s_i = (x_i, y_i) \in [0, 1]^2$:

1. **Map boundaries:** $0 \le x_i \le 1,\; 0 \le y_i \le 1$. After each velocity or wolf update, `clip_positions(z, 0.0, 1.0)` projects coordinates onto $[0, 1]^{12}$. Clipping enforces map bounds only; it does **not** repair station collisions or exclusion-zone intrusions.
2. **Pairwise station separation ($15$ pairs):** $\|s_i - s_j\|_2 \ge 0.08$ for all $1 \le i < j \le 6$.
3. **Forbidden-zone clearance ($12$ station-zone pairs):** $\|s_i - e_k\|_2 \ge 0.09$ for $e_1 = (0.25, 0.75)$ and $e_2 = (0.75, 0.25)$.
4. **Total constraint violation:** For any in-bounds candidate,
   $$V(z) = \sum_{1 \le i < j \le 6} \max\!\big(0,\; 0.08 - \|s_i - s_j\|_2\big) + \sum_{i=1}^{6}\sum_{k=1}^{2} \max\!\big(0,\; 0.09 - \|s_i - e_k\|_2\big).$$
   For unclipped raw test vectors passed directly to `evaluate_constraints`, coordinate out-of-box deficits $\sum (\max(0, -z) + \max(0, z - 1))$ are also added and `in_bounds` is required to be `True`.
5. **Exact feasibility criterion:** A candidate is feasible iff `in_bounds` holds and $V(z) \le 10^{-9}$.

### 2.2 Feasibility-First Comparison, Pareto Dominance & Crowding Distance (`src/coastal_monitoring/pareto.py`)

All three objectives $[f_1, f_2, f_3]$ (worst-hour unmet demand, mean interpolated exposure risk, normalized depot distance) are **minimized** without scalarization:

- **Pareto dominance (`pareto_dominates`):** Feasible candidate $A$ dominates feasible candidate $B$ iff $\forall m \in \{1, 2, 3\}: f_m(A) \le f_m(B)$ and $\exists m: f_m(A) < f_m(B)$.
- **Feasibility-first ordering (`feasibility_dominates` / `feasibility_first_compare`):**
  1. Any feasible candidate ($V \le 10^{-9}$) strictly outranks any infeasible candidate ($V > 10^{-9}$).
  2. Between two infeasible candidates, strictly lower violation ($V(A) < V(B)$) wins.
  3. Between two feasible candidates, Pareto dominance decides.
  4. Mutually non-dominated feasible candidates (or equal-violation infeasible candidates) return `0`; `should_replace_personal_best` breaks such ties uniformly at random using the optimizer's seeded `np.random.Generator`.
- **Crowding distance (`crowding_distance`):** For each objective $m \in \{1, 2, 3\}$:
  1. Sort archive members stably by $f_m$.
  2. Compute range $\Delta_m = f_m^{\max} - f_m^{\min}$. If $\Delta_m = 0$, skip objective $m$.
  3. Assign $+\infty$ to both boundary points ($f_m^{\min}$ and $f_m^{\max}$) so extreme objective achievements are never discarded during pruning.
  4. Add $(f_m^{(k+1)} - f_m^{(k-1)}) / \Delta_m$ to each interior member $k \in \{1, \dots, |\mathcal{A}|-2\}$.

### 2.3 Shared External Pareto Archive & Leader Selection (`src/coastal_monitoring/archive.py`)

`ExternalArchive(capacity=100, rng=...)` enforces identical admission, pruning, and guidance contracts across MOPSO, MOGWO, and Random Search:

- **Paired storage:** Decision vectors `(k, 12)`, objective vectors `(k, 3)`, and violations `(k,)` remain aligned on every insertion, eviction, and deletion.
- **Feasible-only admission:** Infeasible candidates ($V > 10^{-9}$ or out-of-map) are rejected immediately and counted in `infeasible_rejected`.
- **Duplicate & dominance filtering:** Exact objective duplicates (`np.all(existing == incoming)`) and dominated newcomers are rejected; existing archive points dominated by a newcomer are evicted.
- **Sequential capacity pruning:** Whenever $|\mathcal{A}| > 100$, crowding distances are recomputed from scratch and the member with minimum crowding distance is deleted (breaking ties uniformly at random via `self.rng`) iteratively until $|\mathcal{A}| = 100$. Because boundary extremes carry $+\infty$ and at most $2 \times 3 = 6 < 100$ points are boundary extremes, objective extremes are guaranteed to survive pruning.
- **Small-archive & empty-archive leader selection behavior:**
  - **$|\mathcal{A}| = 0$ (empty archive):** `select_leader` and `select_leaders` return the **least-violation candidate** (from the supplied current population `(population, violations)` or from `self.fallback_candidate`, which is tracked strictly *outside* the feasible archive).
  - **$|\mathcal{A}| = 1$ (single feasible point):** Safely returns that sole archive member (repeated 3 times when MOGWO requests 3 leaders) without raising sampling errors.
  - **$1 \le |\mathcal{A}| < 3$ in MOGWO:** Runs 3 binary crowding-distance tournaments **with replacement** across leader slots, as required by Section 7.4.
  - **$|\mathcal{A}| \ge 3$ in MOGWO:** Runs 3 sequential binary crowding-distance tournaments **without replacement** across winners (`distinct=True`), providing three distinct archive leaders $(\alpha, \beta, \delta)$ per wolf.

### 2.4 Multi-Objective Grey Wolf Optimizer (`src/coastal_monitoring/mogwo.py`)

`run_mogwo` implements Section 8.2 with exact official settings:
- **Population & budget:** `30` wolves in $[0, 1]^{12}$, initialized uniformly via `generate_initial_population(seed)` (matching MOPSO's initial population bit-for-bit for each run seed), followed by `99` updates (`30 + 99 × 30 = 3,000` candidate evaluations).
- **Linear encircling schedule:** For update index $k \in \{0, 1, \dots, 98\}$,
  $$a_k = 2\left(1 - \frac{k}{98}\right), \quad a_0 = 2.0,\quad a_{98} = 0.0.$$
- **Wolf position update:** For each wolf $v \in [0, 1]^{12}$ and its three tournament-selected archive leaders $(L_1, L_2, L_3) = (\alpha, \beta, \delta)$, draw independent $r_{1,\ell}, r_{2,\ell} \sim U(0, 1)^{12}$ and compute elementwise:
  $$A_\ell = 2 a_k r_{1,\ell} - a_k, \qquad C_\ell = 2 r_{2,\ell}, \qquad X_\ell = L_\ell - A_\ell \odot |C_\ell \odot L_\ell - v|,$$
  $$v_{\text{new}} = \operatorname{clip}\!\left(\frac{X_1 + X_2 + X_3}{3},\; 0,\; 1\right).$$
  When $|A_\ell| > 1$ (occurring during the first half of the search while $a_k > 1$), wolves can diverge from leaders to explore multimodal basins; once $a_k \le 1$, $|A_\ell| \le 1$ guarantees exploitation around the Pareto archive.

---

## 3. Team Integration & Handoff Guide (for R1 & R3)

Ziyad (`R3`) and Haneen (`R1`) can import all shared optimization utilities directly from `src/coastal_monitoring`:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "src"))

from coastal_monitoring import (
    DEFAULT_CONFIG,
    EvaluationLedger,
    ExternalArchive,
    evaluate_constraints,
    evaluate_objectives,
    generate_initial_population,
    load_coastal_instance,
    run_mogwo,
    run_mopso_shared,
    run_random_search_shared,
)

# 1. Load & verify the immutable seed-2611 dataset (data/r1_instance.npz)
instance = load_coastal_instance()

# 2. Run all three algorithms on any official run seed (0..4) with identical initial positions
seed = 0
init_pop = generate_initial_population(seed)  # shape (30, 12)

mogwo_res = run_mogwo(seed=seed, instance=instance, initial_positions=init_pop)
mopso_res = run_mopso_shared(seed=seed, instance=instance, initial_positions=init_pop)
rand_res  = run_random_search_shared(seed=seed, instance=instance, initial_positions=init_pop)

# 3. Inspect standardized return fields for Phase 3 metrics & plots:
#    - res.evaluations           -> 3000 (exact)
#    - res.feasible_evaluations  -> count of feasible proposals out of 3000
#    - res.feasible_fraction     -> feasible_evaluations / 3000
#    - res.seconds               -> wall-clock runtime in seconds
#    - res.archive.objectives    -> (K, 3) capped feasible Pareto front (capacity 100)
#    - res.archive.positions     -> (K, 12) paired station coordinates
#    - res.cumulative_archive    -> uncapped cumulative non-dominated history (capacity=None)
#    - evaluate_objectives(res.archive.positions, instance, demand_override=D_stressed)
#      -> post-hoc stress-test re-evaluation without moving station coordinates!
```

### RNG Stream Separation Policy
- **Dataset generation:** `np.random.default_rng(2611)` (fixed across the entire project).
- **Initial population (`30 × 12`):** `np.random.default_rng(run_seed)` — identical starting positions for MOPSO, MOGWO, and the first batch of Random Search.
- **Optimizer internals:** `np.random.default_rng([run_seed, stream_tag])` (`101` for MOPSO, `202` for MOGWO, `901` for archive pruning, `903` for uncapped history) so internal random draws never alter initial positions or global `np.random` state.

---

## 4. Guide to R2 Visualizations (`results/figures/r2_*.png`)

| Figure File | What It Visualizes & Key Takeaway |
|---|---|
| `r2_constraint_landscape.png` | **Spatial Constraint Geometry:** (Left) Station-1 violation surface $V(x_1, y_1)$ with stations 2–6 fixed, illustrating the two forbidden disks ($r=0.09$), five pairwise separation rings ($r=0.08$), and green $V \le 10^{-9}$ boundary. (Middle) Stacked histogram of separation vs. exclusion deficits across 1,000 uniform candidates (`52.7%` feasible). (Right) Sensitivity of uniform feasibility rate to separation and clearance thresholds. |
| `r2_archive_pruning_and_fallback.png` | **Archive & Tournament Mechanics:** (Left) Feasibility-first classification separating infeasible, feasible-dominated, and feasible non-dominated points. (Middle) Controlled pruning of 140 non-dominated points to capacity 100, confirming all extreme stars ($+\infty$) are preserved while crowded interior points (`x`) are removed. (Right) Empirical selection probabilities over 5,000 binary crowding tournaments confirming bias toward sparse front regions. |
| `r2_mogwo_dynamics.png` | **MOGWO Hunting & Schedule:** (Left) Linear $a_k$ decay from `2` to `0` over 99 updates alongside theoretical vs. observed exploration rate $P(|A| > 1)$ vanishing at step ~50 ($a=1$). (Middle) Station-1 geometric encircling diagram showing a wolf moving toward the centroid of proposals $X_1, X_2, X_3$ around $(\alpha, \beta, \delta)$. (Right) Archive size growth and wolf coordinate standard deviation across 3,000 evaluations. |
| `r2_mogwo_pareto_archive.png` | **Seed-0 MOGWO Pareto Front:** Pairwise 2-D projections ($f_1$–$f_2$, $f_1$–$f_3$, $f_2$–$f_3$) of MOGWO's Seed-0 feasible archive, marker-sized by crowding distance with `Min f1`, `Min f2`, and `Min f3` extremes annotated. |
| `r2_mogwo_station_deployments.png` | **Physical Six-Station Layouts:** Three coastal risk maps displaying MOGWO's Seed-0 station placements for `Min f1` (spread across high-demand clusters), `Min f2` (tucked into low-risk raster valleys), and `Min f3` (clustered near the central depot `(0.5, 0.5)` while respecting the $r=0.04$ half-separation rings). |
| `r2_mogwo_reproducibility.png` | **MOGWO Seeds 0–4 Variability:** Best-feasible $f_1$ convergence curves, archive cardinalities & feasible proposal percentages, and archived objective spans `[min, max]` across independent optimizer seeds `0–4`. |
| `r2_shared_interface_integration.png` | **Cross-Role Interface Verification:** (Left) Exact $y = x$ parity confirming R2's shared utilities reproduce Haneen's committed R1 MOPSO archive to $< 10^{-12}$. (Middle) 300-evaluation shared `EvaluationLedger` budget accounting across MOGWO, MOPSO, and Random Search. (Right) Valid non-dominated smoke-test fronts produced through the single shared `ExternalArchive`. |
| `r2_live_discussion_demos.png` | **Oral Defense Live Modifications:** (Left) Crowding tournament vs. uniform leader selection share across the Seed-0 MOGWO archive. (Middle & Right) Impact of tightening separation (`0.08 -> 0.12`) and clearance (`0.09 -> 0.14`) on surviving feasible archive members without mutating stored coordinates. |

---

## 5. Reproducible Execution Commands

From the repository root using Python 3.11+:

```powershell
# 1. Run all 18 automated unit and integration tests
python -m unittest discover -s tests -v

# 2. Execute the complete R2 notebook from a clean kernel (regenerating r2_*.csv, r2_*.png, and docs/r2_results.md)
python -m nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=1200 Coastal_Pollution_Monitoring_R2.ipynb
```
