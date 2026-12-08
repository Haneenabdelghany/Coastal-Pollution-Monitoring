# R3 implementation plan

Baseline: `069ce4b6524a03c5446338ac251fd17fe740c640`, clean checkout, 67 existing files.
SHA-256 inventory: `R3/preservation_baseline.json`. Only new R3 files will be written.

## Sources and structure

The integrated notebook is the canonical R1 executable source. R2 modules live in
`src/coastal_monitoring`; saved data are in `data/r1_instance.npz`. Existing results,
figures and reviews are in `results`, `docs`, and `reports`. Read README, all Markdown
documentation, relevant notebook definitions and test files. The named master spec,
handoff, agent prompt and original assignment workbook are absent. The user-supplied
mathematical and experimental contract is the available specification; references to
workbook cells in existing reviews are secondary evidence, not an independently
verified rubric.
The original supplied text is preserved in new file `R3/REQUEST_CONTRACT.txt`.

## Existing interfaces

| Owner | Interface | Contract / source |
|---|---|---|
| R1 | `load_r1_foundation()` through R2 bridge | AST-loads definitions only; no notebook experiments or output writes |
| R1 | `CoastalData` | points (30,2), demand (24,30), axis (40,), raster (40,40), depot (2,), excluded (2,2), seed 2611 |
| R1 | `objective_values(vectors, data=COAST)` | (n,12) to (n,3), all minimization; notebook cell 11 (zero-based 10), ID r1-08 |
| R1 | `optimize_particles(seed, budget=3000)` | 30 initialization + 99 updates; cell 24 (zero-based 23), ID r1-14; settings cell 3 |
| R2 | `EvaluationLedger(budget, foundation=None, batch=30).score(population)` | values (n,3), V (n,), feasible (n,); counts every candidate |
| R2 | `evaluate_constraints(vectors, ...)` | diagnostic report incl. bounds, V, separation and center distance |
| R2 | `ExternalArchive(capacity=100, generator=None)` | paired locations (k,12), values (k,3), feasible, unique, ND, crowding prune |
| R2 | `admit(locations, values, viable)` | recomputes constraints and validates flags |
| R2 | `guide(...)`, `select_leaders(..., n_leaders=3)` | seeded crowding tournaments, least-violation fallback |
| R2 | `run_mogwo(seed, budget=3000, foundation=None)` | 30 wolves, a=2 to 0 over 99 updates; result includes initial positions |

R1 bridge already solves notebook-only definition loading and identifies named
definitions in source order. Reuse it; do not copy objectives or optimizers.

## Integration and validity

R3 will use a subclass of R2's ledger to call `super().score` and retain copies of
every evaluated population, returned objectives, violation and feasibility. A
private R1 namespace and a shallow clone of the MOGWO function's globals inject
this observer; original code objects and global modules remain untouched. No
algorithm source is copied. Historical HV is computed after timing from a separate
unbounded R2 archive; the optimizer always uses capacity 100.

Neither optimizer accepts initial positions. A local NumPy facade supplies a
generator whose first `uniform(0,1,(30,12))` returns a pre-generated initialization.
All subsequent calls delegate to a separate seeded generator. The adapter asserts
the first call signature and single use. SeedSequence([seed,2611]) creates a shared
initialization child and distinct MOPSO, MOGWO and Random Search internal children.
This is explicit RNG dependency injection, not a change to update equations,
constraints, objectives, leaders or archive rules. Verify with compatibility mode
(original RNG, observer only) against uninstrumented methods, and verify exactly
equal observed initial populations in paired mode. Paired-mode results intentionally
differ from old seed-study artifacts because their RNG streams were coupled.

Existing constraints include a boundary penalty in V; the supplied contract defines
V from separation and exclusion and checks bounds separately. All evaluated
optimization candidates are bounded, so these coincide for this experiment.
Document the out-of-bounds semantic difference rather than repairing R2.
Existing progress records lack full history; the read-only score observer supplies
actual observations. Wall-clock runtime includes observer copy overhead equally for
all methods and excludes postprocessing/HV. No runtime superiority claim is justified.

## Implementation / verification sequence

1. Record preservation hashes and inspect sources/specification availability.
2. Add R3 integration, Random Search, exact 3-D HV, Rastrigin PSO, decision/stress,
   serialization, plotting and reproducibility configuration.
3. Test budgets, observer equivalence, paired starts/stream independence, formulas,
   interpolation, archive rules, HV hand examples, history, decisions and stress.
4. Run 300-evaluation smoke runs in `R3/development` before official runs.
5. Run all 15 actual runs, 3000 evaluations each, seeds 0..4. Save full ledgers,
   capacity-limited archives, checkpoints and separate per-run metrics.
6. Pool the final feasible archive members with method/seed/index provenance only
   for decision analysis. Preserve every member and re-evaluate this exact pool
   under D[8:12,0:10]*=1.5. Never re-optimize during stress.
7. Create an executed, clean-kernel R3 notebook, figures, <=5-page report, setup
   instructions and evidence-based final audit. Reopen outputs and check preservation.

Quartiles: NumPy linear interpolation (Hyndman-Fan type 7); IQR=Q3-Q1.
Final HV uses each capacity-100 final archive, reference (1.1,1.1,1.1).
Convergence uses cumulative feasible ND history at 300,600,...,3000, without pruning.
