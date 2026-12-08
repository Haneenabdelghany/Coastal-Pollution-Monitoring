# R2 Individual Discussion Preparation

Khaled Tahawy Mohamed Metwally (231003483) | Team S2-03 | R2: MOGWO and shared optimization

## Five-minute plan

**0-2 min: equations.** Show $V(z)$ and the feasibility rule ($V\le10^{-9}$, inside the map). Then the MOGWO
update: $a$ falls from 2 to 0, $A=2ar_1-a$, $C=2r_2$, $X_\ell=L_\ell-A|CL_\ell-v|$, and the wolf moves to the
clipped mean of $X_1,X_2,X_3$. While $a>1$, $|A|$ can exceed 1 and pushes wolves away from leaders
(exploration). Expected share $1-1/a$; the notebook plots the observed share on top. Once $a\le1$ every
step pulls toward the leaders.

**2-4 min: live modification** (integrated notebook Section 7, outside every budget, stored run unchanged):
* Leader selection: crowding tournaments vs uniform choice. In the executed run, tournaments drew about 0.51 of
  leaders from sparse/extreme members versus 0.29 for uniform choice.
* Constraints: re-check the stored seed-0 layouts with `evaluate_constraints(..., min_separation=0.12)` or
  `min_clearance=0.14`. Fewer layouts stay feasible; objectives are not changed because only feasibility is
  re-evaluated.

**4-5 min: scope.** R2 builds on R1: data, objectives and MOPSO are R1's and are used unchanged. R2 owns the
constraints, dominance, crowding, shared archive, ledger, MOGWO and the integration tests. The Random Search
baseline and the comparative study belong to R3.

## Likely questions

**How do you know you did not change R1?** The integrated notebook checks R1 file hashes around the R2 core
and seed-study cells. R2 reads R1's definitions without running the cells, and R1's own MOPSO run on R2's
archive gives exactly R1's result.

**Why does clipping not guarantee feasibility?** It only keeps coordinates in [0,1]. Two clipped stations can
still be closer than 0.08 or inside a 0.09 forbidden disk.

**Why count infeasible candidates?** Each one cost an objective/constraint evaluation. Not counting them would
give an algorithm free extra trials beyond 3,000.

**Feasibility-first vs penalty?** No penalty weight to tune: feasible always wins, infeasible candidates compare
by V, and feasible ones by Pareto dominance without collapsing the three objectives.

**How are extremes kept when pruning?** Extremes of every non-constant objective have +inf crowding; pruning
always removes the minimum, which is finite because at most 6 of the 101 points are extremes.

**Archive with 0, 1 or 2 points?** 0: least-violation wolf as leader. 1-2: tournaments with replacement, so three
leaders are always returned.

**MOGWO vs MOPSO?** MOPSO keeps velocities and personal bests and follows one leader. MOGWO has no velocity or
memory; each wolf moves to the mean of three leader-based proposals, controlled by the shrinking $a$.
