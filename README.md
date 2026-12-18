# DartLab Genome causal-engine audit (POIDH #1617 + #1618)

- `exp1617.py` / `out1617.txt`: exhaustive backdoor-oracle audit of `causal.identify()` (142,400 cases, 0 false identifications), missing-stratum positivity asymmetry, IPW identity check.
- `exp1618.py` / `out1618.txt`: matched-baseline DAG zoo (unadjusted vs adjust-all vs engine-guided), 6 scenarios x 200 seeds x n=2000, known true ATE.
- `report1617.md`, `report1618.md`: full reports posted to DartLab-Genome discussions #12 and #8.

Engines: https://github.com/ivxxbeats/DartLab-Genome/tree/v0.1.0-preview (engines/six-engine-preview on sys.path). CPython 3.12, standard library only.
