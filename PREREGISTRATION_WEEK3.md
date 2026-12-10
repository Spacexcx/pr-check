# Pre-registration: Blinded Evaluation of Caller Context on Diff Review (Week 3)

Registered on `2026-12-10 18:00 UTC` (21:00 Europe/Istanbul), tagged as `caller-v1` (commit hash recorded in git tag `caller-v1` and published on dev.to).
Everything below is fixed before any experiment run is executed or unblinded. This file is not edited after registration. Any deviation occurring later will be explicitly documented in the results report.

## Question & Hypothesis

In dev.to Article 1, Reid Marlow (automation PhD candidate) noted that contract-miss false alarms and context failures often stem from missing caller frames—the reviewer sees a signature or behavior change in isolation without seeing how external code actually invokes it.

**Core Question:** Does appending an extra context block containing external call sites (caller context) of modified functions reduce contract-miss false alarms without degrading the tool's recall on author-confirmed true bugs?

## Fixed Tool and Pipeline

- Base tool: `pr_check.py` with CLI context extensions (`--diff-range <base>..<head>`, `--extra-context <file>`, `--dump-input <file>`).
- Experiment harness: `run_caller_experiment.py`.
- Model: `gemini-3.5-flash-lite`. Prompt templates (`SYSTEM_PROMPT` and `CRITIQUE_SYSTEM_PROMPT`) are identical to Week 2 and v0.1.3/v0.1.4.
- Caller Extraction Method:
  - Diff hunks are parsed to extract changed function / class symbols.
  - Symbols are filtered against language keywords/test fixtures (`IGNORE_SYMS`) and blacklisted directories (`IGNORE_DIRS`: vendor, tests, third_party).
  - External call sites across the target repository are located using `git grep` bounded by a strict 10-second timeout per symbol to prevent Windows I/O hangs.
  - Selected caller snippets are aggregated into an extra context block capped at a strict character budget (50,000 characters).

## Fixed Dataset (10 Historical Pinned Cases)

The experiment is conducted across 10 historical cases with fully pinned base and head commit SHAs (preventing drift):

1. `godot_102513`: `godotengine/godot#102513` (base: `36d90c73a8`, head: `9457666bbaab0eebaedf0d6c8cc9e214bc18ed83`)
2. `driftbench_15`: `rigour-labs/driftbench#15` (base: `ec8e2eb240`, head: `0aee37b119d94e220af6cc588c6575765894d60b`) - Author confirmed
3. `godot_119097`: `godotengine/godot#119097` (base: `320e818469`, head: `813e2cb59dfa12ed166c1c82ad081b754ed35c29`) - Author confirmed
4. `godot_123641`: `godotengine/godot#123641` (base: `e2b4246929`, head: `61faeb535c98832a89bd2e0fbde451dc82bb415c`) - Author confirmed
5. `pytorch_197776`: `pytorch/pytorch#197776` (base: `cf8577d42b`, head: `ffdfe4e4844644dc6a04aecc4fc7d3f44cb088c7`) - Author confirmed
6. `flasher_1`: `obadanaseer04-netizen/Universal-Firmware-Flasher-Tool#1` (base: `0e66d1ec12`, head: `46a583908263efff74a1c085cb056596dad996a8`)
7. `strawberry_4685`: `strawberry-graphql/strawberry#4685` (base: `9be32f784b`, head: `00c7e7a5fc7034027b1abca39494a300f9fd8e0f`)
8. `conan_20415`: `conan-io/conan#20415` (base: `c6e27e773a`, head: `2a1ebf823ba8f759255db874f175991e27bf3cf4`)
9. `assimp_6955`: `assimp/assimp#6955` (base: `c3f68d29c4`, head: `7b1784e2e6504989194710781e2924dbb191a1e1`)
10. `werkzeug_3113`: `pallets/werkzeug#3113` (base: `eb8f217bfb`, head: `de546be7144cd6d12d088393c2d1975f5ab23700`) - Revert calibration case

## Experimental Design & Blinding Protocol

- **Conditions (A/B):**
  - **Condition A (Baseline):** Diff + full-file content up to budget (status quo).
  - **Condition B (Caller):** Diff + full-file content + caller context block.
- **Repeated Trials:** Each condition is run **3 times per case** to measure and account for LLM non-determinism.
- **Total Executions:** 10 cases × 2 conditions × 3 trials = **60 runs**.
- **Blinding & Randomization:**
  - `run_caller_experiment.py` randomizes the execution order using a fixed seed and assigns each run an opaque run identifier (`run_XX_<hex>`).
  - Raw outputs are saved into `blinded_logs/` labeled only by their opaque run ID.
  - The secret correspondence mapping case, condition (baseline vs. caller), and trial number is saved to `mapping.json` and will NOT be inspected during qualitative assessment.
  - Qualitative review of each output (flag validity, halluncinated contract claims) will be conducted strictly on the blinded logs before unblinding.

## Measures & Evaluation

1. **True Positive Retention (Recall):** Does Condition B still capture the known confirmed bugs (Driftbench #15, Godot #119097, Godot #123641, PyTorch #197776, Werkzeug #3113)?
2. **False Alarm Suppression:** Does caller context silence contract-assumption false alarms where the reviewer previously assumed an invalid call signature or behavior?
3. **New Noise / False Positives:** Does adding caller context introduce hallucinated regressions across external call sites?
4. **Trial Consistency:** Fraction of cases where the outcome is identical across all 3 trials within the same condition.
5. **Context Overhead:** Character and token overhead added by the caller context block across runs.

## What I Will Claim, and What I Will Not

- I will report all 60 runs, variance across the 3 trials, and unblinded outcomes without omitting outliers.
- If caller context fails to improve precision or causes new hallucinations, I will report the failure plainly.
- If caller context helps, I will claim it strictly within the scope of these 10 historical cases; I will not claim that caller frames solve AI code review across general repositories.
