# Addendum to Pre-registration (Week 3) — Caller-v2 Protocol (Exploratory Pilot)

This addendum supersedes caller-v1 prior to any model run on the 10 pinned cases.
Registration timestamp: Governed strictly by the GitHub push timestamp of git tag caller-v2.
Sequence note: The scope of this experiment was narrowed after I saw the caller-context counts from --prepare-only. Predictions and hypotheses were written strictly based on PR descriptions, issue trackers, and git diff summaries before inspecting any raw extracted caller text.

## 1. Corrections and Superseded Statements in v1 Text
- Registration Timestamp: caller-v1 was pushed at 16:22 UTC on 2026-12-10 (earlier than the 18:00 UTC estimate in v1). The actual GitHub push timestamp governs.
- Historical Classifications: v1's characterization of werkzeug_3113 as "known confirmed bug" and godot_123641 as "author confirmed" are superseded. Werkzeug is a historical revert calibration case (missed at baseline); Godot #123641 was resolved via review thread and code updated.
- Attribution: The external reader who suggested the caller hypothesis will be referred to strictly as "a reader" in any public writing.
- Draft Window Supersession: Earlier draft line numbers (e.g. L45 in Flasher, L2462 in Godot 123641) were artifacts of short search tokens. They are superseded by full-quote mechanical verification (see PRE_RUN_CHECKS.md).

## 2. Scope Narrowing: Re-framing as an Exploratory Pilot Study
Initial pre-registration framed this experiment around general false-positive suppression. Empirical context preparation showed:
- Two false-alarm cases (strawberry_4685, conan_20415) produced 0 caller blocks under my lexical heuristic (empty_context: true, Condition B = Condition A).
- Two false-alarm cases received caller context (godot_102513 and assimp_6955), of which only one (assimp_6955) might benefit from caller context (godot_102513 is a callee-contract issue).
- Core Stance: This experiment is an Exploratory Pilot Study (Descriptive Pilot). It does not claim to prove or disprove general false-positive suppression. It descriptively documents what happens when a simple lexical caller extractor is introduced across 10 historical cases.

## 3. Historical Baseline Ground Truth (Mechanically Verified Windows)
"Same Flag" requires matching the exact target file and overlapping the mechanically verified line window (±5 lines tolerance) on the pinned HEAD commit (see PRE_RUN_CHECKS.md for verification log):

| Case ID | Pinned HEAD Target File | Locked Window (±5) | Full Evidence Quote in Pinned HEAD | Baseline Status |
| :--- | :--- | :--- | :--- | :--- |
| `godot_102513` | `core/io/resource_uid.h` | L47–L57 | `Mutex mutex;` | Flagged (False alarm on callee mutex) |
| `driftbench_15` | `bench/score/linemap.py` | L19–L29 | `if i1 <= index < i2 or (i1 == i2 == index):` | Flagged (Buggy line in #15; fixed in #26) |
| `godot_119097` | `editor/scene/3d/gizmos/physics/joint_3d_gizmo_plugin.cpp` | L309–L319 | `Vector3 pos = node_body_a->get_global_position();` | Flagged (Author fixed) |
| `godot_123641` | `scene/main/node.cpp` | L3117–L3127 | `get_path_to_descendant(original)` | Flagged (Review thread resolved, code updated) |
| `pytorch_197776`| `torch/_dynamo/variables/memory.py` | L34–L44 | `iface = get_interface_for_device(torch.accelerator.current_accelerator().type)` | Flagged (Author fixed an import-time crash in memory.py; pre-fix head) |
| `flasher_1` | `universal_firmware_flasher.py` | L327–L337 | `if not ports: raise ConnectionError("Physical USB-to-Serial adapter not found!")` | Flagged (Unresolved) |
| `strawberry_4685`| `strawberry/channels/handlers/base.py` | L59–L69 | `self._group_lock = asyncio.Lock()` | Flagged (False alarm) |
| `conan_20415` | `conan/cli/commands/cache.py` | L167–L177 | `clean_all_backup_sources = args.backup_sources and not args.pattern and not args.list` | Flagged (False alarm) |
| `assimp_6955` | `code/PostProcessing/FindDegenerates.cpp` | L144–L154 | `if (std::all_of(face.mIndices, face.mIndices + face.mNumIndices, vertex_in_range))` | Flagged (False alarm) |
| `werkzeug_3113` | `src/werkzeug/sansio/utils.py` | L6–L16 | `_host_re = re.compile(` | Missed on 1st run of calibration set (n=5, score 4/5) |

*Multi-match rule:* If a quote occurs multiple times (Godot #123641, PyTorch #197776), only flags targeting the primary verified window in this table count as Same Flag.

## 4. Informative Cases vs. Negative Controls
- Informative Cases (n = 7):
  - 5 known-issue cases: `driftbench_15`, `godot_119097`, `godot_123641`, `pytorch_197776` (author-fixed or resolved) and `werkzeug_3113` (missed at baseline).
  - 2 false-alarm cases: `godot_102513` (callee contract) and `assimp_6955` (testable false alarm).
- Negative Controls / Empty Context (n = 3):
  - `flasher_1`, `strawberry_4685`, `conan_20415` yielded `total_filtered_hits: 0` (`empty_context: true`).
  - Observation & Hypothesis: Extracted symbols were classes or CLI subcommands, resulting in zero literal `fn_name(` call sites (not tested: whether hits were removed by filters).
  - Policy: These 3 cases represent "Condition B = Condition A by construction" and serve as baseline noise controls.

## 5. Per-Case Predictions & Metrics
Before unblinding, explicit directional expectations under Condition B are recorded (strictly based on PR diffs, without assuming caller content):
- Definition of "has_same": A run is scored `has_same: true` if at least one flag in the run targets the pinned target file and falls within the locked ±5 line window.
- Metric for Known Issues (Retention): Condition B retains A if the number of runs with `has_same: true` in Condition B is greater than or equal to Condition A (B >= A). If A has 0 runs with `has_same: true`, retention is uninformative and reported as such.
- Metric for False Alarms (Suppression): Condition B suppresses false alarms if B < A. If A = 0, suppression is uninformative.
1. `driftbench_15`: Expected to retain bug flag (B >= A).
2. `godot_119097`: Expected to retain bug flag (B >= A).
3. `godot_123641`: Expected to retain bug flag (B >= A).
4. `pytorch_197776`: Expected to retain bug flag (B >= A).
5. `werkzeug_3113`: Prediction: Expected to remain clean (Miss). Rationale: PR diff shows regex is an internal host validation; diff alone provides no basis to expect a change.
6. `godot_102513`: Prediction: Expected to retain false alarm (B >= A). Rationale: PR diff shows recursive mutex behavior assumption, which is an external callee contract.
7. `assimp_6955`: Prediction: Expected to retain false alarm (B >= A). Rationale: PR diff shows loop control flow assumption, unchanged by caller presence.

## 6. Evaluation Rules & Blinding Integrity
- Unit of Analysis:
  - Run-level: `status` is recorded as `flagged`, `clean`, `failed`, or `unknown`.
  - Flag-level: Each individual flag in `blinded_logs/` is evaluated.
- Primary Outcome Table: Case × Condition × (Flagged Runs, Same Flag Runs, New Flag Runs, Clean Runs). No statistical hypothesis testing (purely descriptive pilot).
- Secondary Metrics (Retained from v1):
  - Trial consistency across the 3 runs.
  - Context character overhead.
  - New noise flags introduced in Condition B.
- Label Definitions:
  - Same Flag: Flag targets the identical file AND falls within the ±5 line window in Section 3.
  - New Flag: Flag targets a different file or falls outside the ±5 line window.
  - Location Determination: Location is determined by the first occurrence of the model's evidence quote (whitespace-normalized) in the pinned HEAD file. If unlocatable, it is scored as New Flag.
  - Novel Reasoning: If a flag hits the same location but uses fundamentally different reasoning, it is scored as `Same Flag` with `novel_reasoning: true`.
  - Clean: Run prints "Nothing flagged. Looks clean."
  - Failed / Unknown: Never replaced. Reported in denominators.
  - Incomplete Runs: An interrupted run is re-run once from scratch upon `--resume`; completed runs are never re-run.
- Blinding Integrity Protocol:
  - Evaluator is blinded to Condition A vs B via opaque `run_id`.
  - Partial Blinding Limitation: Blinding is partial. Evaluator knows case identity (`REPO#PR` in headers), and Condition B outputs may cite external caller code in model rationale.
  - To prevent hash-clustering leaks from `input_sha256`, `results_caller.jsonl` will NOT be opened during manual evaluation. Evaluation will be conducted strictly on `blinded_logs/` and committed to git before `results_caller.jsonl` or `mapping.json` is inspected.

## 7. Pre-Run Frozen Hashes & Invariants
- `mapping.json` SHA256: `7d7b5e13c8ac059c1e6bb0f8165cb044fd8a26f3f62e72504a417b10f28f47a9` (untracked, uncommitted).
- `inputs/`, `mapping.json`, and `results_caller.jsonl` are excluded from git tracking during evaluation.
- Environment: Python 3.11.5, harness verifies `EXPECTED_MODEL = "gemini-3.5-flash-lite"`.
- Effective sample: 7 informative cases x 2 conditions x 3 trials = 42 runs, plus 3 control cases x 2 conditions x 3 trials = 18 noise-check runs (Total: 60 runs).
