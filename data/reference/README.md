# Archived baseline reference

`archived_baseline_summary.json` is an unmodified copy of the archived Q-Box V1
32-mode baseline summary that was used for the original baseline comparison.
It is included here so that baseline tests and analysis work in a clean clone
without the parent Q-Box V1 application.

- Original source: `runs/run20261226003449633600/summary.json` in the local
  Q-Box V1 project.
- SHA-256: `9bf54cc5ce68f2cc9e0a230a1e7cc245381127e9c72d1b716119e05ab6959544`
- Parameters: 32 bath modes per reservoir, `beta = 2.0`,
  `eta = (0.01, 0.04, 0.08)`, `omega0 = 1.0`, `spring = 0.15`,
  `cutoff = 6.0`, `nu_max = 60.0`.
- Topologies: chain and triangle.

The standalone solver in `src/simulation/standalone_solver.py` reproduces all
12 comparison observables from this file with absolute difference `0.0` under
the documented test tolerance.
