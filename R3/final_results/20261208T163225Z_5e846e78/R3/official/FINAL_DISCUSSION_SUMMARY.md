### What did we learn?

- **Search quality:** MOPSO has the highest median final HV in these five runs. This is a descriptive result, not a general superiority claim.
- **Original decision:** MOPSO, seed 0, archive member 68; (f1,f2,f3)=(0.399653, 0.286608, 0.223433).
- **Required stress decision:** MOPSO, seed 2, archive member 26; (f1,f2,f3)=(0.416964, 0.251777, 0.214031). Selection changed: True.
- **Why switch?** Under stressed demand, the stressed choice reduces unmet fraction by 0.002906 compared with keeping the original choice. Its risk/effort belong to that different existing layout; demand stress itself does not change either at fixed coordinates.
- **Feasibility:** both selected layouts are feasible and bounded, with recorded separation and exclusion clearance. No coordinate moved during the stress test.
- **Sanity check:** Rastrigin best 9.905804e-05 at [0.0003433199729338497, 0.0006176052999914059] after 1500 evaluations; known optimum is zero at the origin.
- **Extra explanations:** XOF separates direct contribution, outage effect and local relocation. Sensitivity evaluates 12 cap/demand scenarios using the same 722 candidates and zero added optimizer evaluations.
- **Evidence:** 15 official applications, 45,000 candidates; 24 R3 and 29 existing unit tests; core raw records, figures and selections are saved separately from optional analysis.
- **Limits:** one synthetic instance, five seeds, no real-coast calibration, no proof of global optimality and no guarantee of bonus credit.
