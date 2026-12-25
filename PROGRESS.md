# Progress log

Dated, append-only record of what the team actually did. Updated **at least weekly** and never
rewritten into a final-week summary. Newest entry on top.

Every entry records: what was completed · who contributed · experiments and results · design
changes · obstacles · fixes · links to commits / issues / PRs.

## Log

### 2026-12-25 — Waiting on Aakash: goal-source switch + candidate comparison panel

- **Done:** added `--goal-source {structured,text}` to the runner: `text` hands the policy
  `goal_from_text(instruction_text)` only, so it will pick up parser part 2 automatically; the
  default stays `structured` (upper bound) for now. Results and the summary record the source. The
  policy now carries product titles for selected and rejected candidates; the UI evidence shows one
  **Candidate comparison** matrix (all checked candidates × every constraint, ✓/✗, status
  pending/selected/rejected) instead of separate selected-checks and rejected tables.
- **Contributors:** Weican Ye.
- **Experiments / results:** 67 tests collected; 62 non-`tmp_path` tests pass here; `ruff check .`
  clean. AppTest drove the custom-text flow: the comparison panel renders, confirm →
  `checklist success=True`, no exceptions.
- **Blocked:** no branch from Aakash yet on parser part 2 / checker; text-mode numbers wait for
  those fields.
- **Next:** review and merge his branch; flip the default to `text` and rerun the 10-task pilot; then
  the 40-task evaluation once Mohammed's task set exists.

### 2026-12-24 — L5 fresh-clone reproduction passes

- **Done:** a fresh clone of `main` (`X:\_verify\ShopNavigator`) in the webshop conda env: `check_env.py`
  all PASS, `python -m pytest -q` green, reactive baseline (`--goals 10 --seed 42`) gave
  **success=10.0%, mean_reward=0.2445, mean_steps=5.20, violations=49**, and
  `scripts/compare_runs.py` printed `identical: 10 tasks — same success, reward, violations,
  actions`. Recorded in the v0.1 test plan (L5 row + acceptance checkbox), CHANGELOG and plan.
- **Contributors:** Weican Ye.
- **Next:** the remaining v0.1 acceptance blocker is the constraint-checker test set (≥15 tests) from
  Aakash; then tag `v0.1`.

### 2026-12-24 — Config loader, hard step/time caps, status docs

- **Done:** implemented `config.load_settings` (reads `configs/default.yaml`, applies
  `SHOPNAV_MAX_STEPS` / `SHOPNAV_TIMEOUT_SECONDS` / `SHOPNAV_POLICY`, fails loudly on missing or
  non-positive caps and on navigation-whitelist drift). The runner and UI now pass the config caps
  into `ConstraintAwarePolicy`; the policy enforces the wall-clock timeout and reports
  `step budget reached` / `time budget reached` as stop reasons. Added `--config`, `--max-steps`
  and `--timeout-seconds` to the runner. PyYAML added to `requirements-webshop.txt` and to
  `check_env`; README, CHANGELOG and the UI sidebar show the caps.
- **Contributors:** Weican Ye.
- **Experiments / results:** 63 tests collected; 58 non-`tmp_path` tests pass here; `ruff check .`
  clean. Real-env rerun not done yet — the webshop env needs `pip install pyyaml` (it previously
  had no PyYAML).
- **Design changes:** config is the single source for `max_steps` / `timeout_seconds`; CLI flags and
  `SHOPNAV_*` override it.
- **Next:** Aakash's parser part 2 and checker; then `--goal-source text`, UI auto-fill and the
  40-task evaluation.

### 2026-12-24 — UI: custom-text goal entry (SN-005, partial)

- **Done:** added a **Custom text** goal source to the Streamlit UI: a typed sentence goes through
  `parse_goal` (budget + labelled options), the checklist stays editable, and product type /
  attributes can be typed in until parser part 2 fills them. New adapter
  `agent/goal_source.py::goal_from_text` reads `product_type`/`attributes` with `getattr`, so it
  picks them up when `Checklist` gains them. Custom goals run in a fresh simulator session and are
  judged by the checklist verdict (the simulator reward belongs to its own random goal); replay is
  offered only for WebShop goals. Also widened the budget widget to 1,000,000 (no-price goals) and
  made the `candidate_ok` step column text (pyarrow mixed-type warning).
- **Contributors:** Weican Ye.
- **Experiments / results:** AppTest (Streamlit's test harness, real webshop env) drove the whole
  flow: connect → Custom text → Parse goal → fill product type + 5 attributes → Run agent →
  confirm purchase → "checklist success=True", no exceptions. 55 tests collected; 50 non-`tmp_path`
  tests pass here; `ruff check .` clean.
- **Design changes:** `goal_from_text` is the first piece of the text-only mode; the UI uses it
  instead of the simulator's structured goal for custom sentences.
- **Obstacles:** parser part 1 leaves the product type and required attributes inside `description`;
  the UI user fills them by hand for now.
- **Next:** parser part 2 (Aakash); then UI auto-fill and runner `--goal-source text`.

### 2026-12-24 — Plan: Aakash's next task (parser part 2)

- **Done:** recorded SN-002 part 2 in [docs/plan.md](docs/plan.md) and [BACKLOG.md](BACKLOG.md):
  split the description into `product_type` + required `attributes` (example: "Find me wash cold,
  machine wash women's suiting & blazers with button closure, polyester spandex, long sleeve …" →
  type "women's suiting & blazers", attributes ["wash cold", "machine wash", "button closure",
  "polyester spandex", "long sleeve"]), and add tests using **real WebShop goal strings** (attributes
  before/after the product type, the "for" form, missing budget, options). Done when 15 real goals
  parse 10/10.
- **Next:** Aakash implements part 2 and its tests; then Weican adds `--goal-source text` to the
  runner and re-runs the 10-task pilot.

### 2026-12-23 — Parser review and evaluation fairness (Aakash's point)

- **Done:** ran `parse_goal` against all 6,910 WebShop goals (`scripts/verify_parser.py`): budget
  **0 mismatches**; 15 goals have no price text (budget `None`, listed as `missing` — correct);
  options **0 mismatches** after whitespace normalisation, the 30 raw differences are non-breaking
  spaces in colour names. Parser review: handles "with" inside the description, never guesses a
  missing budget, tests are clean. Gaps: product type and required attributes are not split out of
  the description yet, `preferred` stays empty, the description is lowercased.
- **Fairness:** Aakash is right that the policy reads the simulator's structured goal fields
  (`query`, `attributes`, `goal_options`, `price_upper`) from `store.goal()`. All of these also
  appear in `instruction_text` (the query phrase verbatim in 415/415 instruction bodies) and we never
  use the target `asin`/`name` — so it is not answer leakage, but it does bypass the parser: the 90%
  is a *structured-goal upper bound*. Feasibility check for a text-only parser: removing the catalog
  query phrase from the description and splitting the rest on commas / `with` / `for` / `and`
  recovers the hidden attribute list exactly for **415/415** instructions.
- **Plan:** headline evaluation passes only `instruction_text` → `parse_goal` → checklist (product
  type, attributes, options, budget); the structured-goal run stays as an ablation labelled
  *oracle parse*; the reactive baseline uses the same parsed checklist. Parser part 2 is Aakash's;
  then Weican adds `--goal-source text` to the runner.
- **Contributors:** Weican Ye (review), Aakash Reddy (parser).
- **Next:** Aakash's parser part 2 (product type + attributes, tests on real instructions), then
  re-run the 10-task pilot in text mode.

### 2026-12-23 — Merge `aakash/constraint-parser`; branch review

- **Done:** reviewed the two open branches. `aakash/constraint-parser` adds one commit `bd95e41`
  (budget regex + labelled-option parsing, 4 new tests) on top of the old main; merged into `main`
  with merge commit `31bb16b` (no conflicts). `Lane-a/action-names-and-doc-fixes` has **no commits**
  ahead of `main` — nothing to merge. Backlog/plan statuses updated for SN-002/004/005/006.
- **Contributors:** Aakash Reddy (parser), Weican Ye (review + merge).
- **Experiments / results:** 52 tests collected; 47 non-`tmp_path` tests pass here, `ruff check .`
  clean. On a normal machine all 52 should pass.
- **Review notes:** parser handles `… price lower than N dollars` and `label: value` options,
  keeps `description`; "with" inside the description is handled by lookahead. Still open:
  required attributes from the description, soft preferences, and `constraints/checklist.check`
  (still a stub) — so `product_verdict` in the policy stays for now.
- **Next:** push `main`; when the checker lands, swap `product_verdict` for `checklist.check` and
  connect the UI's free-text goal to `parse_goal`.

### 2026-12-23 — Evidence panel: per-constraint check table

- **Done:** the step table's `passes` cell was filled only on `open_product` rows (it is the whole
  candidate verdict, not a per-constraint result), so a passing task showed a single `True`.
  `product_verdict` now returns `checks` — one `{constraint, ok}` entry per goal attribute, goal
  option and the price cap — and the UI renders "Constraint checks for the selected candidate" as a
  table; the step column is renamed `candidate_ok` so its meaning is clear.
- **Contributors:** Weican Ye.
- **Experiments / results:** task 327's product now shows 3 attributes + 2 options + price, all
  `True`; tests pass (43 non-tmp) and ruff is clean.
- **Next:** rerun the UI; Aakash's checker will replace `product_verdict` and feed the same table.

### 2026-12-23 — UI dependency: pyarrow 26 refuses NumPy 1.26

- **Done:** the UI failed at `st.dataframe` with `pyarrow requires NumPy 2.0 or newer, found
  1.26.4`. pyarrow 26 (Oct 2026) dropped NumPy 1.x; its wheel declares no numpy dependency, so pip
  installed it silently beside numpy 1.26.4 — which gym 0.26 / spaCy 3.7 need. Pinned `pyarrow<25`
  in the `ui` extra and documented the install command in the README.
- **Contributors:** Weican Ye.
- **Experiments / results:** cause confirmed by the traceback and the pyarrow 26 release note; not
  reproducible in this sandbox (no Streamlit in the webshop env). Fix on the user's machine:
  `pip install "pyarrow<25"` inside the `webshop` env, then restart `streamlit run app.py`.
- **Design changes:** `pyproject.toml` `ui = ["streamlit>=1.40", "pyarrow<25"]`.
- **Next:** rerun the UI flow; then Aakash's parser/checker integration.

### 2026-12-23 — Streamlit UI shell (SN-005)

- **Done:** implemented the Streamlit UI (`app.py` → `src/shopnavigator/ui/app.py`): sidebar
  connection to the WebShop checkout; goal chosen by index; editable constraint checklist
  (attributes, options, budget); run with `constraint_aware` or `reactive`; evidence tables of every
  step and rejected candidate; *confirm before simulated purchase* via
  `ConstraintAwarePolicy(confirm_before_buy=True)` and a **Confirm simulated purchase** button;
  per-run replay through `tracing.replay`. Added the `ui` extra (`streamlit>=1.40`) to
  `pyproject.toml` and a UI section to the README.
- **Contributors:** Weican Ye.
- **Experiments / results:** `streamlit run app.py --server.headless true` boots (Local URL printed,
  Uvicorn on port 8502); the module imports without streamlit installed. Suite now collects **48
  tests**; 43 non-tmp tests pass here, `ruff check .` clean. The UI still needs one run against the
  real store from the user's machine.
- **Design changes:** the policy gained `confirm_before_buy`; the UI uses the same `Store` / policy /
  tracing code as the CLI, no duplicated logic.
- **Obstacles:** Streamlit is not installed in the `webshop` env yet — `pip install streamlit` before
  `streamlit run app.py`.
- **Next:** free-text goal once Aakash's parser lands; swap `product_verdict` for his checker; then
  the 40-task comparison.

### 2026-12-23 — Name fix; trace and replay (SN-006)

- **Done:** corrected the teammate name to **Aakash** in every document (README, proposal,
  team-and-roles, plan, BACKLOG, PROGRESS); implemented trace saving and replay. The runner now
  writes one trace file per task (`runs/<out>/traces/task-<goal>.json`); `tracing.replay()` resets the
  store to the goal index and re-issues every recorded action; `scripts/replay_run.py --results …
  --task …` compares recorded and replayed reward. The old `record_step` stub is replaced by
  `save_trace` / `load_trace` / `replay`.
- **Contributors:** Weican Ye.
- **Experiments / results:** replayed task 327 from a 3-task run: recorded reward 1.0 → replayed 1.0,
  `replay matches the trace`. Full suite collects **47 tests** (42 pass in this sandbox; the 4 BM25
  and 1 save/load tests need `tmp_path`, which the sandbox's temp ACL blocks — they pass on a normal
  machine); `ruff check .` clean.
- **Design changes:** replay dispatches `search` / `open_product` / `select_option` / `add_to_cart`
  / `go_back` / `next_page` by step name; the goal index is stored as the run's `task`.
- **Obstacles:** none.
- **Next:** the UI shell (goal entry → checklist → comparison → cart review).

### 2026-12-21 — Two success verdicts: upstream reward and checklist

- **Done:** the runner now reports `checklist_success` next to upstream `success`. The
  constraint-aware policy attaches its per-product verdict to the result, and `metrics.summarize`
  computes the share of tasks whose final product satisfies every hard constraint on the same
  simulator state. Upstream code is not patched.
- **Contributors:** Weican Ye.
- **Experiments / results:** 10 goals, seed 42 — upstream success **90.0%** (task 2233 tops out at
  0.8 because of the upstream option-reward quirk), **checklist success 100.0%**, mean reward 0.9800,
  mean steps 39.50. This separates "our constraint model did its job" from "the upstream scorer
  agreed".
- **Design changes:** metrics row renamed to *Task success (upstream)* plus *Checklist success* in
  [docs/evaluation-plan.md](docs/evaluation-plan.md).
- **Next:** use both columns in the comparison table; then trace/replay and UI.

### 2026-12-21 — Constraint-aware policy reaches 90% vs 10% reactive

- **Done:** three fixes after the first `constraint_aware` run (50% success, mean 0.6675):
  1. option matching prefers an exact value, then the best fuzzy one (`xx-large` had been answered
     with `x-large` because it came first in the list);
  2. `go_back` / `next_page` are recorded as steps, so the reported step count matches the actions
     performed (mean steps 15.8 → 37.8);
  3. added query reformulation: if the goal's query yields no passing candidate, search again with its
     attributes and option values. Tasks 6684 and 875 have no target in the first 50 hits of the
     original query; the reformulated query finds them at rank 4–8.
  Budget is 260 steps and 50 candidates per query.
- **Contributors:** Weican Ye.
- **Experiments / results:** 10 goals, seed 42: **success 90%**, mean reward **0.9800**, mean steps
  **39.50**, 1 violation. Reactive baseline on the same tasks: 10%, 0.2445, 5.20 steps. Task 2233
  stays at 0.8 because of an upstream reward quirk (goal options are passed as dict items; the
  purchased colour `christmasgoo1729` normalises to `christmas`, the goal tuple does not) — recorded
  in [docs/limitations.md](docs/limitations.md).
- **Design changes:** at most two queries per task; exact-first option match; every environment
  action is a trace step.
- **Obstacles:** the length-50 result list is the ceiling for retrieval; goals whose target is ranked
  lower remain unsolvable by this policy.
- **Fixes:** step accounting, option choice, query recall.
- **Links:** commit pending.
- **Next:** trace/replay and the UI; re-run the 40-task comparison once Aakash's checker lands.

### 2026-12-21 — Constraint-aware run: two policy bugs found and fixed

- **Done:** first `constraint_aware` run (10 goals, seed 42) gave 1/10 success, mean reward 0.1000,
  10.40 steps — no better than reactive. Inspecting `runs/v0.2/results.json` plus the code found two
  causes: (1) after a rejected candidate the policy called `back_to_search()` — the *Back to Search*
  link resets the session to the home page, so every later candidate was "opened" from the home page
  (invalid). Replaced with `go_back()` (`< Prev`, item page → results page) and added `next_page()`
  so all 50 results can be scanned. (2) option matching was exact, while WebShop's option reward is
  fuzzy (`token_set_ratio > 85`); fixed, and the policy now clicks the product's own matching option
  value instead of the goal's string.
- **Contributors:** Weican Ye.
- **Experiments / results:** local suite (non-BM25) 37 passed; ruff clean. Re-run on the real
  environment pending.
- **Design changes:** whitelist gained `go_back` and `next_page` (actions.py, Store, config yaml);
  `ConstraintAwarePolicy` now scans up to 40 candidates / 60 environment steps.
- **Obstacles:** none.
- **Fixes:** wrong "back" target; strict option matching.
- **Links:** commit pending.
- **Next:** rerun `--policy constraint_aware`, compare with reactive, then trace/replay and the UI.

### 2026-12-21 — v0.2 start: constraint-aware policy

- **Done:** implemented `ConstraintAwarePolicy` (SN-004) in
  `src/shopnavigator/agent/policy.py`: one search, then for each candidate open the product page and
  check the goal's hard constraints (attributes with the same fuzzy rule as WebShop's reward, option
  values, and the sampled price via a new `Store.price()`); buy the first candidate that passes, or
  stop and report the best candidate's unmet constraints. Registered as `--policy constraint_aware`
  in the evaluation runner.
- **Contributors:** Weican Ye (policy, `Store.price`, runner wiring, tests).
- **Experiments / results:** 6 new tests with a fake store (verdict rules, skip bad candidate and buy
  the good one, stop when nothing passes, empty search); local suite green (36 non-BM25 tests; the
  BM25 tests exercise `tmp_path` and are blocked by this sandbox's temp ACLs). `ruff check .` clean.
  **No real-env comparison run yet.**
- **Design changes:** the policy matches attributes/options/price on the observed product page; this
  duplicates the core of `constraints/checklist.py`, which Aakash owns — swap the helpers for his
  checker once it lands (tracked in [docs/plan.md](docs/plan.md)).
- **Obstacles:** Aakash's parser/checker tests are still open; the policy does not depend on them yet.
- **Fixes:** none.
- **Links:** commit pending.
- **Next:** run the 10-goal comparison (`--policy reactive` vs `--policy constraint_aware`), then the
  UI shell and trace/replay.

### 2026-12-21 — Repository review; action-name fix and doc corrections (lane A)

- **Done:** reviewed the whole repository against `docs/team-and-roles.md` and prepared small fixes
  as one patch (not committed yet): the action name `back` vs `back_to_search` mismatch fixed with
  `simulator/actions.py` as the single source and `validate()` implemented; `configs/default.yaml`
  now says `small-1000`; stale "Python 3.8" lines in README, `architecture.md` and `env-setup.md`
  corrected; BACKLOG owners and statuses filled in.
- **Contributors:** Mohammed Parvez (review and patch, prepared with Claude as assistant).
- **Experiments / results:** `ruff check .` clean; **34 tests pass** (was 20) on Python 3.13 in a
  sandbox — CI on 3.11 still has to confirm. The baseline was **not** re-run on this change.
- **Design changes:** the allowed actions live only in `simulator/actions.py`; `Store.ACTIONS` and
  the config whitelist must match it (a test enforces this).
- **Obstacles:** none in the repository. Scope question: the professor said real results are not
  required and the project should follow the upstream WebShop repository as a simulation, so the
  need for a curated 10-task set, held-out tasks and the 40-task evaluation must be confirmed.
- **Fixes:** the L5 row in `docs/v0.1-test-plan.md` now matches the 2026-12-14 entry.
- **Links:** commit pending.
- **Next:** confirm the scope with the professor and the team; reproduce the environment and the
  baseline on Mohammed's machine with `docs/run-guide.md` and log the numbers here.

### 2026-12-14 — L5 reproducibility passes; run guide for teammates

- **Done:** re-ran the baseline into `runs/v0.1b/` and compared it with `runs/v0.1/`:
  `compare_runs.py` printed `identical: 10 tasks — same success, reward, violations, actions`
  (1/10 success, mean reward 0.2445, mean steps 5.20, 49 violations). Wrote
  [docs/run-guide.md](docs/run-guide.md) — from a fresh machine to a baseline number, with the common
  failure table — and pointed the README quick start at it.
- **Contributors:** Weican Ye (run guide, README).
- **Experiments / results:** two runs with the same seed on the same machine and data hashes are
  identical task by task. A fresh-clone run is still open (same machine so far).
- **Design changes:** none.
- **Obstacles:** none.
- **Fixes:** README no longer describes the pre-v0.1 `venv`/`streamlit` path as the primary setup.
- **Links:** commit pending.
- **Next:** Mohammed and Aakash reproduce the environment from the run guide; then the constraint
  model and the curated 10-task set.

### 2026-12-14 — First reactive-baseline numbers (L4)

- **Done:** ran the reactive baseline over 10 seed-sampled goals:
  `python scripts/run_baseline.py --webshop-home … --goals 10 --seed 42 --out runs/v0.1`.
  Added `compare_runs` plus `scripts/compare_runs.py` for the L5 reproducibility check (ignores
  timings, compares task set, success, reward, violations and action sequence).
- **Contributors:** Weican Ye (runner, compare tool).
- **Experiments / results:** **1/10 success** (task 3, reward 1.0000), **mean reward 0.2445**,
  mean steps 5.20, **49 violations**, 0.84 s. Per-task rewards: 0.1000, 0.0600, 1.0000, 0.0000,
  0.5000, 0.2857, 0.0167, 0.3750, 0.0167, 0.0909. One full success proves the pipeline can win; the
  spread is what a policy without constraint checking produces.
- **Design changes:** none.
- **Obstacles:** `gym` 0.26 prints a "unmaintained / NumPy 2.0" banner on every run — harmless with
  numpy 1.26.4; mention it in the report so it is not mistaken for an error.
- **Fixes:** none.
- **Links:** `runs/v0.1/results.json` (git-ignored); commit pending.
- **Next:** L5 (rerun + `compare_runs.py`), then the curated 10-task set (Mohammed) and the constraint
  model (Aakash); tag `v0.1` once the acceptance checklist passes.

### 2026-12-14 — Reactive baseline policy and L4 runner

- **Done:** `src/shopnavigator/agent/policy.py` now has the B1 `ReactivePolicy` (search the goal's
  query → open the first result → click whatever goal options exist → buy, recording a step per
  action); `src/shopnavigator/evaluation/metrics.py` implements `summarize` and
  `constraint_violations`; `runner.py` samples N goals deterministically by seed (or takes an explicit
  task list with `goal_index`), runs the policy, prints one row per task and writes
  `runs/<out>/results.json`; `scripts/run_baseline.py` keeps the package-install-free entry point.
- **Contributors:** Weican Ye (policy, metrics, runner, tests).
- **Experiments / results:** 4 new tests (fake store + metrics); full local suite **19 passed**. No
  real-env batch run yet — the `--sweep` of 2026-12-14 already showed reward 1.0 is reachable for one
  goal while the first-result path scores 0.444.
- **Design changes:** success is hard-coded as `reward >= 0.999`; violations are derived from the
  simulator reward breakdown (`r_att`, `r_option`, `r_price`), not from text.
- **Obstacles:** none.
- **Fixes:** L4 no longer raises `NotImplementedError`.
- **Links:** commit pending.
- **Next:** run `scripts/run_baseline.py --goals 10 --seed 42`, record the table in PROGRESS, then the
  curated 10-task set (Mohammed) and the constraint model (Aakash).

### 2026-12-14 — Store adapter and L3 demo script

- **Done:** replaced the `NotImplementedError` stubs that blocked L3:
  `src/shopnavigator/simulator/store.py` is now a real adapter over `WebAgentTextEnv`
  (`search` / `open_product` / `select_option` / `add_to_cart` / `back_to_search`, a `Snapshot` per
  action with page, text, clickables, ASINs, product, chosen options, reward, `verbose_info`);
  `scripts/run_demo.py` runs one task end to end (seed picks the goal, `--goal` pins a substring,
  `--query` overrides the search keywords) and prints the evidence breakdown.
- **Contributors:** Weican Ye (adapter, demo, tests).
- **Experiments / results:** 6 new Store tests with a fake environment; full local suite **15 passed**
  (BM25 4, compat 3, Store 6, smoke 2). First real-env run of `run_demo.py` (2026-12-14): seed 42
  selects a jumpsuit goal, the reactive first-result path buys a swimsuit and scores **reward 0.4444**
  (2/6 attributes, 1/2 options, price ok) — a partial result is the expected *baseline* outcome, not
  an error; `--sweep` was added to buy every visible result and report the best reachable reward.
- **Design changes:** the agent keeps the text-mode observation; the adapter reads structured details
  from simulator state (`env.server.product_item_dict`, `user_sessions[session]`) and exposes the
  reward breakdown as evidence. Invalid actions (target not clickable) are rejected without stepping.
- **Obstacles:** none.
- **Fixes:** L3 no longer raises `NotImplementedError`.
- **Links:** commit pending.
- **Next:** run `python scripts/run_demo.py --webshop-home … --seed 42` on the real env, then the
  10-task set and the reactive baseline.

### 2026-12-14 — Proposal v1.0 and the v0.1 test plan

- **Done:** completed [docs/proposal.md](docs/proposal.md) — personas with real WebShop-format
  instructions, FR-14/15, NFR-9/10, three-system baseline definition (B0 direct LLM / B1 reactive /
  ours) with the `reward >= 0.999` success rule, milestone dates, expanded risk register. Added
  [docs/v0.1-test-plan.md](docs/v0.1-test-plan.md): six test layers (L0–L5), the 10-task baseline
  command, reproducibility procedure, acceptance checklist and failure playbook. Fixed the stale
  "Python 3.8" line in the dataset section (now 3.11 + BM25 shim, matching what was verified on
  2026-12-07). Replaced the dated week plan with a rolling [docs/plan.md](docs/plan.md); milestones
  are now tagged when ready, final update target mid-January 2027.
- **Contributors:** Weican Ye.
- **Experiments / results:** none new — environment unchanged since 2026-12-07; 9 unit tests still
  pass.
- **Design changes:** none.
- **Obstacles:** none.
- **Fixes:** proposal no longer contradicts the environment docs.
- **Links:** commit pending.
- **Next:** `Store` adapter, 10-task pilot set, reactive baseline (work order in
  [docs/plan.md](docs/plan.md)).

### 2026-12-07 — Environment verified end to end (lane A1)

- **Done:** the WebShop small mode runs on Windows + Python 3.11 with **no Java**: `verify_data.py`
  passes all six checks, `build_index.py` wrote 1,000 search documents, `check_env.py` reports
  Python 3.11.18 with `gym` / `spacy` / `selenium` / `flask` importable, and `smoke_test.py` completed
  reset → `search[red shoes]` (50 results) → click a product → `click[buy now]` (`done=True`).
- **Contributors:** Weican Ye (scripts, shims, runbook); pilot executed on the shared Windows machine.
- **Experiments / results:** `Loaded 6910 goals`; a search returns 50 results; the purchased product did
  not match the synthetic goal, so **reward = 0.0** — expected for a scripted non-optimal episode; the
  point was that the reward path executes at all. Data: 1,000 products, 1,000 attribute entries,
  10,136 instruction ASINs, 13 of the 1,000 products carry MTurk instructions (synthetic goals are the
  default).
- **Design changes:** none — the BM25 + `torch` stub route is confirmed working.
- **Obstacles:** Windows PowerShell pipes stdin as ASCII, so an inline heredoc with the Chinese path
  turned into `ModuleNotFoundError: shopnavigator`; fixed by running `scripts/smoke_test.py` as a file.
- **Fixes:** `--webshop-home` added to `check_env.py`; the human-instruction wording in
  `verify_data.py` corrected; runbook step 7 no longer uses a heredoc.
- **Links:** upstream `64fa2a5c15c7daa698b9ac93f5bb5437b634c9bd`; the three data SHA256 values and
  the mirror URL are in [data-and-license.md](docs/data-and-license.md#provenance-recorded-2026-12-07).
- **Next:** build the `Store` adapter over `WebAgentTextEnv`
  (`search` / `open_product` / `select_option` / `add_to_cart`), then the 10-task set and the reactive
  baseline.

### 2026-12-07 — Upstream data links are dead; mirror + integrity check

- **Done:** checked `setup.sh`'s three Google Drive IDs — all return HTTP 404 "the file does not
  exist", so upstream's documented download can no longer be reproduced. Pointed the runbook at the
  public Hugging Face mirror (`YWZBrandon/webshop-data`), added `scripts/verify_data.py` (shape,
  counts, and a prediction of the goal count), and recorded the breakage for the report.
- **Contributors:** Weican Ye (probe, runbook rewrite, validator).
- **Experiments / results:** `drive.google.com/file/d/<id>/view` returns 404 for all three IDs
  (checked 2026-12-07); `gdown` reports the same generic permission/quota text for a deleted file, so
  the message alone was misleading. The mirror exposes the three `_1000` files plus 10k subsets.
- **Design changes:** data provenance becomes "third-party mirror + SHA256 + structural validation"
  instead of "official link" — this must appear in [data-and-license.md](docs/data-and-license.md)
  and in the final report.
- **Obstacles:** no official source remains for the small-mode files.
- **Fixes:** mirror + validator; runbook step 4 rewritten around them.
- **Links:** commit pending.
- **Next:** download from the mirror, run `verify_data.py`, record the hashes, then steps 6–7.

### 2026-12-07 — Python 3.8 dropped: environment moved to 3.11

- **Done:** ran the WebShop pilot on Windows with upstream's 2022 pins; `pip install` died building
  `cymem` / `murmurhash` from source (Cython extensions, no cp38 wheels left, no MSVC on the box).
  Replaced the dead pins with `requirements-webshop.txt` (Python **3.11**, same libraries, modern
  versions) and added `src/shopnavigator/simulator/webshop_compat.py`, which installs the BM25
  searcher and a minimal `torch` stub — upstream imports `torch` only for image features.
- **Contributors:** Weican Ye (diagnosis, requirements file, compat shim, tests, runbook update).
- **Experiments / results:** Python 3.8 install aborts at
  `ERROR: Failed building wheel for cymem/murmurhash` (and `pip subprocess to install build
  dependencies did not run successfully`). Python 3.11 + the new requirements file is the replacement;
  **not yet installed end to end** as of this entry.
- **Design changes:** Python **3.11 for both** the upstream environment and our own code, which
  removes the earlier 3.8-vs-3.11 split; `torch` is stubbed instead of downloaded (~200 MB saved);
  `selenium` stays installed because `web_agent_site/envs/__init__.py` imports the Selenium env.
- **Obstacles:** spaCy 3.3's dependency chain has no wheels for any supported Python;
  `goal.py` loads **`en_core_web_sm`**, while upstream `setup.sh` downloads `en_core_web_lg` — the
  wrong model for the text environment.
- **Fixes:** version bump + pinned working set + documented both import traps in `docs/env-setup.md`;
  `gdown` added to the requirements file and invoked as `python -m gdown … -O <name>`, which works
  without an activated shell and forces the filenames upstream expects.
- **Links:** commit pending.
- **Next:** rerun steps 1, 3 and 5 of [docs/env-setup.md](docs/env-setup.md), then 6–7.

### 2026-12-06 — Dataset and environment decision (not executed yet)

- **Done:** fixed the data/environment choice: WebShop **small mode** (1,000 products + ≈6,910 human
  instructions) on **native Windows** — Python 3.8.13 via Miniconda, **no WSL**. Wrote the runbook
  [docs/env-setup.md](docs/env-setup.md) and filled the licence rows in
  [docs/data-and-license.md](docs/data-and-license.md) (MIT, no data redistribution).
- **Contributors:** Weican Ye (decision, runbook, licence review, search shim, build and check
  scripts, shim tests).
- **Experiments / results:** shim unit tests pass locally (4 cases on a synthetic catalogue); the real
  WebShop import is **unverified** — no data on this machine yet.
- **Design changes:** (1) the agent drives upstream `WebAgentTextEnv` in text mode, not a browser;
  (2) upstream's Java + Lucene retriever is replaced by an in-repo BM25 shim
  (`src/shopnavigator/simulator/webshop_bm25.py`) because `pyserini==0.17` pulls `nmslib`, which ships
  no Windows wheel. Same documents, same `search()/doc()` interface; deviation recorded in
  [docs/limitations.md](docs/limitations.md).
- **Obstacles:** upstream `setup.sh` cannot run as-is on Windows (bash + pyserini/nmslib + faiss +
  Java). Google Drive is reachable from this machine, so the official `gdown` IDs are the primary data
  source; a public Hugging Face mirror is documented as the fallback. Three SHA256 values are recorded
  either way.
- **Fixes:** n/a.
- **Links:** commit pending.
- **Next:** Mohammed runs the runbook (lane A1, 4 h cap) and records timings + errors here.

### 2026-11-22 — Week 1: repository skeleton

- **Done:** created the repository skeleton (docs, `src/shopnavigator/` packages, `data/`,
  `evaluation/`, `tests/`, CI workflow, issue/PR templates); started the proposal outline and the
  five user journeys.
- **Contributors:** Weican Ye (repository skeleton and docs); team split agreed 2026-12-06 — see
  `docs/team-and-roles.md`.
- **Experiments / results:** none yet.
- **Design changes:** none yet.
- **Obstacles:** WebShop upstream setup (older Python/Java, downloaded indexes) — decision pending
  between the 1,000-product small mode and a recreated tiny local store.
- **Fixes:** n/a.
- **Links:** `b53165e` (skeleton), `7400358` (team names in README); no issues or PRs yet.
- **Next:** Monday 12-07 kickoff — the plan is `docs/plan-2026-12-07.md`.

## Entry template

```markdown
### YYYY-MM-DD — Week N: <short title>

- **Done:**
- **Contributors:**
- **Experiments / results:** (numbers, not adjectives)
- **Design changes:**
- **Obstacles:**
- **Fixes:**
- **Links:** commit / issue / PR
- **Next:**
```

## Milestone checkpoints

| Milestone | Planned week | Evidence required |
| --- | --- | --- |
| `v0.1` feasibility + baseline | TODO | pilot notes, baseline numbers, reproducible run |
| `v0.2` integrated end-to-end workflow | TODO | working UI demo, integration test |
| `v1.0` tested product + final evidence | TODO | 40-task results, 15 hard cases, 5 journeys, usability review |
