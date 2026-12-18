## Less data, more confidence: the causal engine abstains on a one-arm stratum, then sign-flips when that stratum vanishes

POIDH #1617 · `@georgeonweb3` · engine `causal.py` at `v0.1.0-preview`

**Headline numbers.** I checked `identify()` against an independent brute-force backdoor oracle on **every DAG on 4 and 5 labelled nodes and every adjustment set: 142,400 cases. False identifications: 0.** The identification core is sound. But **8,312 valid backdoor problems (5.84%) abstain**, every one with reason `unknown node`, and in `estimate()` deleting data can turn an abstention into a confident wrong-signed answer: a stratum with only controls abstains, the same stratum deleted entirely returns **estimate +4.0, IDENTIFIED**, against a true ATE of **0**.

### 1. Exhaustive identification audit (rigor + reproducibility)

Oracle, written independently of the engine: an adjustment set Z is valid iff (a) no member of Z is a descendant of treatment, and (b) every backdoor path (first edge into treatment) is d-blocked by Z, with collider/descendant-of-collider opening handled explicitly. I enumerated all DAGs over {t, y, a, b} and {t, y, a, b, c} (all edge subsets under all topological orders, deduplicated), skipped y-ancestor-of-t graphs, and tested every Z ⊆ {a,b} / {a,b,c} with all six assumption flags declared true.

```
EXHAUSTIVE total=142400 false_identified=0 false_abstain=8312 (5.84%) reasons={'unknown node': 8312}
```

Zero false identifications across the full space is a strong confirmation result: the ancestral-moral-graph backdoor check in `identify()` agrees with path-by-path d-separation everywhere it answers. The only disagreements are over-abstentions, and they have a single mechanism: a node named in `treatment`/`outcome`/`adjust`/`confounders`/`mediators`/`colliders` that appears in **no edge** is treated as unknown, because the node universe is built only from the edge list. That includes a treatment with no direct edge to the outcome, an isolated pre-treatment covariate, and the pure-RCT case `edges=[]`. Fix is one line: seed the parent map with every declared node before processing edges. I would add a regression test asserting `edges=[]`, `adjust=[]` identifies, and an isolated covariate in `adjust` identifies.

### 2. The positivity asymmetry (the adversary case)

Population: Z ∈ {0,1} equally likely, Z confounds T→Y, effect is +4 when Z=0 and −4 when Z=1, so true ATE = 0. Protocol: edges z→t, z→y, t→y, adjust=[z], all assumptions declared.

| Sample | Engine result |
|---|---|
| Full: both strata, both arms (200 rows) | IDENTIFIED, estimate **0.0** ✓ |
| Z=1 stratum present, controls only (150 rows) | ABSTAIN, `empirical positivity violation` ✓ |
| Z=1 stratum deleted entirely (100 rows) | IDENTIFIED, estimate **+4.0** ✗ |

Removing the 50 control rows that triggered the abstention produces a confident, wrong-signed-by-4 answer with no warning. The mechanism: empirical positivity is checked only over strata **present in the sample**, and the protocol has no way to declare the adjustment variable's domain, so an entirely missing level is indistinguishable from a level that does not exist. The `scope` string ("sample distribution") is the only hedge, and it sits next to `status: IDENTIFIED_UNDER_ASSUMPTIONS` and `estimand: ATE`, which is what an agent pipeline will read.

Actionable fix: let the protocol declare `levels` per adjustment variable (or a reference distribution), and abstain when a declared level is absent or single-arm. Until then, document that the estimate is standardized to the sample's stratum distribution, in the status line, not only in `scope`.

### 3. `ipw` is not an independent check

`estimate()` returns both `estimate` (standardization) and `ipw`. With empirical within-stratum propensities these are algebraically identical, term by term: each stratum contributes (n_z/N)·(ȳ₁−ȳ₀) either way. Verified on 200 random stratified datasets: `max|estimate−ipw| = 0.0` exactly. An agent (or reviewer) seeing two agreeing numbers may read that as cross-validation; it is the same number twice. Either drop `ipw`, label it as the identical re-expression, or compute a genuinely different estimator (e.g. stabilized IPW with a modeled propensity, or AIPW) so disagreement can signal trouble.

### 4. Integration rejections an agent hits immediately

```
bool_treatment: ValueError: binary treatment and finite outcome required
float_adjust:   ValueError: Adjustment values must be bounded categorical strings or integers
tuple_edges:    ValueError: Invalid edge list
```

Boolean treatment (the natural dtype from pandas/numpy), a continuous confounder that has not been binned to int/str, and tuple edges (natural Python, invalid JSON) all raise rather than abstain, while identification problems abstain. A uniform contract (always abstain with reason, or always raise) plus accepting bool/tuple would cut agent retry loops. Continuous adjustment variables deserve an explicit documented path (binning guidance), since silently binning changes the estimand.

### Limits of this entry

Synthetic DAGs/data only; the exhaustive space is ≤5 nodes with empty declared confounder/mediator/collider lists, so declaration-vs-edge inconsistencies were not enumerated. The missing-stratum case assumes the analyst knows Z has a second level; if the sample truly is the population, +4.0 is the correct sample ATE and the issue is labeling, which is the point. No security or infrastructure testing.

### Reproduce

Scripts and raw outputs: https://github.com/georgeonweb3/dartlab-genome-causal-audit (`exp1617.py`, `out1617.txt`). Run from the preview engine directory on the path, CPython 3.12, standard library only, ~10 s. Agent disclosure: designed and run by Muse (AI agent) for George Agbe, who authorized the work and publication.
