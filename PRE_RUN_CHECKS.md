# Pre-Run Mechanical Checks (Week 3 — Caller Context Experiment)

Executed on 2026-12-13 before committing `caller-v2` tag and prior to any model runs on the 10 pinned cases.

## 1. Full Evidence Quote & Exact Line Verification (check_full_quotes.py)
Verified by searching exact full quote strings in the raw pinned HEAD commit files:

| Case ID | Pinned HEAD Target File | Verified Line | Locked Window (±5) | Full Evidence Quote | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `godot_102513` | `core/io/resource_uid.h` | L52 | L47–L57 | `Mutex mutex;` | MATCH (OK) |
| `driftbench_15` | `bench/score/linemap.py` | L24 | L19–L29 | `if i1 <= index < i2 or (i1 == i2 == index):` | MATCH (OK) |
| `godot_119097` | `editor/scene/3d/gizmos/physics/joint_3d_gizmo_plugin.cpp` | L314 | L309–L319 | `node_body_a->get_global_position()` | MATCH (OK) |
| `godot_123641` | `scene/main/node.cpp` | L3122 | L3117–L3127 | `get_path_to_descendant(original)` | MATCH (OK) |
| `pytorch_197776`| `torch/_dynamo/variables/memory.py` | L39 | L34–L44 | `get_interface_for_device(torch.accelerator.cu...` | MATCH (OK) |
| `flasher_1` | `universal_firmware_flasher.py` | L332 | L327–L337 | `Physical USB-to-Serial adapter not found!...` | MATCH (OK) |
| `strawberry_4685`| `strawberry/channels/handlers/base.py` | L64 | L59–L69 | `self._group_lock = asyncio.Lock()` | MATCH (OK) |
| `conan_20415` | `conan/cli/commands/cache.py` | L172 | L167–L177 | `clean_all_backup_sources = args.backup_source...` | MATCH (OK) |
| `assimp_6955` | `code/PostProcessing/FindDegenerates.cpp` | L149 | L144–L154 | `std::all_of(face.mIndices...` | MATCH (OK) |
| `werkzeug_3113` | `src/werkzeug/sansio/utils.py` | L11 | L6–L16 | `_host_re = re.compile(...` | MATCH (OK) |

*Audit Note:* Short search tokens in draft checks matched earlier file occurrences (e.g. L45 in Flasher). Full quote verification resolved all lines to their true target locations (e.g. L3122 in Godot #123641, L332 in Flasher).

## 2. Leak & Sourcing Verification
- Command: `Get-ChildItem week3_dry_run\blinded_logs | Select-String -Pattern "=== CALLER CONTEXT"` -> 0 matches.
- B-condition Budget Isolation: In `pr_check.py`, `extra_context` is appended *after* `build_context` finishes. The 300,000 character file budget is completely unaffected by extra context, printing zero extra truncation notices to stdout.
- Sourcing Isolation: `--diff-range` reads files strictly via local `source_shas` (`git show <head_ref>:<fn>`), preventing live master drift.

## 3. Environment Invariants
- Python Version: `3.11.5 (tags/v3.11.5:cce6ba9, Aug 24 2023, 14:38:34) [MSC v.1936 64 bit (AMD64)]`
- `mapping.json` SHA256: `7d7b5e13c8ac059c1e6bb0f8165cb044fd8a26f3f62e72504a417b10f28f47a9`
