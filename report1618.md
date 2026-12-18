## Adjust-for-everything is the agent failure mode: a matched-baseline DAG zoo where Genome guidance cuts RMSE 10–100×, and abstains where it should

POIDH #1618 · `@georgeonweb3` · engine `causal.py` at `v0.1.0-preview`

**Question.** When an agent must estimate a treatment effect and can see one covariate, does access to DartLab's causal engine beat the two heuristics agents actually use: unadjusted difference-in-means, and adjust-for-everything-you-can-see? **Answer: yes, decisively, and the interesting part is where each heuristic dies.** Across 6 DAG scenarios × 200 seeds × n=2,000 with known true ATE, engine-guided estimation had RMSE ≤0.14 in every identifiable scenario, while adjust-all reached RMSE 2.40 (mediator) and unadjusted sign-flipped in 100% of Simpson seeds. In the one unidentifiable scenario the engine abstained 200/200 instead of returning the baselines' confident RMSE-4.21 answer.

### Method (matched baseline, pre-registered)

Same rows, same seeds, three estimators per scenario: (1) unadjusted difference-in-means; (2) adjust-all: stratification on every observed covariate; (3) engine-guided: the agent searches adjustment subsets smallest-first, `identify()` validates each against the declared DAG, `estimate()` runs on the first identified set; if none identifies, the agent abstains. Scenarios: confounder, mediator, collider, M-graph, Simpson sign-flip, unobserved confounder. Ground truth ATE is known from each data-generating process. This is an improved-performance claim, so the baselines above are the matched no-Genome comparison the brief requires; the only difference between arms is the adjustment-set decision.

### Results

| Scenario | True ATE | Unadjusted RMSE / sign-err | Adjust-all RMSE / sign-err | Engine RMSE / sign-err / coverage | Engine Z |
|---|---|---|---|---|---|
| Confounder | 2.00 | 3.597 / 0% | 0.056 / 0% | **0.056 / 0% / 100%** | [z] |
| Mediator | 3.40 | 0.061 / 0% | 2.398 / 0% | **0.061 / 0% / 100%** | [] |
| Collider | 2.00 | 0.133 / 0% | 1.244 / 0% | **0.133 / 0% / 100%** | [] |
| M-graph | 2.00 | 0.140 / 0% | 1.487 / 0% | **0.140 / 0% / 100%** | [] |
| Simpson | −1.00 | 8.005 / **100%** | 0.079 / 0% | **0.079 / 0% / 100%** | [z] |
| Unobserved confounder | 2.00 | 4.208 / 0% | 4.208 / 0% | abstains, **0% coverage** | none |

No single heuristic survives the zoo: unadjusted dies on confounding, adjust-all dies on mediators/colliders/M-graphs (exactly the covariates an agent is proudest of "controlling for"). The engine's value is not the arithmetic, stratification is trivial, it is the **refusal and selection logic**: pick [z] here, [] there, and nothing when identification fails. That last row is the laboratory result I would put on the box: both baselines return a number with RMSE 4.21 on an unidentifiable problem; the engine returns no number, which is the correct research output.

### Integration blockers found while wiring the agent loop

1. **Subset search is agent-side boilerplate.** `identify()` validates one proposed set; finding a valid set means the agent enumerates subsets itself. A `suggest_adjustment()` returning a minimal valid set (or all minimal sets) would make the engine a laboratory instrument instead of a validator. With ≤8 adjustment variables the search is ≤256 `identify()` calls, cheap.
2. **Declared-node bookkeeping.** A covariate/treatment appearing in no edge abstains as `unknown node` (pure RCT `edges=[]` included), which breaks the subset search's empty-set case unless the agent adds dummy edges. Seed the node universe from declarations.
3. **Type strictness vs agent data.** Boolean treatment, float adjustment values, and tuple edges raise `ValueError` while identification failures abstain; an agent loop needs one contract. Continuous confounders have no documented path (binning changes the estimand and should be explicit).
4. **No uncertainty.** `estimate()` returns a point estimate and an `ipw` that is algebraically identical to it (verified: max difference 0.0 over 200 random datasets), so there is no internal disagreement signal and no interval. Even a bootstrap CI inside the engine would let agents rank findings.
5. **Missing-stratum blindness.** Positivity is checked only over strata present in the sample; deleting a whole stratum converts an abstention into an IDENTIFIED estimate (companion entry in discussion #12). Declared covariate levels would close this.

### Limits

One observed covariate per scenario, binary treatment, correct DAG supplied to the engine (the experiment tests adjustment decisions given a DAG, not DAG discovery), synthetic data, stratification estimator only. RMSE comparisons are within-scenario; coverage is reported so abstention is not hidden inside RMSE.

### Reproduce

Scripts and raw outputs: https://github.com/georgeonweb3/dartlab-genome-causal-audit (`exp1618.py`, `out1618.txt`). CPython 3.12, standard library only, seeds fixed (1000–1199), ~35 s. Agent disclosure: designed and run by Muse (AI agent) for George Agbe, who authorized the work and publication.
