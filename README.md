# pr-check

> **Project Status (Dec 2026):** `pr-check` was frozen as an end-user product at `v0.1.3`/`v0.1.4` (Nov 2026). It is currently used as a fixed measurement tool for pre-registered empirical studies on AI diff review. Read the Evidence Ledger below before installing.

## Evidence Ledger (What the Studies Show — and Do Not Show)

| Study | Claim (Observed Result) | Scope | Evidence & Data | What is NOT Claimed |
| :--- | :--- | :--- | :--- | :--- |
| **Post 1: 79 PRs & Blind Test** ([dev.to](https://dev.to/spacexcx/i-ran-an-ai-diff-reviewer-on-79-real-pull-requests-4-bugs-maintainers-fixed-all-in-the-first-29-4a43)) | 4 flags fixed by maintainers (author acknowledged or changed code) came from the 14 hand-picked live PRs within the first 29 PRs (`15` tuning `0` fixed + `14` live `4` fixed); `0` fixes across the next `50` filtered PRs (`40` Python + `10` C/C++). Separate `5`-case past-regression check caught `4/5` on first pass. | `79` PRs (`15` tuning on `gemini-1.5-flash`/`v0.1`, `14` live on `gemini-3.6-flash`/`v0.1.1`, `40` Python + `10` C++ filtered); single runs; `n=5` regression anecdote. | [`cases_context.csv`](cases_context.csv) (includes dead-link note on `2b2c4fc`) | Does not claim general bug-detection rates on random PRs, `"80% recall"`, nor that `gemini-3.5-flash-lite` reproduces those 4 catches. |
| **Post 2: 11-Case Context Sort** ([dev.to](https://dev.to/spacexcx/what-context-did-each-of-my-11-cases-actually-need-sorting-an-ai-reviewers-results-by-hand-2lpo)) | Hand-sorted 10 in-scope cases (+1 out-of-scope) by needed context and corrected earlier `"diff-only"` note (`From v0.1.0 onward`, `pr-check` sends diff + full changed files up to `40k`/file, `300k` total). | `11` post-hoc hand-labeled cases (outcomes known, non-blinded) across mixed tool versions (`v0.1`–`v0.1.3`). | [`cases_context.csv`](cases_context.csv) | Not an independent measurement or explanation of why `0/50` occurred. |
| **Week 2: 30 Script-Picked PRs** ([dev.to](https://dev.to/spacexcx/i-let-a-script-pick-30-pull-requests-my-ai-diff-reviewer-flagged-3-i-judged-none-of-them-real-36po)) | On 30 PRs sampled from 50 active repos (`950` candidates in `candidates.json`, seed `417`, `gemini-3.5-flash-lite`), `27` passed clean, `3` flagged, `0` judged real. **Provisional until `2027-02-03` 60-day line check.** | `500–15,000` stars, 1–8 code files, `<500` diff lines, Dec 2–5 2026; single human labeler. | [`PREREGISTRATION.md`](PREREGISTRATION.md) (`prereg-v1`), [`select_prs.py`](select_prs.py), [`experiment_run/`](experiment_run/) | `~10%` (rule-of-three 95% upper bound) applies only to the per-PR **"real flag"** rate; the `27` clean PRs were unlabelled, so this is NOT a bug rate or recall bound. Does not claim clean PRs have no bugs; provisional until `2027-02-03`. |
| **Week 3: 60-Run Caller Pilot** ([dev.to](https://dev.to/spacexcx/i-tested-caller-context-in-60-condition-blinded-runs-baseline-did-not-reproduce-2-of-3-past-8o5)) | Baseline A (`--diff-range`, `gemini-3.5-flash-lite`) did not reproduce 2 of 3 past catches whose target quotes appeared as `+/-` lines in the reconstructed diff (`driftbench#15` `0/3`, `godot#119097` `0/3`), reproducing `1/3` (`pytorch#197776` `3/3`) and `1/4` overall (`godot#123641` original quote absent from diff). On the two `A>0` informative cases: `pytorch#197776` dropped `3/3 → 0/3`, `assimp#6955` stayed `3/3 → 3/3`. Control `conan#20415` swung `1/3 → 2/3`. | Exploratory Pilot; scope narrowed via `ADDENDUM_WEEK3.md` (`caller-v2`) after `--prepare-only` left 3 cases empty; 10 historical cases × 2 conditions × 3 trials (`60` runs); naive hunk-header `git grep` extractor; condition-blinded only; `N=2` effective A/B test. | [`PREREGISTRATION_WEEK3.md`](PREREGISTRATION_WEEK3.md)[^1], [`ADDENDUM_WEEK3.md`](ADDENDUM_WEEK3.md), [`PRE_RUN_CHECKS.md`](PRE_RUN_CHECKS.md), [`blinded_evaluations.json`](blinded_evaluations.json), [`WEEK3_RESULTS.md`](WEEK3_RESULTS.md) | Neither supports nor refutes caller-context theory overall; **does not show the original catches were spurious or unreliable** (model, prompt, reconstructed input, and stochasticity are confounded); `p = 0.10` (two-sided Fisher) is not statistically significant; raw JSON not saved, so unknown whether Condition B `Low risk:` on PyTorch came from primary model or `verify_evidence()` demotion; `--pr` vs `--diff-range` equivalence not performed. |

[^1]: Reader name and occupation in `PREREGISTRATION_WEEK3.md` were replaced with `"a reader"` on `main` for privacy; git history (including `caller-v1`) retains the original.

---

- **Field-tested on real open PRs:** Caught a `difflib` line-mapping opcode bug in `rigour-labs/driftbench` ([fixed and merged in PR #26](https://github.com/rigour-labs/driftbench/pull/26) with attribution).
> **Windows Note:** The `.exe` is an unsigned open-source binary, so Windows SmartScreen will show a warning on first run (*"More info" → "Run anyway"*). Setup takes ~1 minute (+2-3 minutes if you need to create a free Gemini API key).

Unlike generic LLM wrappers, pr-check enforces a strict programmatic evidence-grounding layer (every risk flag requires an exact diff quote verified in code) followed by an adversarial second pass that isolates unverified external type assumptions. Runs 100% locally via git pre-push hook.

A local, private pre-push code review assistant. It reads your outgoing git commits (or a public GitHub PR URL), sends diffs plus full file context to Gemini for risk analysis, and flags which files carry real risk before you push.

**Never writes to GitHub or posts comments on PRs.** In `--pr` mode, it only reads public diffs via the GitHub API. 

Check Google's current data retention policy for the free tier before pointing this at anything sensitive.

---

## Quickstart (Try it in 2 minutes)

### Windows (No Python required)
1. Download `pr-check-windows-x64.zip` from [Releases](https://github.com/Spacexcx/pr-check/releases) and extract `pr-check.exe`.
2. Open terminal in any git repository and run:
   ```cmd
   pr-check.exe --install-hook
That's it! Every time you type git push, your outgoing commits are automatically verified.
Clean code passes silently.
High-confidence verified risks intercept the push.
Bypass anytime with: git push --no-verify
(Linux / macOS users can run python3 pr_check.py --install-hook with zero dependencies).
Why
Automated AI bot comments on GitHub PRs are broadly considered spam by maintainers. This tool exists to give you private feedback before you push — the one point in the loop where a human is still genuinely willing to be interrupted — instead of adding noise to public PR threads.
Every flag requires an exact quote from the added/removed lines of the diff as evidence. If the model can't point to a real line supporting its reasoning, the flag is demoted automatically.
Installation & Setup
Standalone Executable (Windows)
Download pr-check-windows-x64.zip from Releases, extract pr-check.exe, and drop it anywhere in your PATH.
From Source (Linux / macOS / Windows)
Requirements: Python 3.8+ and git.
Standard library only — no pip install required:
code
Bash
git clone https://github.com/Spacexcx/pr-check.git
cd pr-check
python3 pr_check.py --help
API Key (Free, No Credit Card)
Get a free Gemini API key at aistudio.google.com.
Interactive: Run the tool once; it will prompt and save locally to ~/.pr_check_key.
Command Line: Pass --key "AIza...".
Environment: export GEMINI_API_KEY="AIza..." or $env:GEMINI_API_KEY="AIza...".
Usage
code
Bash
# Automated Git Hook (Recommended)
pr-check.exe --install-hook

# Manual Checks
pr-check.exe                       # analyze unstaged + staged local changes
pr-check.exe --staged              # only staged changes
pr-check.exe --pr <url>            # analyze a public GitHub PR without cloning
Example Output
When a change is safe:
code
Text
Prevents crashes on invalid rendering_method settings by defaulting to Forward+ renderer.

Low risk: servers/rendering/renderer_rd/renderer_compositor_rd.cpp
Nothing flagged. Looks clean.
When a file warrants a closer look:
code
Text
🟡 modules/gdscript/language_server/gdscript_text_document.cpp
   Alters thread synchronization by deferring script reloading to the main thread.
   ↳ "callable_mp(this, &GDScriptTextDocument::reload_script).call_deferred(scr);"

1 file(s) worth a second look before you push.
How It Works (Epistemic Risk Gate)
Exact Outgoing Diffs: In hook mode, reads Git's stdin ref stream (<remote_sha>..<local_sha>) to inspect the exact commits being pushed. Reads file contents directly from the pushed commit SHA via git show, preventing uncommitted working-tree edits from contaminating the context.
Context Building: Combines the diff with full file contents (capped at 300,000 characters) to catch contradictions between modified logic and docstrings/signatures above or below the diff hunk.
Evidence Grounding: Programmatically checks that every reported evidence_quote matches a changed diff line verbatim. Any flag failing this is demoted immediately.
Adversarial Critique Pass: For remaining flagged files, a second pass isolates unverified assumptions about outside libraries/types (e.g. assuming a mutex type is non-recursive).
If an unverified outside assumption is detected, the risk is demoted to medium (warns the user without blocking git push).
Only high-confidence, fully self-contained risks block the push.
Graceful Fail-Open: If the Gemini API experiences downtime (503), rate limits, or network drops, pr-check prints a warning but allows the push to proceed. You are never trapped by third-party downtime.
