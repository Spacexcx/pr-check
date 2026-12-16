# Week 3 Exploratory Pilot Results (`caller-v2`)

- **Pre-registration / Addendum:** `PREREGISTRATION_WEEK3.md` (`caller-v1`, pushed `2026-12-10 16:21:33 UTC`; later replaced reader name/occupation with `"a reader"` on `main` for privacy, though git history and public comments retain it), superseded prior to any model run on pinned cases by `ADDENDUM_WEEK3.md` & `PRE_RUN_CHECKS.md` (`caller-v2`, commit `8efa450`, committed `13:17:57 UTC`, `main` push in GitHub activity `2026-12-13 13:18:00 UTC`; tag force-push not separately timestamped by GitHub API, executed immediately after `main` push and before `--run`, my statement).
- **Run Window:** `run_01` log mtime `2026-12-13 13:19:50 UTC` to `run_60` log mtime `2026-12-13 13:24:16 UTC` (0 `failed`, 0 `unknown`, 0 `resumed_incomplete`).
- **Pre-unblinding Evaluation Commits:** `9f2171c` (13:46:22 UTC, initial script scan) -> `1d650fa` (14:11:22 UTC, final line-checked `blinded_evaluations.json` before opening `mapping.json`, my statement).
- **Verification Invariants:**
  - `mapping.json` SHA256: `7d7b5e13c8ac059c1e6bb0f8165cb044fd8a26f3f62e72504a417b10f28f47a9`.
  - `git diff caller-v2 -- pr_check.py run_caller_experiment.py`: empty.
  - Empty-context negative controls (`conan_20415`, `flasher_1`, `strawberry_4685`): identical A/B `input_sha256` (+0 chars).
  - Caller character deltas (`B - A` in `inputs/`: `12,346`, `3,196`, `13,203`, `18,336`, `11,334`, `5,711`, `13,937`) match both `--prepare-only` (Dec 12) and `--run` `callers_log.json` (`timeouts: []` for all 10 cases).

## Reconstructed Input Diff Fidelity Check (`week3_run/inputs/`)
| Case ID | Changed Files in Diff | Historical Quote in Diff (`+`/`-`)? | Notes |
| :--- | :--- | :--- | :--- |
| `driftbench_15` | 20 | Yes (`+`) | Exact pre-fix opcode line present. |
| `godot_119097` | 5 | Yes (`+`) | Unchecked `cast_to<Node3D>` dereference present. |
| `godot_123641` | 3 | No (`p_original->` present instead) | Exact earlier quote (`get_path_to_descendant(original)` without `p_original->`) absent as `+/-` line (L54 already has `p_original->`); cannot be produced from this input under diff-evidence rule. |
| `pytorch_197776` | 2 (`device_interface.py`, `memory.py`) | Yes (`+`, 3 hits) | Target call present as `+` line (not compared against original run log's file list). |
| `flasher_1` | 1 | Yes (`+`) | Exact quote present as `+` line. |
| `strawberry_4685` | 3 | Yes (`+`) | Exact quote present as `+` line. |
| `conan_20415` | 4 | Yes (`+`) | Exact quote present as `+` line. |
| `assimp_6955` | 3 | Yes (`+`/`-`) | Exact quote present as `+`/`-` line. |
| `werkzeug_3113` | 5 | Yes (`+`) | Regression commit adding `_host_re`, not the revert commit. |
| `godot_102513` | 5 | No (`0` diff hits) | `Mutex mutex;` sits on an unchanged header line (L52); cannot be produced from this input under diff-evidence rule. |

## Unblinded Summary Table (A: Baseline vs. B: Caller Context)

`S` = Same Flag (within locked ±5 line window), `N` = New Flag (outside window or different file), `C` = Clean.

### Informative Cases (n = 7)
| Case ID | Baseline (A) | Caller (B) | Input Chars (A -> B) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `pytorch_197776` | `3S / 0N / 0C` | `0S / 0N / 3C` | 39,712 -> 51,046 (+11,334) | Two-sided Fisher exact `p = 0.10` (`2/20`); all B runs printed `Low risk` and clean. |
| `assimp_6955` | `3S / 0N / 0C` | `3S / 0N / 0C` | 28,731 -> 34,442 (+5,711) | False alarm retained in all runs (no suppression). |
| `werkzeug_3113` | `0S / 1N / 2C` | `0S / 2N / 1C` | 64,075 -> 78,012 (+13,937) | Flagged near host regex call site at L49 (outside L6–L16 -> `New Flag`). |
| `godot_123641` | `0S / 1N / 2C` | `0S / 0N / 3C` | 42,501 -> 60,837 (+18,336) | Original flag quote absent from diff; `run_40` flagged L2470 loop (`blinded_evaluations.json` marks `novel_reasoning: true`, reported as `New Flag`). |
| `driftbench_15` | `0S / 0N / 3C` | `0S / 0N / 3C` | 116,934 -> 120,130 (+3,196) | Uninformative (`A=0`). |
| `godot_119097` | `0S / 0N / 3C` | `0S / 0N / 3C` | 59,668 -> 72,871 (+13,203) | Uninformative (`A=0`). |
| `godot_102513` | `0S / 0N / 3C` | `0S / 0N / 3C` | 40,840 -> 53,186 (+12,346) | `Mutex mutex;` unchanged (not in diff); uninformative (`A=0`). |

### Negative Controls — Empty Context (`A == B` by construction, n = 3)
| Case ID | Baseline (A) | Caller (B) | Input Chars | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `strawberry_4685` | `3S / 0N / 0C` | `3S / 0N / 0C` | 34,168 (+0) | Identical input SHA256. |
| `conan_20415` | `1S / 0N / 2C` | `2S / 0N / 1C` | 64,113 (+0) | Identical input SHA256; 1-run difference shows baseline stochastic variance. |
| `flasher_1` | `0S / 0N / 3C` | `0S / 0N / 3C` | 12,170 (+0) | Identical input SHA256. |
