import argparse
import hashlib
import json
import os
import random
import re
import shutil
import stat
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

PR_CHECK_PATH = Path("pr_check.py").resolve()
EXPECTED_MODEL = "gemini-3.5-flash-lite"

# 8 Aralık'ta dosya sayısı ve alıntı sadakati doğrulanan 10 tarihsel vaka
CASES = [
    {"id": "godot_102513", "repo": "godotengine/godot", "pr": 102513, "base": "36d90c73a8", "head": "9457666bbaab0eebaedf0d6c8cc9e214bc18ed83"},
    {"id": "driftbench_15", "repo": "rigour-labs/driftbench", "pr": 15, "base": "ec8e2eb240", "head": "0aee37b119d94e220af6cc588c6575765894d60b"},
    {"id": "godot_119097", "repo": "godotengine/godot", "pr": 119097, "base": "320e818469", "head": "813e2cb59dfa12ed166c1c82ad081b754ed35c29"},
    {"id": "godot_123641", "repo": "godotengine/godot", "pr": 123641, "base": "e2b4246929", "head": "61faeb535c98832a89bd2e0fbde451dc82bb415c"},
    {"id": "pytorch_197776", "repo": "pytorch/pytorch", "pr": 197776, "base": "cf8577d42b", "head": "ffdfe4e4844644dc6a04aecc4fc7d3f44cb088c7"},
    {"id": "flasher_1", "repo": "obadanaseer04-netizen/Universal-Firmware-Flasher-Tool", "pr": 1, "base": "0e66d1ec12", "head": "46a583908263efff74a1c085cb056596dad996a8"},
    {"id": "strawberry_4685", "repo": "strawberry-graphql/strawberry", "pr": 4685, "base": "9be32f784b", "head": "00c7e7a5fc7034027b1abca39494a300f9fd8e0f"},
    {"id": "conan_20415", "repo": "conan-io/conan", "pr": 20415, "base": "c6e27e773a", "head": "2a1ebf823ba8f759255db874f175991e27bf3cf4"},
    {"id": "assimp_6955", "repo": "assimp/assimp", "pr": 6955, "base": "c3f68d29c4", "head": "7b1784e2e6504989194710781e2924dbb191a1e1"},
    {"id": "werkzeug_3113", "repo": "pallets/werkzeug", "pr": 3113, "base": "eb8f217bfb", "head": "de546be7144cd6d12d088393c2d1975f5ab23700"},
]

# Boru hattı testi için 3 vaka dışı PR (30 Kasım dry-run PR'ları)
DRY_RUN_PRS = [
    {"id": "dry_Nokse22_high_tide_457", "repo": "Nokse22/high-tide", "pr": 457, "base": "main", "head": "pull/457/head"},
    {"id": "dry_wsollers_appsec_review_55", "repo": "wsollers/appsec-review", "pr": 55, "base": "main", "head": "pull/55/head"},
    {"id": "dry_smilinTux_skcapstone_901", "repo": "smilinTux/skcapstone", "pr": 901, "base": "master", "head": "pull/901/head"},
]

IGNORE_SYMS = {
    "if", "for", "while", "switch", "catch", "sizeof", "return", "void",
    "bool", "int", "float", "double", "char", "auto", "std", "all_of",
    "any_of", "none_of", "EXPECT_EQ", "EXPECT_TRUE", "ASSERT_TRUE", "TEST", "TEST_F",
}
IGNORE_DIRS = ("contrib/", "third_party/", "vendor/", "external/", "test/", "tests/", "test_")
MAX_CALLER_HITS = 5
MAX_CALLER_CONTEXT_CHARS = 50_000
CONTEXT_HALF_WINDOW = 30
ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


def on_rm_error(func, path, exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def resolve_full_shas(repo, short_base, short_head):
    token = os.environ.get("GITHUB_TOKEN", "")

    def gh(u):
        h = {"Accept": "application/vnd.github+json", "User-Agent": "caller-exp"}
        if token:
            h["Authorization"] = f"Bearer {token}"
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=20).read().decode())

    b = gh(f"https://api.github.com/repos/{repo}/commits/{short_base}")["sha"]
    hd = gh(f"https://api.github.com/repos/{repo}/commits/{short_head}")["sha"]
    return b, hd


def get_dry_run_cases():
    token = os.environ.get("GITHUB_TOKEN", "")

    def gh(u):
        h = {"Accept": "application/vnd.github+json", "User-Agent": "caller-exp"}
        if token:
            h["Authorization"] = f"Bearer {token}"
        return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers=h), timeout=20).read().decode())

    out = []
    for item in DRY_RUN_PRS:
        repo = item["repo"]
        num = item["pr"]
        pr = gh(f"https://api.github.com/repos/{repo}/pulls/{num}")
        commits = gh(f"https://api.github.com/repos/{repo}/pulls/{num}/commits?per_page=100")
        first_c = commits[0]["sha"]
        base_sha = gh(f"https://api.github.com/repos/{repo}/commits/{first_c}")["parents"][0]["sha"]
        out.append({
            "id": item["id"],
            "repo": repo,
            "pr": num,
            "base": base_sha,
            "head": pr["head"]["sha"],
        })

    return out


def extract_caller_context(work_dir, base, head):
    diff_proc = subprocess.run(
        ["git", "diff", f"{base}..{head}"],
        cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    diff_text = diff_proc.stdout

    changed_functions = []
    seen_funcs = set()
    hunks_without_header = 0

    for line in diff_text.splitlines():
        if line.startswith("@@"):
            parts = line.split("@@")
            header_right = parts[2].strip() if len(parts) >= 3 else ""
            m = re.search(
                r"\b([A-Za-z_][A-Za-z0-9_]*::[A-Za-z_][A-Za-z0-9_]*|[A-Za-z_][A-Za-z0-9_]*)\s*\(",
                header_right,
            )
            if not m:
                hunks_without_header += 1
                continue

            raw_name = m.group(1).split("::")[-1]

            if raw_name in IGNORE_SYMS or len(raw_name) <= 3:
                hunks_without_header += 1
                continue

            if raw_name not in seen_funcs:
                seen_funcs.add(raw_name)
                changed_functions.append(raw_name)

    changed_files = set(
        subprocess.run(
            ["git", "diff", "--name-only", f"{base}..{head}"],
            cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace",
        ).stdout.strip().splitlines()
    )

    all_hits = []
    timeouts = []

    for fn_name in sorted(changed_functions):
        try:
            grep_res = subprocess.run(
                ["git", "grep", "-n", "-F", f"{fn_name}(", head],
                cwd=work_dir,
                capture_output=True,
                text=True,
                timeout=10,
                encoding="utf-8",
                errors="replace",
            )

        except subprocess.TimeoutExpired:
            print(f"    [!] Grep zaman asimi ({fn_name}) - atlandi.")
            timeouts.append(fn_name)
            continue

        if grep_res.returncode != 0:
            continue

        for hit_line in grep_res.stdout.splitlines():
            # Format: <head>:<path>:<line>:<code...>
            parts = hit_line.split(":", 3)

            if len(parts) < 4:
                continue

            file_path_str = parts[1].replace("\\", "/")
            lno = int(parts[2]) if parts[2].isdigit() else 0
            code_line = parts[3].strip()

            if file_path_str in changed_files:
                continue

            if any(file_path_str.startswith(ign) or f"/{ign}" in file_path_str for ign in IGNORE_DIRS):
                continue

            if code_line.startswith("//") or code_line.startswith("/*") or code_line.startswith("*"):
                continue

            all_hits.append((file_path_str, lno, fn_name))

    # Dosya yoluna göre alfabetik, sonra satır numarası; ilk 5 çağrı
    all_hits.sort(key=lambda x: (x[0], x[1], x[2]))
    selected_hits = all_hits[:MAX_CALLER_HITS]

    caller_blocks = []
    total_chars = 0
    truncated_by_budget = 0

    for fn, lno, fn_name in selected_hits:
        show_res = subprocess.run(
            ["git", "show", f"{head}:{fn}"],
            cwd=work_dir, capture_output=True, text=True, encoding="utf-8", errors="replace",
        )

        if show_res.returncode != 0:
            continue

        lines = show_res.stdout.splitlines()
        start = max(0, lno - 1 - CONTEXT_HALF_WINDOW)
        end = min(len(lines), lno + CONTEXT_HALF_WINDOW)

        snippet = "\n".join(f"{i+1:4d} | {lines[i]}" for i in range(start, end))
        block = f"=== CALLER CONTEXT: {fn}:{lno} (matches '{fn_name}(') ===\n{snippet}"

        if total_chars + len(block) > MAX_CALLER_CONTEXT_CHARS:
            truncated_by_budget += 1
            continue

        caller_blocks.append(block)
        total_chars += len(block) + 2

    log_info = {
        "changed_functions": changed_functions,
        "hunks_without_func_header": hunks_without_header,
        "total_filtered_hits": len(all_hits),
        "selected_hits": [{"file": f, "line": l, "symbol": s} for f, l, s in selected_hits],
        "included_blocks": len(caller_blocks),
        "truncated_by_50k_cap": truncated_by_budget,
        "caller_chars": total_chars,
        "timeouts": timeouts,
    }

    caller_context = "\n\n".join(caller_blocks)

    log_info["empty_context"] = (
        log_info["included_blocks"] == 0 or not caller_context.strip()
    )

    return caller_context, log_info


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_single_trial(case, condition, trial_idx, run_id, case_dir, caller_ctx_file, out_dir):
    dump_file = out_dir / "inputs" / f"{run_id}.txt"

    cmd = [
        sys.executable,
        str(PR_CHECK_PATH),
        "--diff-range", f"{case['base']}..{case['head']}",
        "--dump-input", str(dump_file.resolve()),
    ]

    if condition == "caller" and caller_ctx_file and caller_ctx_file.exists():
        cmd.extend(["--extra-context", str(caller_ctx_file.resolve())])

    env = os.environ.copy()
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    proc = subprocess.run(
        cmd,
        cwd=case_dir,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )

    raw_out = ANSI_RE.sub("", (proc.stdout or "") + "\n" + (proc.stderr or "")).strip()

    # Körlenmiş log: sadece case/pr ve araç çıktısı (A/B bilgisi gizli)
    blind_log = out_dir / "blinded_logs" / f"{run_id}.txt"
    blind_text = f"RUN_ID: {run_id}\nREPO: {case['repo']}#{case['pr']}\n\n{raw_out}"
    blind_log.write_text(blind_text, encoding="utf-8")

    input_hash = sha256_file(dump_file) if dump_file.exists() else ""
    input_len = len(dump_file.read_text(encoding="utf-8", errors="replace")) if dump_file.exists() else 0

    flagged = "worth a second look" in raw_out
    clean = "Nothing flagged. Looks clean." in raw_out

    failed = (
        proc.returncode not in (0, 1)
        or "Gemini API unavailable" in raw_out
        or "Gemini API error" in raw_out
        or "Could not parse model response" in raw_out
    )

    status = "failed" if failed else ("flagged" if flagged else ("clean" if clean else "unknown"))

    return {
        "run_id": run_id,
        "case_id": case["id"],
        "repo": case["repo"],
        "pr": case["pr"],
        "condition": condition,
        "trial": trial_idx,
        "model": EXPECTED_MODEL,
        "status": status,
        "has_critique_warning": "Assumes:" in raw_out,
        "input_len": input_len,
        "input_sha256": input_hash,
    }


def main():
    parser = argparse.ArgumentParser(description="Week 3 Blinded Caller Context Experiment Runner")
    parser.add_argument("--dry-run", action="store_true", help="3 vaka disi PR uzerinde boru hattini dener.")
    parser.add_argument("--prepare-only", action="store_true", help="Sadece kosu plani (mapping) ve caller baglamlarini hazirlar.")
    parser.add_argument("--run", action="store_true", help="Planlanan tum kör kosulari calistirir (--resume uyumlu).")
    parser.add_argument("--seed", type=int, default=417, help="Körleme siralama tohumu")
    parser.add_argument("--out-dir", type=str, default="week3_run", help="Cikti klasoru")
    args = parser.parse_args()

    out_dir = Path(args.out_dir if not args.dry_run else "week3_dry_run")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "blinded_logs").mkdir(exist_ok=True)
    (out_dir / "inputs").mkdir(exist_ok=True)

    mapping_path = out_dir / "mapping.json"
    results_path = out_dir / "results_caller.jsonl"
    callers_log_path = out_dir / "callers_log.json"

    if args.dry_run:
        cases = get_dry_run_cases()
        trials_count = 1

    else:
        cases = []

        for c in CASES:
            b, h = resolve_full_shas(c["repo"], c["base"], c["head"])
            cases.append({**c, "base": b, "head": h})

        trials_count = 3

    # Körlenmiş çalışma sırası oluştur (veya mevcut mapping.json'u koru)
    if mapping_path.exists():
        schedule = json.loads(mapping_path.read_text(encoding="utf-8"))["runs"]

    else:
        raw_runs = []

        for c in cases:
            for cond in ("baseline", "caller"):
                for t in range(1, trials_count + 1):
                    raw_runs.append({"case_id": c["id"], "condition": cond, "trial": t})

        rng = random.Random(args.seed)
        rng.shuffle(raw_runs)

        schedule = []

        for idx, r in enumerate(raw_runs, 1):
            token_hex = f"{rng.getrandbits(32):08x}"

            schedule.append({
                "order": idx,
                "run_id": f"run_{idx:02d}_{token_hex}",
                **r,
            })

        mapping_path.write_text(
            json.dumps({"seed": args.seed, "runs": schedule}, indent=2),
            encoding="utf-8",
        )

    completed_ids = set()

    if results_path.exists():
        minimal_rows = []

        for line in results_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                old_result = json.loads(line)

                minimal_result = {
                    "run_id": old_result["run_id"],
                    "status": old_result["status"],
                    "input_sha256": old_result["input_sha256"],
                }

                completed_ids.add(minimal_result["run_id"])
                minimal_rows.append(json.dumps(minimal_result))

        results_path.write_text(
            "".join(row + "\n" for row in minimal_rows),
            encoding="utf-8",
        )

    if not args.dry_run and not args.run and not args.prepare_only:
        parser.print_help()
        return

    work_root = Path("tmp_caller_repos")

    if work_root.exists():
        shutil.rmtree(work_root, onerror=on_rm_error)

    work_root.mkdir()

    try:
        case_map = {c["id"]: c for c in cases}
        callers_log = {}

        ctx_dir = out_dir / "caller_contexts"
        ctx_dir.mkdir(exist_ok=True)

        # Her vaka icin repoyu cek ve caller baglamini hazirla
        fetched_dirs = {}

        for idx, c in enumerate(cases, 1):
            print(f"[{idx}/{len(cases)}] Fetch & Caller Cikarimi: {c['id']} ({c['repo']}#{c['pr']})")

            cdir = work_root / c["id"]
            cdir.mkdir()

            subprocess.run(["git", "init", "-q"], cwd=cdir, check=True)

            subprocess.run(
                [
                    "git", "-c", "protocol.version=2", "fetch",
                    "-q", "--depth", "1",
                    f"https://github.com/{c['repo']}.git",
                    c["base"], c["head"],
                ],
                cwd=cdir,
                check=True,
            )

            caller_txt, c_info = extract_caller_context(cdir, c["base"], c["head"])

            ctx_file = ctx_dir / f"{c['id']}.txt"

            if caller_txt:
                ctx_file.write_text(caller_txt, encoding="utf-8")

            # Hash, dosyaya yazilan UTF-8 icerikle aynidir; bos baglamda
            # bos bayt dizisinin SHA256 ozeti kaydedilir.
            c_info["context_sha256"] = hashlib.sha256(
                caller_txt.encode("utf-8")
            ).hexdigest()

            callers_log[c["id"]] = c_info
            fetched_dirs[c["id"]] = (cdir, ctx_file)

        callers_log_path.write_text(
            json.dumps(callers_log, indent=2),
            encoding="utf-8",
        )

        if args.prepare_only:
            print("Hazirlik tamamlandi.")
            return

        # Körlenmiş sırada çalıştır
        for item in schedule:
            rid = item["run_id"]

            if rid in completed_ids:
                print(f"Atlandi (zaten tamamlandi): {rid}")
                continue

            c = case_map[item["case_id"]]
            cdir, ctx_file = fetched_dirs[c["id"]]

            print(f"[{item['order']}/{len(schedule)}] Kosuluyor: {rid}...")

            res = run_single_trial(
                c,
                item["condition"],
                item["trial"],
                rid,
                cdir,
                ctx_file,
                out_dir,
            )

            print(f"  -> status={res['status']}")

            # Sonuc dosyasi kosul/vaka eslemesini aciga cikarmayan minimal
            # alanlarla sinirli tutulur.
            blind_result = {
                "run_id": rid,
                "status": res["status"],
                "input_sha256": res["input_sha256"],
            }

            with results_path.open("a", encoding="utf-8") as jf:
                jf.write(json.dumps(blind_result) + "\n")
                jf.flush()

            time.sleep(1.0)

    finally:
        shutil.rmtree(work_root, onerror=on_rm_error)
        print("\nTamamlandi, gecici repo klasorleri temizlendi.")


if __name__ == "__main__":
    main()