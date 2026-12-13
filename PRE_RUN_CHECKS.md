# Pre-Run Mechanical Checks (Week 3 — Caller Context Experiment)

Executed on 2026-12-13 before committing `caller-v2` tag and prior to any model runs on the 10 pinned cases.

## 1. Full Evidence Quote & Exact Line Verification (run_pre_checks.py)
Verified by searching exact full quote strings in the raw pinned HEAD commit files:

| Case ID | Pinned HEAD Target File | Verified Line(s) | Target Window (±5) | Occurrences | Full Evidence Quote | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `godot_102513` | `core/io/resource_uid.h` | L52 | L47–L57 | 1 | `Mutex mutex;` | MATCH (OK) |
| `driftbench_15` | `bench/score/linemap.py` | L24 | L19–L29 | 1 | `if i1 <= index < i2 or (i1 == i2 == index):` | MATCH (OK) |
| `godot_119097` | `editor/scene/3d/gizmos/physics/joint_3d_gizmo_plugin.cpp` | L314 | L309–L319 | 1 | `Vector3 pos = node_body_a->get_global_position();` | MATCH (OK) |
| `godot_123641` | `scene/main/node.cpp` | L3122, L3186 | L3117–L3127 | 2 | `get_path_to_descendant(original)` | MATCH (OK) |
| `pytorch_197776`| `torch/_dynamo/variables/memory.py` | L39, L59, L79 | L34–L44 | 3 | `iface = get_interface_for_device(torch.accelerator.current_accelerator().type)` | MATCH (OK) |
| `flasher_1` | `universal_firmware_flasher.py` | L332 | L327–L337 | 1 | `if not ports: raise ConnectionError("Physical USB-to-Serial adapter not found!")` | MATCH (OK) |
| `strawberry_4685`| `strawberry/channels/handlers/base.py` | L64 | L59–L69 | 1 | `self._group_lock = asyncio.Lock()` | MATCH (OK) |
| `conan_20415` | `conan/cli/commands/cache.py` | L172 | L167–L177 | 1 | `clean_all_backup_sources = args.backup_sources and not args.pattern and not args.list` | MATCH (OK) |
| `assimp_6955` | `code/PostProcessing/FindDegenerates.cpp` | L149 | L144–L154 | 1 | `if (std::all_of(face.mIndices, face.mIndices + face.mNumIndices, vertex_in_range))` | MATCH (OK) |
| `werkzeug_3113` | `src/werkzeug/sansio/utils.py` | L11 | L6–L16 | 1 | `_host_re = re.compile(` | MATCH (OK) |

*Multi-occurrence note:* For cases matching multiple lines (Godot #123641 and PyTorch #197776), the target window strictly specifies the primary target line (L3122 for descendant recursion, L39 for class-body import call). Flags matching secondary occurrences score as New Flag.

## 2. Broad Leak & Budget Scan on Dry-Run Logs
- Command: Regex search on `week3_dry_run/blinded_logs/*.txt` (excluding header lines 1-3) for `extra|caller|context|budget|Large PR|truncat`.
- Result: **0 matches found.**
- Isolation: `extra_context` is appended after `build_context` finishes. The 300k character budget is completely unaffected by caller context, printing zero extra budget warnings to stdout.

## 3. Environment & Invariant Hashes
- Python Version: `3.11.5 (tags/v3.11.5:cce6ba9, Aug 24 2023, 14:38:34) [MSC v.1936 64 bit (AMD64)]`
- `pr_check.py` Blob Hash: `a75e90808e5921cbc70d5c3b0f88eb82d91ed1b3`
- `mapping.json` SHA256: `7d7b5e13c8ac059c1e6bb0f8165cb044fd8a26f3f62e72504a417b10f28f47a9`
- Sourcing isolation: Files are read strictly via local `source_shas` (`git show <head_ref>:<fn>`), avoiding live master/remote PR drift.
- `--pr` vs `--diff-range` equivalence check: **Not performed** (pre-registered baseline comparison limitation; all 10 cases use `--diff-range` uniformly).
- `base..head` diffstat line comparison: **Not performed** (pre-registered baseline comparison limitation).
