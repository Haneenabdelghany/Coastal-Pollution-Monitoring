# R1 individual discussion

Haneen Magdy Ata El-Ghany - 231000549 - Team S2-03.

## Five-minute preparation

Use two minutes to explain the Gaussian nearest-station coverage and why the
maximum normalized unmet fraction across hours is not average demand. Explain
bilinear risk interpolation and the deployment normalization. Use the
notebook's independent example calculation as evidence.

Use two minutes to perform the notebook's single-station local modification.
Keep the other coordinates and assigned data fixed. Show feasibility first,
then compare all three objectives. If the move is infeasible, explain the
violated constraint rather than repairing another station. Explain the
difference between direct service attribution and leave-one-out impact.

Use the final minute to explain the R1 implementation scope: reproducible
data, visualizations, model, constraint checker, local MOPSO and its required
Pareto support, and the XOF extension. Do not claim responsibility for other
team members' work.

## Questions to rehearse

**Why can a high-demand hour differ from the worst relative service hour?**
The objective divides weighted unmet demand by total demand in each hour,
then takes the maximum ratio. A large demand total does not imply poor
relative coverage. Averaging the ratios would lose the hardest-hour objective.

**Why not sum overlapping station coverage?**
The assignment uses the nearest station's Gaussian coverage. Summing six
influences would change the model and could exceed one. Node ownership in XOF
is only an attribution of that same service; exact ties use the lowest index.

**Why count infeasible proposals?**
Every proposed candidate requires the same objective-vector and constraint
evaluation. Discarding infeasible evaluations from the budget would give the
optimizer extra work beyond the assigned 3,000.

**Why do feasible-first personal bests matter?**
A feasible memory outranks any infeasible candidate. Among infeasible points
prefer lower violation; among feasible points use Pareto dominance.
Incomparable feasible points use a random tie-break rather than a weighted sum.

**How do archive crowding and tournaments work?**
Crowding sums normalized neighboring objective gaps, skipping constant axes.
Objective extremes have infinite crowding. Capacity pruning removes the
least-crowded-score points with randomized ties, recomputing each time.
A two-candidate tournament prefers larger crowding for guidance. An empty
archive instead uses the current least-violation particle.

**Why can moving one station change all three objectives?**
Its distance to nodes can change nearest service and the worst hour; its raster
location changes exposure; its depot distance changes effort. The other five
stations remain fixed, so all changes use the same candidate comparison.

**Why can removing a low-risk station increase mean active risk?**
The outage policy averages five survivors rather than six original stations.
The mean change is `(original_mean - removed_risk)/5`, which is positive when
the removed station was safer than average. This is not its direct `risk/6`
contribution and does not describe sunk deployment costs.

**Why do marginal effects not sum to f1?**
Outages reassign nodes to backup stations and may change the worst hour.
Their separate counterfactual changes overlap and are not an additive
partition. Direct residual shares do sum to f1 only at the same global worst
hour; a station's own worst hour cannot be substituted.

**Why can a local slope be unavailable?**
Central differences require feasible points on both sides. Nearest-owner,
worst-hour and raster-cell changes can create kinks; deployment distance is
nondifferentiable at the depot. The notebook also compares two step sizes.
Missing estimates have explicit reasons; feasible grid changes remain useful
but do not prove smoothness between sampled points.

**What do five optimizer seeds establish?**
They measure variability of this MOPSO implementation on the same synthetic
instance. Each run has its own budget and archive; none replaces seed 0.
Five observations do not establish a global optimum or a real coastal benefit.

## Contribution statement

Write and verify your own truthful statement of no more than 150 words before
submission. The executable discussion demonstration and result tables support
understanding; they do not attest who personally performed each task.
