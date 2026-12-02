# Pre-registration: script-selected rerun of pr-check (Week 2)

Registered before `2026-12-02 18:00 UTC` (21:00 Europe/Istanbul), tagged as `prereg-v1` (commit hash is recorded in git tag `prereg-v1` and the dev.to pre-registration note).
Everything below is fixed before any PR is selected or analysed. This file is not edited after registration. Anything that changes later is listed as a deviation in the results post.

## Question

My four author-confirmed flags all came from PRs I picked by hand. In the controlled rounds I chose the repos and filters, and none of 50 PRs produced a confirmed flag. When a script picks the individual PRs, does the tool still flag anything a human would act on?

## Fixed tool and model

- `pr-check`, frozen at commit `74935d2486a85144387197675ec387c953848811`. The frozen commit is 137 lines ahead of the `v0.1.4` release (in `pr_check.py`) and is not itself a release. Prompt and full-file budget unchanged (40,000 characters per file, 300,000 in total).
- Difference from earlier rounds: Prompt is the v0.1.3 prompt (`verify_evidence()` and `critique_reasoning()` are unchanged; `SYSTEM_PROMPT` sha256: `2c86971c99b57c1febebc0a829a82c1ff26275c8e935b855fac1fe6372bfa46e`, `CRITIQUE_SYSTEM_PROMPT` sha256: `d1f1f902fa091169d519b6a104bf036ba9aed9f7455128c241a2cc605920dbb7`, verified identical between `v0.1.3` and `74935d2`). Across `v0.1.3..74935d2` (7 commits, `pr_check.py` diff: 137 lines in `v0.1.4..74935d2`, 217 total across `v0.1.3..74935d2`), changes were hook/stdin handling, CLI text shown when run outside a git repo, and updating `MODEL_NAME` to `gemini-3.5-flash-lite`. The model matches the C/C++ round (`gemini-3.5-flash-lite`); the earlier Python rounds used `gemini-3.6/3.7/3.8-flash`.
- Model: `gemini-3.5-flash-lite`. Before running, `select_prs.py` verifies `pr_check.py` against `74935d2486a85144387197675ec387c953848811:pr_check.py` via git blob hashes and checks that `MODEL_NAME` equals `gemini-3.5-flash-lite`, writing both into `results.json`. No fallback model.
- If the model is unavailable, I stop the run and record why. I do not switch models.
- No code or prompt changes to `pr_check.py` after registration.

## Selection (`select_prs.py`, tagged in `prereg-v1`)

**Step 1, repos.** Two separate GitHub repository search queries stored verbatim in `select_prs.py`: `language:python` (first 25 results) and `language:cpp` (first 25 results), each with `stars:500..15000`, pushed in the 7 days before registration, sorted by `updated` (deduplicated to up to 50 repos; verified 25 Python + 25 C++). Generated at `2026-12-02T12:02:53.244508+00:00` (about 6 hours before the registration window opening) and stored as `repos.json` inside the registration commit. The 7-day pushed window is counted from that generation timestamp. The script reads directly from `repos.json` during selection. No manual additions or removals.

**Step 2, PRs.** Collected in a single pass only after the window closes (`2026-12-05 18:00 UTC`). The script refuses to run before that time and requires `GITHUB_TOKEN`. On GitHub authenticated rate limits (`429` or `403` rate-limit), the script waits until `X-RateLimit-Reset` / `Retry-After` and retries without counting against retry limits. Transient `5xx`/network errors are retried up to 6 times with exponential backoff. Permanent HTTP errors (`403` non-rate-limit, `404`, `410`, `451`) skip that single repo or PR and log the reason in `excluded_log.json`. If any unrecovered API error aborts collection, partial output is discarded and collection is re-run from scratch. For each repo in `repos.json`, every PR created after `2026-12-02 18:00 UTC` and before `2026-12-05 18:00 UTC`, in any state (open, merged or closed), with no per-repo PR pagination limit. Excluded:

- bot authors and draft PRs
- PRs with `changed_files` over 100 (logged separately as `changed_files_gt_100`)
- PRs touching only docs, lockfiles, or minified frontend assets (case-insensitive): extensions `.md`, `.markdown`, `.rst`, `.adoc`, `.min.js`, `.min.css`, `.map`; exact doc filenames `README.txt`, `LICENSE.txt`, `CHANGELOG.txt`, `AUTHORS.txt`, `CONTRIBUTING.txt`; exact lockfile names `package-lock.json`, `yarn.lock`, `pnpm-lock.yaml`, `poetry.lock`, `pipfile.lock`, `cargo.lock`, `gemfile.lock`, `composer.lock`, `uv.lock`, `flake.lock`; directory prefixes `docs/`, `doc/`
- PRs with fewer than 1 or more than 8 non-ignored changed files, or a diff over 500 lines across non-ignored changed files
- PRs without at least one non-ignored source code file matching `.py`, `.pyi`, `.c`, `.cc`, `.cpp`, `.cxx`, `.h`, or `.hpp`
- PRs I already analysed in earlier rounds (`excluded_prs.json`)

**Step 3, sample.** Qualifying candidates are sorted by PR URL, shuffled with `random.Random(417)`, and iterated in order with a per-repository cap of **at most 2 PRs per repo** until `N = 30` PRs are selected. Selection runs first via `--select-only`, producing `candidates.json`, `excluded_log.json`, and `selected.json` (including `python_sys_version`), which are committed before analysis begins. Accidental re-runs are blocked if selection/result files already exist. Analysis is then executed strictly via `--resume`.

**Seed S.** `417`, given by a reader on dev.to (`https://dev.to/gautamtalksdev/comment/3n3pa`).

**Snapshot.** `pr_check.py --pr` fetches the live PR at execution time rather than pinning a commit SHA. To detect drift, `select_prs.py` records `head_sha` at selection and re-checks it immediately before and after running `pr_check.py`, logging `sha_check` as `ok_same`, `ok_changed`, or `failed`. Any PR whose head SHA changed or whose SHA check failed during execution is marked and reported separately.

**Unauthenticated Rate Limits.** Because the frozen `pr_check.py` queries GitHub without an authentication token (subject to GitHub's 60 requests/hour IP rate limit), `select_prs.py` checks GitHub's unauthenticated `/rate_limit` before dispatching each PR. Measured cost is 2 API calls per PR (file contents are fetched from `raw.githubusercontent.com` and do not consume GitHub REST API quota). The pause threshold is set to `6` (3x measured cost). If remaining unauthenticated requests drop below 6, the runner pauses until the reset timestamp. Consecutive monitor errors are retried every 30 seconds up to 10 times before raising an error. The value is logged per run as `unauth_remaining_before`.

**Too few PRs.** If fewer than 30 qualify, I analyse all of them and report that N. I do not widen the window, the filters or the star range. If fewer than 15 qualify, I publish the result as a pilot, with no rates.

**Different from earlier rounds.** Author public email, project AI policy and merged status are not filters this time. There is no routine contact with authors; the only exception is described below.

## Procedure

- Each PR is run once via frozen `pr_check.py --pr <url>`. Transient Gemini API errors are retried using `pr_check.py`'s built-in 5-attempt backoff, then recorded as failed without any extra script-level retries. Failed PRs are not replaced.
- Full CLI stdout/stderr is saved per PR into `logs/`, and each completed PR appends a line immediately to `results.jsonl`. If a run is interrupted, `--resume` skips all PRs already recorded in `results.jsonl`. An interrupted PR is re-run from scratch on resume. Only its completed run is recorded, and the row carries `resumed_incomplete: true`. Completed PRs are never re-run.
- **Status & Flag definition:** A PR is counted as `clean` only if `"Nothing flagged. Looks clean."` explicitly appears in stdout (and no flag or error is present). Any run printing neither a flag, a clean line, nor a known error is marked `unknown` and reported like `failed` without re-running. Everything printed to stdout as a flag (red/yellow file block) after `verify_evidence()` and `critique_reasoning()` is counted; flags carrying a second-pass critique warning (`Assumes:`) are counted and also marked separately. Individual flags are counted by hand from the saved `logs/` files (since `results.json` tracks PR-level `flagged`/`clean`/`failed`/`unknown`). Flags demoted by `verify_evidence()` move to `Low risk:` and are not printed to stdout or counted.
- Nothing is posted to any PR or issue.

## Outcomes

Each flag gets one label:

- **Dismissed by me.** I read the code and judged it a false alarm. My reasoning is written down.
- **Unresolved.** I could not decide, or the code is unclear.
- **Looks real.** I read the code and could not dismiss it. This is my reading, not a maintainer's confirmation.

Two more measures:

- Flags per PR, and the number of PRs with zero flags.
- 60 days after the run, on `2027-02-03`, whether the flagged lines were later changed in the PR. This is noisy: a change can be unrelated, because no flag is sent to any author.

If a flag looks real after I read it, I follow my earlier rule: one private note to the author only via a publicly listed contact channel on their profile or personal site (if none is public, no contact), never a public comment. That case is reported separately.

## What I will claim, and what I will not

- I report all N PRs, all flags, all failed/unknown runs and the zero-flag PRs. A PR with zero flags is not a PR with no bugs.
- With 0 flags that look real in N PRs, the 95% upper bound on the per-PR rate is about `3/N` (rule of three, about 10% if `N = 30`, higher if `N < 30`). I will state `3/N` explicitly, not a rate.
- If nothing survives my reading, I write "consistent with the earlier 0 of 50". I do not write "the tool does not work".
- If a flag survives, I report it as one case, not as a rate.

## Known weaknesses

- The script removes my choice of individual PRs, not my choice of population. The repo query, the star range and the file limits are still mine.
- The 50-repo pool may include tutorial, list, or config-heavy repositories, as those are not filtered out beyond requiring at least one Python/C++ source file in a PR.
- One labeller, me. One model. Small N.
- Open PRs can change during review, so the outcome of a flag may be fixed by someone else before I look.
- A silent fallback to diff-only (single file raw fetch failure or file size exceeding 40,000 characters) is not visible in stdout logs, though multi-file context budget exhaustion (300,000 characters) prints a truncation notice.