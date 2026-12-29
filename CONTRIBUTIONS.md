# Open-Source Contributions Log (Week 4 — Dec 2026)

Logged on 2026-12-19. Success criteria were sealed prior to opening the PR (tests green before/after, mutation check caught disabled path, no production code modified; merge or maintainer response is not treated as the success criterion).

## Target 1: `microsoft/apm#7182` (Part of `#3450`)
- **PR URL:** https://github.com/microsoft/apm/pull/7182
- **Opened:** `2026-12-19T13:10:55Z`
- **Scope:** `tests/unit/commands/test_deps_cli_branch_coverage.py` (`TestShowScopeDeps.test_insecure_only_fallback_text`, L288–304) — added `capsys` assertions for rendered fallback text, removed placeholder comment, no production code modified.
- **Verification:** `ruff check` passed; `pytest tests/unit/commands/test_deps_cli_branch_coverage.py` `27 passed`; mutation check (`return` at `# Fallback text table` in `src/apm_cli/commands/deps/cli.py`) failed the updated test; `pytest tests/unit/commands -n auto` `1390 passed` (`2` `--plugin` Click failures reproduced on unmodified `main`, `5` `test_lock_only_ref_display.py` failures occurred when the `1.0.0` update notice printed before JSON and did not re-occur on `main`).
- **Ping Policy (sealed 2026-12-19):** No repeated pings. At most one polite reminder after **14 days** (`2027-01-02`) if there is no maintainer response.
- **Maintainer Status Log:**
  - `2026-12-19T13:10:55Z`: PR opened; Copilot flagged URL substring check (`2026-12-19T13:14:02Z`, CodeQL convention).
  - `2026-12-20T17:06:49Z`: Maintainer `danielmeppiel` approved #3450 scope and requested `urllib.parse` check on the 16-char truncated Origin cell.
  - `2026-12-22`: Pushed commit `723e203` (`18:59:29 UTC`) updating `test_insecure_only_fallback_text` with `urlparse` (`scheme == 'http'`, `hostname == 'bad.examp'`). Local checks: `27 passed in 1.22s`; URL-specific mutation (`wrong.examp`) failed with `AssertionError: assert 'wrong.examp' == 'bad.examp'`. Replied on review thread (left open for maintainer to resolve).
  - `2026-12-24`: **Merged** into `microsoft:main` at `2026-12-24T07:41:29Z` (commit `fc2dd0e` via merge train PR `#7790` (`train(1.0.2): L1 contributor train (10 members)`), `122 of 127 checks passed`). Maintainer `danielmeppiel` resolved the review thread, added `Issue: Refs #3450` / `Human scope-approval comment` to the PR body for landing checks, re-triggered CI, and commented: "Merged, thank you Spacexcx, and congratulations on your first merged PR here. The insecure-only fallback message is now tested for its actual text, so a change to it cannot slip through unnoticed."

## Dropped / Non-Selected Candidates (Week 4 Log)
*Observation:* Open issues in active popular repositories are claimed or closed rapidly. Under the sealed Week 4 rule (max 3 fresh Python candidates for Target 2, deadline 2026-12-21), search stopped at 3 inspected candidates and Week 4 closed cleanly at 1 PR.

- `mosaico-labs/mosaico#1505` — dropped (already assigned).
- `repowise-dev/repowise#7503` — dropped (claimed in comments on 2026-12-17 before start).
- `google/adk-python#3676` — dropped (closed and assigned on direct issue check).
- `TheAlgorithms/Python#14045` — dropped (closed PR on direct issue check).
- `converge-ai-labs/agent-foundation#2031` — skipped (cross-component RTL/localization proposal, not a small bug/test).
- `shuxiachai/academic-commercialization-agent#1130` — skipped (Chinese punctuation/typography spacing).
- `3441293738/creatorhub#58` — skipped (Chinese FAQ/troubleshooting notice).

## Upcoming Scheduled Dates (Sealed)
- **2027-01-02 (Closed 2026-12-22):** Earliest polite ping on `microsoft/apm#7182` if silent — closed because maintainer responded on 2026-12-20.
- **2027-01-20:** Latest start date for drafting Week 5 recall set pre-registration.
- **2027-01-31:** Latest freeze date for Week 5 known-defect recall set pre-registration (must be frozen before inspecting Week 2 60-day outcomes).
- **2027-02-03:** Week 2 60-day line-change check.

## Window 2: Second Contribution Search (Sealed Pre-Search — 2026-12-29 to 2027-01-05)
- **Window & Cap:** `2026-12-29` to `2027-01-05` (max 3 fresh Python candidates inspected; if none qualify, search closes without altering Week 4 results).
- **Schedule Priority:** Must not delay the `2027-01-20` Week 5 pre-registration draft start (even if a Window 2 PR remains open).
- **Selection Rules:** Maintainer activity within 30 days, `CONTRIBUTING.md` & AI policy read/followed, locally hand-verified, zero `pr-check` advertising, pre-claim & open-PR check required, max 1 PR per repo (excluding `microsoft/apm`).
- **Success Criterion (Sealed Pre-Search):** Locally reproduced bug or mutation-verified test (no production behavior change for test/doc PRs); merge or maintainer reply is not treated as the success criterion.
- **Scope & Evidence Note:** A single merge (`microsoft/apm#7182`) is one instance, not evidence that a method works. Any README mention of contributions is deferred until after `2027-01-05` in a separate section starting with `"Independent of pr-check; not evidence about the tool."`

### Window 2 Candidates Inspected (2026-12-29)
1. `Lumen-Labs/brainapi2#223` (`566★`, pushed `2026-12-29`, `CONTRIBUTING.md` read, `Assignees: []`, `Comments: 0`, `Open PRs: []`) — **Dropped:** Manual TUI/Docker quickstart testing across WSL/Ubuntu/Apple Silicon, not a single-file `<30`-line Python code/test PR.
2. `Dodaios/Dodaios#2738` (`524★`, pushed `2026-12-29`, `.github/CONTRIBUTING.md` read, `Assignees: []`, `Comments: 0`, `Open PRs: []`) — **Selected:** Direct unit tests for pure Python helpers `split_fork` and `clean_vendor_session` (`tests/unit/agent_chat/test_thread_sessions.py`), single file, `<30` lines diff, no production code change.
3. `martian56/redcell#576` (`557★`, pushed `2026-12-29`, `CONTRIBUTING.md` read, `Assignees: []`, `Comments: 0`, `Open PRs: []`) — **Dropped:** Broad multi-module Kali/red-team test suite request (5 subsystems), exceeds single-file `<30`-line scope.

## Target 2: `Dodaios/Dodaios#2789` (Fixes `#2738`)
- **PR URL:** https://github.com/Dodaios/Dodaios/pull/2789
- **Opened:** `2026-12-29T18:27:10Z`
- **Claim Comment:** Posted `2026-12-29` (~`18:17–18:18 UTC`) prior to coding.
- **Scope Check:** `tests/unit/agent_chat/test_thread_sessions.py` (`test_split_fork` and `test_clean_vendor_session`) — `1 file changed, 17 insertions(+)` (within `<30`-line rule; no production code modified; no `pr-check` mention; short AI-assistance note included).
- **Verification:** `ruff check` passed; `pytest tests/unit/agent_chat/test_thread_sessions.py -q` -> `15 passed, 2 warnings in 10.03s`. Mutation 1 (`split_fork` dropping `or None`) -> `AssertionError: assert (None, '') == (None, None)`. Mutation 2 (`clean_vendor_session` bypassing `_UUID_RUNNERS`) -> `Failed: DID NOT RAISE ValueError`. Mutation 3 (`clean_vendor_session` removing `.strip()`) -> `ValueError: That is not a valid session id.` (`1 failed, 14 deselected in 1.54s`).
- **Ping Policy:** At most one polite reminder after **14 days** (`2027-01-12`) if silent; will not delay the `2027-01-20` Week 5 draft start.
- **Maintainer Status Log:**
  - `2026-12-29T18:27:10Z`: PR opened (awaiting review).
