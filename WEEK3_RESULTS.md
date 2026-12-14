# Week 3 Exploratory Pilot Results (`caller-v2`)

- **Pre-registration / Addendum:** `PREREGISTRATION_WEEK3.md` (`caller-v1`, pushed 2026-12-10 16:22 UTC; later redacted reader name/occupation for privacy), superseded prior to any model run on pinned cases by `ADDENDUM_WEEK3.md` & `PRE_RUN_CHECKS.md` (`caller-v2`, commit `8efa450`, tag `e01fff6`, 2026-12-13 13:17:57 UTC).
- **Run Window:** `run_01` mtime `2026-12-13 13:19:50 UTC` to `run_60` mtime `2026-12-13 13:24:16 UTC` (0 `failed`, 0 `unknown`, 0 `resumed_incomplete`).
- **Pre-unblinding Evaluation Commits:** `9f2171c` (13:46:22 UTC, initial script scan) -> `1d650fa` (14:11:22 UTC, final line-checked `blinded_evaluations.json` before opening `mapping.json`).
- **Verification Invariants:**
  - `mapping.json` SHA256: `7d7b5e13c8ac059c1e6bb0f8165cb044fd8a26f3f62e72504a417b10f28f47a9`.
  - `git diff caller-v2 -- pr_check.py run_caller_experiment.py`: empty.
  - Empty-context negative controls (`conan_20415`, `flasher_1`, `strawberry_4685`): identical A/B `input_sha256` (+0 chars).

## Unblinded Summary Table (A: Baseline vs. B: Caller Context)

`S` = Same Flag (within locked ±5 line window), `N` = New Flag (outside window or different file), `C` = Clean.

### Informative Cases (n = 7)
| Case ID | Baseline (A) | Caller (B) | Input Chars (A -> B) | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `pytorch_197776` | `3S / 0N / 0C` | `0S / 0N / 3C` | 39,712 -> 51,046 (+11,334) | Retention failed (3/3 -> 0/3); all B runs printed `Low risk` and clean. |
| `assimp_6955` | `3S / 0N / 0C` | `3S / 0N / 0C` | 28,731 -> 34,442 (+5,711) | False alarm retained in all runs (no suppression). |
| `werkzeug_3113` | `0S / 1N / 2C` | `0S / 2N / 1C` | 64,075 -> 78,012 (+13,937) | Flagged near host regex call site at L49 (outside L6–L16 -> `New Flag`). |
| `godot_123641` | `0S / 1N / 2C` | `0S / 0N / 3C` | 42,501 -> 60,837 (+18,336) | Pinned head `61faeb53` was already post-fix (`p_original->`); original bug absent from input (`run_40` flagged L2470 loop -> `New Flag`). |
| `driftbench_15` | `0S / 0N / 3C` | `0S / 0N / 3C` | 116,934 -> 120,130 (+3,196) | Uninformative (`A=0`). |
| `godot_119097` | `0S / 0N / 3C` | `0S / 0N / 3C` | 59,668 -> 72,871 (+13,203) | Uninformative (`A=0`). |
| `godot_102513` | `0S / 0N / 3C` | `0S / 0N / 3C` | 40,840 -> 53,186 (+12,346) | Uninformative (`A=0`). |

### Negative Controls — Empty Context (`A == B` by construction, n = 3)
| Case ID | Baseline (A) | Caller (B) | Input Chars | Notes |
| :--- | :--- | :--- | :--- | :--- |
| `strawberry_4685` | `3S / 0N / 0C` | `3S / 0N / 0C` | 34,168 (+0) | Identical input SHA256. |
| `conan_20415` | `1S / 0N / 2C` | `2S / 0N / 1C` | 64,113 (+0) | Identical input SHA256; 1-run difference shows baseline stochastic variance. |
| `flasher_1` | `0S / 0N / 3C` | `0S / 0N / 3C` | 12,170 (+0) | Identical input SHA256. |
