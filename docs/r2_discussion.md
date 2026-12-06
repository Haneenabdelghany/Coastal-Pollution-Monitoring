# R2 Individual Discussion & Live Demonstration Guide

**Student:** Khaled Tahawy Mohamed Metwally — Student ID `231003483`  
**Team:** S2–03 | **Role:** R2 — MOGWO & Shared Optimization | **Dataset Seed:** `2611`

---

## 1. Five-Minute Individual Discussion Plan

### Minutes 0–2: Equation & Algorithm Walkthrough (MOGWO + Feasibility-First Archive)
1. **Constraint Violation & Feasibility (`constraints.py`):**
   - Each wolf $v \in [0, 1]^{12}$ encodes six 2-D stations $s_1, \dots, s_6$. After clipping coordinates into $[0, 1]$, total violation sums pairwise inter-station deficits below `0.08` (15 pairs) plus exclusion-zone deficits below `0.09` around $(0.25, 0.75)$ and $(0.75, 0.25)$ (12 station-zone pairs).
   - A candidate is feasible iff $V(v) \le 10^{-9}$ and all coordinates lie inside $[0, 1]$. Every evaluated candidate—feasible or infeasible—counts toward the `3,000` budget (`30` initial + `99 × 30` updates).
2. **MOGWO Wolf Update (`mogwo.py`):**
   - Over 99 updates ($k = 0, \dots, 98$), $a_k = 2(1 - k/98)$ decreases linearly from `2` to `0`.
   - Each wolf selects three archive leaders $(\alpha, \beta, \delta)$ using two-candidate crowding-distance tournaments (distinct when $|\mathcal{A}| \ge 3$, with replacement when $1 \le |\mathcal{A}| < 3$, and least-violation wolf fallback when $|\mathcal{A}| = 0$).
   - For each leader $\ell \in \{1, 2, 3\}$, draw independent elementwise uniform vectors $r_{1,\ell}, r_{2,\ell} \sim U(0, 1)^{12}$, compute $A_\ell = 2 a_k r_{1,\ell} - a_k$, $C_\ell = 2 r_{2,\ell}$, and $X_\ell = L_\ell - A_\ell \odot |C_\ell \odot L_\ell - v|$, then update $v \leftarrow \operatorname{clip}((X_1 + X_2 + X_3)/3, 0, 1)$.
   - When $a_k > 1$ (first ~50 updates), $|A_\ell|$ can exceed `1`, pushing wolves outward to explore multimodal basins; when $a_k \le 1$, $|A_\ell| \le 1$ contracts wolves around archive leaders to refine the Pareto front.

### Minutes 2–4: Live Code Modification & Numerical Interpretation
Two ready-to-run live modifications are included in Section 8 of `Coastal_Pollution_Monitoring_R2.ipynb`:
- **Option A (Constraint Modification):** Change `min_separation` from `0.08` to `0.12` (or `min_clearance` from `0.09` to `0.14`) in `evaluate_constraints(R2_MOGWO_SEED0.archive.positions, INSTANCE.forbidden, min_separation=0.12, min_clearance=0.09)`. Point out how `total_violation` rises above `1e-9` for tightly packed low-$f_3$ (near-depot) layouts first, shrinking the feasible set without altering raw objective formulas or stored archive state.
- **Option B (Leader Selection Modification):** Compare `demo_arch.select_leaders(3, distinct=True)` (crowding tournament) against uniform random archive indexing. Show that crowding tournaments direct significantly higher selection share to boundary extremes ($+\infty$) and sparse interior trade-offs, preventing the wolf pack from collapsing onto a single crowded cluster.

### Minute 4–5: R2 Scope & Personal Contribution Explanation
- Summarize R2 ownership honestly: `constraints.py`, `pareto.py`, `archive.py` (`capacity = 100`, duplicate filtering, extreme-preserving crowding pruning, least-violation fallback), `mogwo.py` (`30` wolves, `99` updates), and `shared_interfaces.py` verified against both R1's MOPSO and R3's Random Search baseline. Do not claim authorship of R1's XOF study or R3's 15-run Hypervolume/stress benchmark.

---

## 2. High-Probability Examiner Questions & Model Answers

**Q1 (Team S2–03 Focus Question): Why can a solution with the best coverage (lowest $f_1$) be excluded by the $f_2 \le 0.35$ risk-cap decision test?**  
Maximizing sampling coverage (minimizing worst-hour unmet demand $f_1$) pulls stations directly toward dense sampling-node clusters, even when those clusters overlap high-risk Gaussian hotspots or periodic peaks on the $40 \times 40$ risk raster—pushing average exposure $f_2$ above `0.35`. Because the operating rule filters feasible archive solutions by $f_2 \le 0.35$ *before* minimizing $f_1$, any high-coverage layout with $f_2 > 0.35$ is disqualified in favor of a slightly higher-$f_1$ layout seated in safer raster valleys. Under the $1.5\times$ morning demand stress test (`D[8:12, 0:10] *= 1.5` with fixed coordinates), $f_2$ and $f_3$ stay unchanged for every archived candidate while $f_1$ shifts, which can change which qualifying ($f_2 \le 0.35$) archive member achieves the best stressed $f_1$.

**Q2: Why does coordinate clipping to $[0, 1]$ not guarantee feasibility?**  
Clipping only keeps stations inside the unit square; two clipped stations can still lie closer than `0.08` (for instance, both clipped onto the same boundary) or inside one of the `0.09`-radius forbidden disks around $(0.25, 0.75)$ and $(0.75, 0.25)$. Therefore `evaluate_constraints` must still compute $V(z)$ after clipping.

**Q3: Why must infeasible wolves and particles still be counted in the `3,000`-evaluation budget?**  
Evaluating an infeasible proposal still requires computing its coordinates, constraints, and objective batch in the simulation loop. Ignoring infeasible evaluations would grant an algorithm free extra trials beyond `3,000` and distort the feasible-evaluation fraction denominator.

**Q4: How does feasibility-first comparison differ from a penalty-weighted sum?**  
A penalty weight mixes constraint violation with objective values via an arbitrary tuneable multiplier. Feasibility-first comparison requires zero tuning: any feasible solution ($V \le 10^{-9}$) strictly beats any infeasible one; two infeasible solutions compare solely by smaller $V$; and two feasible solutions compare strictly by 3-objective Pareto dominance without collapsing $[f_1, f_2, f_3]$ into one scalar.

**Q5: How does the archive preserve extreme solutions when pruning beyond capacity 100?**  
For every non-constant objective, `crowding_distance` assigns $+\infty$ to the minimum and maximum sorted archive points. During sequential pruning (`while len > 100`), only the minimum crowding distance is deleted. Since at most $2 \times 3 = 6$ points have $+\infty$ and capacity is `100`, `cd.min()` is always finite and boundary extremes are never removed.

**Q6: What happens if an objective has zero range across the archive, or if the archive has 0, 1, or 2 points?**  
Zero-range objectives (`span == 0`) are skipped so no division by zero occurs. When $|\mathcal{A}| = 0$, leader selection returns the least-violation candidate tracked outside the feasible archive (without admitting it to the archive). When $|\mathcal{A}| = 1$, tournaments return that single point safely. When $|\mathcal{A}| = 2$, MOGWO's 3-leader selection switches automatically to tournament sampling *with replacement*.

**Q7: How does MOGWO differ mechanistically from MOPSO?**  
MOPSO maintains persistent particle velocities and personal-best memories ($pbest$), guided by one archive leader per particle. MOGWO is velocity-free and $pbest$-free: each wolf computes stochastic encircling proposals around *three* distinct archive leaders ($\alpha, \beta, \delta$) simultaneously and jumps to their clipped average $(X_1 + X_2 + X_3)/3$, governed by the linearly decaying parameter $a_k \in [2, 0]$ and random prey-weighting $C_\ell = 2 r_{2,\ell}$.

---

## 3. Draft Individual Contribution Summary Template ($\le 150$ Words)

> *Note: Review, personalize if needed, and verify that every sentence reflects your own understanding and work before final course submission.*

**Khaled Tahawy Mohamed Metwally (`231003483`) — Role R2 Contribution Summary (126 words):**  
For Team S2–03 (seed `2611`), I implemented and validated Role R2: Multi-Objective Grey Wolf Optimizer (MOGWO) and the shared multi-objective optimization utilities under `src/coastal_monitoring/` and `Coastal_Pollution_Monitoring_R2.ipynb`. Specifically, I implemented unit-square clipping, pairwise station-separation ($\ge 0.08$) and forbidden-zone clearance ($\ge 0.09$) violation checks with exact $V \le 10^{-9}$ feasibility, Deb-style feasibility-first candidate comparison, three-objective minimization Pareto dominance, and range-normalized crowding distance with zero-range handling and extreme preservation. I built the capacity-100 shared external Pareto archive supporting duplicate removal, sequential crowding pruning, and small/empty-archive least-violation leader fallback, then implemented MOGWO (`30` wolves, `3` leaders, linear $a: 2 \to 0$ over `99` updates, `3,000` evaluations) and verified shared-interface integration with both R1 MOPSO and R3 Random Search across 18 automated unit/integration tests and 8 diagnostic visualizations.
