import argparse
import json
import os
import random
import re
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

REG_TIME_ISO = "2026-12-02T18:00:00Z"
CUTOFF_TIME_ISO = "2026-12-05T18:00:00Z"
SEED = 417
TARGET_N = 30
PER_REPO_CAP = 2

EXPECTED_TOOL_COMMIT = "74935d2486a85144387197675ec387c953848811"
EXPECTED_MODEL = "gemini-3.5-flash-lite"

# Ölçülen PR başına maliyet: 2 çağrı. Eşik, en yüksek maliyetin en az 2 katı olarak 6 belirlendi.
UNAUTH_RATE_LIMIT_THRESHOLD = 6

MIN_STARS = 500
MAX_STARS = 15000
REPO_SORT = "updated"
REPOS_PER_LANG = 25

MIN_FILES = 1
MAX_FILES = 8
MAX_DIFF_LINES = 500
MAX_GITHUB_FILES_PAGE = 100

BOT_LOGINS = {"dependabot", "renovate", "github-actions", "pre-commit-ci"}

CODE_EXTENSIONS = (".py", ".pyi", ".c", ".cc", ".cpp", ".cxx", ".h", ".hpp")
IGNORED_EXTENSIONS = (
    ".md", ".markdown", ".rst", ".adoc",
    ".min.js", ".min.css", ".map",
)
IGNORED_FILENAMES = {
    "readme.txt", "license.txt", "changelog.txt",
    "authors.txt", "contributing.txt",
    "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    "poetry.lock", "pipfile.lock", "cargo.lock",
    "gemfile.lock", "composer.lock", "uv.lock", "flake.lock",
}
IGNORED_DIR_PREFIXES = ("docs/", "doc/")

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
PERMANENT_HTTP_CODES = {403, 404, 410, 451}

API_CALL_COUNT = 0
LAST_RATE_LIMIT_REMAINING = None


class GitHubAPIError(RuntimeError):
    def __init__(self, message: str, code: int | None = None):
        super().__init__(message)
        self.code = code


def is_ignored_file(filepath: str) -> bool:
    p = filepath.lower().replace("\\", "/")
    base = p.rsplit("/", 1)[-1]
    if base in IGNORED_FILENAMES:
        return True
    if p.endswith(IGNORED_EXTENSIONS):
        return True
    if p.startswith(IGNORED_DIR_PREFIXES):
        return True
    return False


def is_code_file(filepath: str) -> bool:
    return filepath.lower().endswith(CODE_EXTENSIONS)


def check_unauthenticated_rate_limit(min_required=UNAUTH_RATE_LIMIT_THRESHOLD) -> int:
    """pr_check.py kimliksiz istek attığı için IP başına saatlik 60 limitine tabidir.
    Kalan limit min_required'ın altındaysa reset saatine kadar bekler.
    Hata durumunda 30 saniye bekleyip yeniden dener, 10 ardışık hatada durur."""
    req = urllib.request.Request(
        "https://api.github.com/rate_limit",
        headers={"User-Agent": "pr-check-rate-limit-monitor"},
    )
    consecutive_errors = 0
    while True:
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                core = data.get("resources", {}).get("core", {})
                remaining = core.get("remaining", 60)
                reset_ts = core.get("reset", int(time.time()) + 60)
                consecutive_errors = 0

                if remaining < min_required:
                    wait_s = max(reset_ts - int(time.time()), 5) + 5
                    print(f"\n[Unauthenticated Rate Limit Uyarısı] Kalan kimliksiz limit: {remaining}/{core.get('limit', 60)}.")
                    print(f"pr_check.py'nin 403 almaması için {wait_s} saniye bekleniyor (reset: {reset_ts})...")
                    time.sleep(wait_s)
                    continue

                return remaining
        except Exception as e:
            consecutive_errors += 1
            if consecutive_errors >= 10:
                raise RuntimeError(f"Kimliksiz rate limit kontrolü 10 ardışık denemede başarısız oldu: {e}")
            print(f"[Uyarı] Kimliksiz rate limit kontrol hatası ({consecutive_errors}/10): {e}. 30s bekleniyor...")
            time.sleep(30)


def gh_get(url: str, token: str) -> tuple[dict | list, dict]:
    global API_CALL_COUNT, LAST_RATE_LIMIT_REMAINING
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "pr-check-experiment-runner",
        "Authorization": f"Bearer {token}",
    }

    transient_attempt = 0
    while True:
        API_CALL_COUNT += 1
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                if "x-ratelimit-remaining" in resp_headers:
                    LAST_RATE_LIMIT_REMAINING = resp_headers["x-ratelimit-remaining"]
                data = json.loads(resp.read().decode("utf-8"))
                return data, resp_headers
        except urllib.error.HTTPError as e:
            err_headers = {k.lower(): v for k, v in e.headers.items()} if e.headers else {}
            body = e.read().decode("utf-8", errors="replace")
            if "x-ratelimit-remaining" in err_headers:
                LAST_RATE_LIMIT_REMAINING = err_headers["x-ratelimit-remaining"]

            is_rate_limit = (
                e.code == 429
                or (
                    e.code == 403
                    and (
                        err_headers.get("x-ratelimit-remaining") == "0"
                        or "retry-after" in err_headers
                        or "rate limit" in body.lower()
                    )
                )
            )
            if is_rate_limit:
                wait_s = 60
                if "retry-after" in err_headers:
                    try:
                        wait_s = max(int(err_headers["retry-after"]), 5) + 2
                    except ValueError:
                        pass
                elif "x-ratelimit-reset" in err_headers:
                    try:
                        reset_ts = int(err_headers["x-ratelimit-reset"])
                        wait_s = max(reset_ts - int(time.time()), 5) + 2
                    except ValueError:
                        pass
                print(f"[Rate Limit] {wait_s} saniye bekleniyor (deneme sayacına girmez)...")
                time.sleep(wait_s)
                continue

            if e.code in (500, 502, 503, 504) and transient_attempt < 5:
                wait_s = min(2 ** transient_attempt, 32)
                transient_attempt += 1
                print(f"[GitHub {e.code}] {wait_s}s bekleniyor (deneme {transient_attempt}/6)...")
                time.sleep(wait_s)
                continue

            raise GitHubAPIError(f"GitHub HTTP {e.code} ({url}): {body[:300]}", code=e.code)
        except urllib.error.URLError as e:
            if transient_attempt < 5:
                wait_s = min(2 ** transient_attempt, 32)
                transient_attempt += 1
                print(f"[Ağ hatası] {wait_s}s bekleniyor (deneme {transient_attempt}/6)...")
                time.sleep(wait_s)
                continue
            raise GitHubAPIError(f"Ağ hatası ({url}): {e}")


def parse_iso(dt_str: str) -> datetime:
    return datetime.fromisoformat(dt_str.replace("Z", "+00:00"))


def load_excluded_urls(path: Path) -> set[str]:
    if not path.exists():
        return set()
    data = json.loads(path.read_text(encoding="utf-8"))
    return set(data if isinstance(data, list) else [])


def verify_frozen_tool() -> tuple[str, str, str]:
    local_proc = subprocess.run(
        ["git", "hash-object", "pr_check.py"],
        capture_output=True, text=True, check=True,
    )
    local_blob = local_proc.stdout.strip()

    expected_proc = subprocess.run(
        ["git", "rev-parse", f"{EXPECTED_TOOL_COMMIT}:pr_check.py"],
        capture_output=True, text=True, check=True,
    )
    expected_blob = expected_proc.stdout.strip()

    if local_blob != expected_blob:
        raise RuntimeError(
            f"HATA: pr_check.py dondurulmuş commit ({EXPECTED_TOOL_COMMIT}) ile uyuşmuyor!\n"
            f"Yerel blob: {local_blob}\nBeklenen blob: {expected_blob}"
        )

    pr_check_text = Path("pr_check.py").read_text(encoding="utf-8")
    m = re.search(r'^MODEL_NAME\s*=\s*"([^"]+)"', pr_check_text, re.MULTILINE)
    model_str = m.group(1) if m else ""
    if model_str != EXPECTED_MODEL:
        raise RuntimeError(
            f"HATA: pr_check.py içindeki MODEL_NAME '{model_str}', beklenen '{EXPECTED_MODEL}'!"
        )
    return local_blob, expected_blob, model_str


def fetch_and_save_repos(token: str, repos_path: Path) -> list[dict]:
    now_utc = datetime.now(timezone.utc)
    pushed_after = (now_utc - timedelta(days=7)).strftime("%Y-%m-%d")

    all_repos = []
    seen = set()
    queries = []

    for lang in ("python", "cpp"):
        query = f"language:{lang} stars:{MIN_STARS}..{MAX_STARS} pushed:>={pushed_after}"
        queries.append(query)
        encoded_q = urllib.parse.quote(query)
        url = (
            f"https://api.github.com/search/repositories"
            f"?q={encoded_q}&sort={REPO_SORT}&order=desc&per_page={REPOS_PER_LANG}&page=1"
        )
        data, _ = gh_get(url, token)
        items = data.get("items", [])[:REPOS_PER_LANG]
        for r in items:
            if r["full_name"] not in seen:
                seen.add(r["full_name"])
                all_repos.append({
                    "full_name": r["full_name"],
                    "stars": r["stargazers_count"],
                    "language": r["language"],
                    "pushed_at": r["pushed_at"],
                    "html_url": r["html_url"],
                })

    payload = {
        "fetched_at": now_utc.isoformat(),
        "queries": queries,
        "sort": REPO_SORT,
        "per_language": REPOS_PER_LANG,
        "count": len(all_repos),
        "repos": all_repos,
    }
    repos_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"{len(all_repos)} repo ({REPOS_PER_LANG} Python + {REPOS_PER_LANG} C++) {repos_path} içine kaydedildi.")
    return all_repos


def collect_candidates(
    repos: list[dict],
    reg_dt: datetime,
    cutoff_dt: datetime,
    excluded_urls: set[str],
    token: str,
    out_dir: Path,
) -> list[dict]:
    candidates = []
    skipped_log = []

    for idx, repo in enumerate(repos, 1):
        full_name = repo["full_name"]
        print(f"[{idx}/{len(repos)}] Taranıyor: {full_name}...")
        page = 1
        stop_repo = False

        while not stop_repo:
            url = (
                f"https://api.github.com/repos/{full_name}/pulls"
                f"?state=all&sort=created&direction=desc&per_page=50&page={page}"
            )
            try:
                prs, _ = gh_get(url, token)
            except GitHubAPIError as e:
                if e.code in PERMANENT_HTTP_CODES:
                    skipped_log.append({"repo": full_name, "reason": f"permanent_http_{e.code}"})
                    break
                raise RuntimeError(f"Toplama API hatası ile kesildi ({full_name}): {e}. Kısmi çıktı atılıyor.")

            if not prs:
                break

            for pr in prs:
                created_dt = parse_iso(pr["created_at"])
                if created_dt <= reg_dt:
                    stop_repo = True
                    break
                if created_dt >= cutoff_dt:
                    continue

                pr_url = pr["html_url"]
                if pr_url in excluded_urls:
                    skipped_log.append({"url": pr_url, "reason": "previously_analysed"})
                    continue

                if pr.get("draft"):
                    skipped_log.append({"url": pr_url, "reason": "draft"})
                    continue

                user = pr.get("user") or {}
                login = user.get("login", "")
                if user.get("type") == "Bot" or login.endswith("[bot]") or login.lower() in BOT_LOGINS:
                    skipped_log.append({"url": pr_url, "reason": "bot_author"})
                    continue

                try:
                    pr_detail, _ = gh_get(pr["url"], token)
                    total_changed = pr_detail.get("changed_files", 0)
                    if total_changed < 1:
                        skipped_log.append({"url": pr_url, "reason": "changed_files_0"})
                        continue
                    if total_changed > MAX_GITHUB_FILES_PAGE:
                        skipped_log.append({"url": pr_url, "reason": f"changed_files_gt_{MAX_GITHUB_FILES_PAGE} ({total_changed})"})
                        continue

                    files_data, _ = gh_get(f"{pr['url']}/files?per_page=100", token)
                    non_ignored = [
                        f for f in files_data if not is_ignored_file(f["filename"])
                    ]
                    if not non_ignored:
                        skipped_log.append({"url": pr_url, "reason": "only_ignored_files"})
                        continue

                    if not any(is_code_file(f["filename"]) for f in non_ignored):
                        skipped_log.append({"url": pr_url, "reason": "no_python_or_cpp_source_file"})
                        continue

                    non_ignored_count = len(non_ignored)
                    non_ignored_lines = sum(
                        f.get("additions", 0) + f.get("deletions", 0)
                        for f in non_ignored
                    )

                    if non_ignored_count < MIN_FILES or non_ignored_count > MAX_FILES:
                        skipped_log.append({"url": pr_url, "reason": f"non_ignored_files={non_ignored_count}"})
                        continue
                    if non_ignored_lines > MAX_DIFF_LINES:
                        skipped_log.append({"url": pr_url, "reason": f"non_ignored_lines={non_ignored_lines}"})
                        continue

                    candidates.append({
                        "url": pr_url,
                        "api_url": pr["url"],
                        "repo": full_name,
                        "number": pr["number"],
                        "state": pr["state"],
                        "created_at": pr["created_at"],
                        "head_sha": (pr_detail.get("head") or {}).get("sha", ""),
                        "non_ignored_files": non_ignored_count,
                        "non_ignored_diff_lines": non_ignored_lines,
                        "files": [f["filename"] for f in non_ignored],
                    })
                except GitHubAPIError as e:
                    if e.code in PERMANENT_HTTP_CODES:
                        skipped_log.append({"url": pr_url, "reason": f"permanent_http_{e.code}"})
                        continue
                    raise RuntimeError(f"PR detay API hatası ile kesildi ({pr_url}): {e}. Kısmi çıktı atılıyor.")

            page += 1
            time.sleep(0.15)

    candidates.sort(key=lambda x: x["url"])
    (out_dir / "candidates.json").write_text(
        json.dumps({"count": len(candidates), "candidates": candidates}, indent=2),
        encoding="utf-8",
    )
    (out_dir / "excluded_log.json").write_text(
        json.dumps({"count": len(skipped_log), "skipped": skipped_log}, indent=2),
        encoding="utf-8",
    )
    return candidates


def select_with_repo_cap(candidates: list[dict], seed: int, target_n: int, cap: int, out_dir: Path) -> list[dict]:
    rng = random.Random(seed)
    shuffled = list(candidates)
    rng.shuffle(shuffled)

    selected = []
    repo_counts = {}
    cap_skipped = []

    for item in shuffled:
        repo = item["repo"]
        if repo_counts.get(repo, 0) >= cap:
            cap_skipped.append({"url": item["url"], "repo": repo, "reason": "per_repo_cap"})
            continue
        selected.append(item)
        repo_counts[repo] = repo_counts.get(repo, 0) + 1
        if len(selected) >= target_n:
            break

    (out_dir / "selected.json").write_text(
        json.dumps({
            "python_sys_version": sys.version,
            "seed": seed,
            "n_requested": target_n,
            "per_repo_cap": cap,
            "n_selected": len(selected),
            "selected": selected,
            "cap_skipped": cap_skipped,
        }, indent=2),
        encoding="utf-8",
    )
    return selected


def load_jsonl_results(jsonl_path: Path) -> list[dict]:
    if not jsonl_path.exists():
        return []
    rows = []
    for line in jsonl_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def run_pr_check_batch(
    selected: list[dict],
    token: str,
    out_dir: Path,
    local_blob: str,
    expected_blob: str,
    model_str: str,
) -> list[dict]:
    logs_dir = out_dir / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = out_dir / "results.jsonl"

    existing_rows = load_jsonl_results(jsonl_path)
    completed_urls = {r["url"] for r in existing_rows}

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"

    for idx, item in enumerate(selected, 1):
        url = item["url"]
        safe_name = f"{idx:02d}_{item['repo'].replace('/', '_')}_{item['number']}.txt"
        log_file = logs_dir / safe_name
        started_marker = logs_dir / f"{idx:02d}_{item['repo'].replace('/', '_')}_{item['number']}.started"

        if url in completed_urls:
            print(f"[{idx}/{len(selected)}] Zaten tamamlandı (--resume ile atlanıyor): {url}")
            continue

        resumed_incomplete = bool(started_marker.exists() or log_file.exists())
        started_marker.touch()
        print(f"\n=== [{idx}/{len(selected)}] Analiz ediliyor: {url} ===")

        # pr_check.py'nin kimliksiz kotasını kontrol et (ölçülen maliyet: 2, eşik: 6)
        unauth_rem = check_unauthenticated_rate_limit(min_required=UNAUTH_RATE_LIMIT_THRESHOLD)

        sha_before = item["head_sha"]
        sha_at_run = ""
        sha_after = ""
        sha_check_ok = True

        try:
            pr_now, _ = gh_get(item["api_url"], token)
            sha_at_run = (pr_now.get("head") or {}).get("sha", "")
        except Exception:
            sha_check_ok = False

        cmd = [sys.executable, "pr_check.py", "--pr", url]
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        raw_out = ANSI_RE.sub("", (proc.stdout or "") + "\n" + (proc.stderr or "")).strip()
        print(raw_out)

        try:
            pr_post, _ = gh_get(item["api_url"], token)
            sha_after = (pr_post.get("head") or {}).get("sha", "")
        except Exception:
            sha_check_ok = False

        if not sha_check_ok or not sha_at_run or not sha_after:
            sha_check = "failed"
            sha_changed = None
        elif sha_at_run != sha_before or sha_after != sha_before:
            sha_check = "ok_changed"
            sha_changed = True
        else:
            sha_check = "ok_same"
            sha_changed = False

        log_file.write_text(raw_out, encoding="utf-8")

        failed = (
            proc.returncode not in (0, 1)
            or "Gemini API unavailable" in raw_out
            or "Gemini API error" in raw_out
            or "Could not parse model response" in raw_out
            or "GitHub API error" in raw_out
            or "No files changed" in raw_out
        )
        flagged = "worth a second look" in raw_out
        explicit_clean = "Nothing flagged. Looks clean." in raw_out

        if failed:
            status = "failed"
        elif flagged:
            status = "flagged"
        elif explicit_clean:
            status = "clean"
        else:
            status = "unknown"

        row = {
            "index": idx,
            "url": url,
            "repo": item["repo"],
            "model": model_str,
            "head_sha_selected": sha_before,
            "head_sha_at_run": sha_after,
            "sha_check": sha_check,
            "sha_changed": sha_changed,
            "unauth_remaining_before": unauth_rem,
            "non_ignored_files": item["non_ignored_files"],
            "non_ignored_diff_lines": item["non_ignored_diff_lines"],
            "status": status,
            "has_critique_warning": "Assumes:" in raw_out,
            "context_budget_truncated": "Large PR: sent full file content" in raw_out,
            "resumed_incomplete": resumed_incomplete,
            "log_file": safe_name,
        }

        with jsonl_path.open("a", encoding="utf-8") as jf:
            jf.write(json.dumps(row) + "\n")
            jf.flush()

        if started_marker.exists():
            started_marker.unlink()

        existing_rows.append(row)
        completed_urls.add(url)
        time.sleep(1.0)

    (out_dir / "results.json").write_text(
        json.dumps({
            "tool_commit": EXPECTED_TOOL_COMMIT,
            "local_pr_check_blob": local_blob,
            "expected_pr_check_blob": expected_blob,
            "model": model_str,
            "python_sys_version": sys.version,
            "count": len(existing_rows),
            "results": existing_rows,
        }, indent=2),
        encoding="utf-8",
    )
    return existing_rows


def main():
    global API_CALL_COUNT, LAST_RATE_LIMIT_REMAINING

    parser = argparse.ArgumentParser(description="Pre-registered PR selector & runner.")
    parser.add_argument("--fetch-repos", action="store_true", help="Kayıt commit'i öncesi repos.json üretir.")
    parser.add_argument("--select-only", action="store_true", help="Aday PR'ları toplar, seçer ve kaydeder; analiz çalıştırmaz.")
    parser.add_argument("--resume", action="store_true", help="Mevcut selected.json üzerinden analizi çalıştırır veya yarım kalanı sürdürür.")
    parser.add_argument("--out-dir", type=str, default="experiment_run", help="Çıktı klasörü")
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        print("HATA: GITHUB_TOKEN ayarlı değil. Oran sınırına takılmamak için zorunludur.")
        sys.exit(1)

    repos_path = Path("repos.json")
    if args.fetch_repos:
        fetch_and_save_repos(token, repos_path)
        return

    if not args.resume and not args.select_only:
        parser.print_help()
        return

    out_dir = Path(args.out_dir)

    # Kazara üzerine yazma koruması
    if args.select_only:
        sel_check = out_dir / "selected.json"
        res_check = out_dir / "results.jsonl"
        if sel_check.exists() or res_check.exists():
            print(f"HATA: '{out_dir}' içinde zaten selected.json veya results.jsonl mevcut!")
            print("Örneklemin bozulmaması için üzerine yazma engellendi.")
            print("Mevcut seçimi çalıştırmak için --resume kullanın veya farklı bir --out-dir belirtin.")
            sys.exit(1)

    local_blob, expected_blob, model_str = verify_frozen_tool()
    out_dir.mkdir(parents=True, exist_ok=True)

    # Başlangıç rate-limit ölçümü
    rl_start, _ = gh_get("https://api.github.com/rate_limit", token)
    start_rem = rl_start["resources"]["core"]["remaining"]
    print(f"Başlangıç X-RateLimit-Remaining (Token): {start_rem}")

    if args.resume:
        sel_file = out_dir / "selected.json"
        if not sel_file.exists():
            print(f"HATA: --resume için {sel_file} bulunamadı. Önce --select-only çalıştırılmalıdır.")
            sys.exit(1)
        selected = json.loads(sel_file.read_text(encoding="utf-8"))["selected"]
        print(f"--resume modu: {len(selected)} seçili PR üzerinden analiz başlatılıyor/sürdürülüyor...")
        run_pr_check_batch(selected, token, out_dir, local_blob, expected_blob, model_str)
    else:
        now_utc = datetime.now(timezone.utc)
        cutoff_dt = parse_iso(CUTOFF_TIME_ISO)

        if now_utc < cutoff_dt:
            print(f"HATA: Pencere henüz kapanmadı! Şu an UTC: {now_utc.isoformat()}, kesim: {CUTOFF_TIME_ISO}")
            sys.exit(1)

        if not repos_path.exists():
            print("HATA: repos.json bulunamadı. Kayıt commit'indeki repos.json kullanılmalıdır.")
            sys.exit(1)

        reg_dt = parse_iso(REG_TIME_ISO)
        repos = json.loads(repos_path.read_text(encoding="utf-8"))["repos"]
        excluded_urls = load_excluded_urls(Path("excluded_prs.json"))

        print(f"1. Adım: {len(repos)} kayıtlı repodan aday PR'lar toplanıyor...")
        candidates = collect_candidates(repos, reg_dt, cutoff_dt, excluded_urls, token, out_dir)
        print(f"   Toplam {len(candidates)} aday candidates.json içine kaydedildi.")

        selected = select_with_repo_cap(candidates, SEED, TARGET_N, PER_REPO_CAP, out_dir)
        print(f"2. Adım: Seed={SEED} ve repo başına max {PER_REPO_CAP} sınırıyla {len(selected)} PR selected.json içine kaydedildi.")

        print("\n[--select-only tamamlandı] Seçim dosyaları kaydedildi. Şimdi candidates.json, excluded_log.json ve selected.json dosyalarını commit'leyebilirsiniz.")
        print("Analizi başlatmak için: python select_prs.py --resume --out-dir", args.out_dir)

    rl_end, _ = gh_get("https://api.github.com/rate_limit", token)
    end_rem = rl_end["resources"]["core"]["remaining"]
    print(f"\nToplam select_prs.py API çağrısı: {API_CALL_COUNT} | Bitiş X-RateLimit-Remaining: {end_rem}")


if __name__ == "__main__":
    main()