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

- Why can a high-demand hour differ from the worst relative service hour?
- Why does the nearest-station model not sum overlapping coverage?
- Why do infeasible candidates still count toward 3,000 evaluations?
- How do feasible-first personal bests and archive tournaments differ?
- Why is moving only one station allowed to change all three objectives?
- Why can removing a low-risk station increase mean active-station risk?
- Why can station-wise worst hours or marginal impacts fail to sum to f1?
- Why can a central slope be unavailable near an assignment or raster boundary?

## Contribution statement

Write and verify your own truthful statement of no more than 150 words before
submission. The executable discussion demonstration and result tables support
understanding; they do not attest who personally performed each task.
