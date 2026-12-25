# Current plan (rolling)

No dated deadlines. The course only asks for a weekly update; this file records **what is next and
who owns it**, and [PROGRESS.md](../PROGRESS.md) records what actually happened, dated. Update this
file whenever the team agrees on a new order of work.

**Final update target: mid-January 2027** (proposal, product, evaluation, report).

## Now — close v0.1 (feasibility and baseline)

| # | Item | Owner | Status | Done when |
| --- | --- | --- | --- | --- |
| 1 | `Store` adapter over `WebAgentTextEnv` (`search` / `open_product` / `select_option` / `add_to_cart`, observation + `verbose_info` per action) | Mohammed (script), Weican (adapter) | **done 2026-12-14** (real-env run: baseline 0.444, `--sweep` added) | one task runs end to end through our own API, not upstream's script |
| 2 | 10 pilot tasks (7 feasible, 2 infeasible, 1 ambiguous) + 5 held out, each with seed and expected outcome from `verbose_info` | Mohammed | todo | every task reproduces in the env; `data/tasks/tasks.json` committed |
| 3 | Constraint parser: goal text → checklist (budget / required / optional) | Aakash | in progress — budget + labelled options merged 2026-12-23 (`bd95e41`, 4 tests); **next: part 2, split the description into product type + attributes, with tests on real goal texts** (see below) | 15 real WebShop goals parsed 10/10; missing budget returns `missing` |
| 4 | Constraint checker + tests | Aakash | todo | pure function; ≥15 unit tests pass alongside the existing 9 |
| 5 | Baseline runner + reactive policy (B1) | Weican | **done 2026-12-14** — 10 goals: 1/10 success, mean reward 0.2445, violations 49 | 10 tasks → one table, failures listed |
| 6 | Proposal v1.0 | Weican | **done 2026-12-14** | [proposal.md](proposal.md) |
| 7 | Test plan for v0.1 | Weican | **done 2026-12-14** | [v0.1-test-plan.md](v0.1-test-plan.md) |
| 8 | Tag `v0.1` | Weican | L5 fresh-clone rerun passed 2026-12-24; waiting on Aakash's constraint-checker tests (≥15) | the acceptance checklist in the test plan passes |

## Next task — parser part 2 (SN-002) · Aakash

Example input: "Find me wash cold, machine wash women's suiting & blazers with button closure,
polyester spandex, long sleeve with color: orange, and size: xx-large, and price lower than 80.00
dollars".

| Deliverable | Details |
| --- | --- |
| `Checklist` fields | add `product_type` → "women's suiting & blazers" and `attributes` → ["wash cold", "machine wash", "button closure", "polyester spandex", "long sleeve"]; keep `budget`, `required`, `preferred`, `missing`, `description` |
| Tests to add | keep the 4 existing tests; add **real WebShop goal strings** covering attributes before the product type, attributes after it ("with … for …"), a no-price goal (`budget=None`, `missing=["budget"]`) and labelled options |
| Done when | `parse_goal` splits the description into product type + attributes; 15 real WebShop goal strings parsed 10/10 (row 3 above); the new tests pass |

After this lands, Weican adds `--goal-source text` to the runner, re-runs the 10-task pilot, and
reports the structured-goal 90% as an "oracle parse" upper bound only (see
[evaluation-plan.md](evaluation-plan.md) → Agent input protocol).

## Next — v0.2 (integrated workflow)

- Constraint-aware agent (search → compare → validate → buy or explain the blocking constraint) —
  **first version in place 2026-12-21**: searches, verifies attributes / options / price per candidate,
  buys the first passing product or stops with the unmet constraints. Aakash's parser/checker will
  replace the in-policy matching soon. **Step/time caps from `configs/default.yaml` enforced
  2026-12-24** (stop reasons `step budget reached` / `time budget reached`). **`--goal-source`
  switch added 2026-12-25** (default `structured`; `text` uses `goal_from_text` and will pick up
  parser part 2 automatically).
- UI: goal entry, editable checklist, status, comparison panel, cart review — **Streamlit shell in
  place 2026-12-23** (`app.py`): connect → editable checklist → run → evidence tables → confirm
  simulated purchase → replay. **Custom-text goal entry in place 2026-12-24**: the sentence goes
  through `parse_goal` (budget + labelled options); product type and attributes are typed in the
  editable checklist until parser part 2 fills them; custom goals are judged by the checklist
  verdict (the simulator's reward belongs to its own random session goal). Preset WebShop goals
  still load by index and keep upstream-reward scoring.
- Trace / replay of complete runs — **in place 2026-12-23**: each run is saved as
  `runs/<out>/traces/task-<goal>.json`; `scripts/replay_run.py` re-executes it on a fresh store and
  compares the reward.
- **Candidate comparison panel in place 2026-12-25**: the UI evidence shows one matrix of every
  checked candidate against every hard constraint (✓/✗) with its status (pending/selected/rejected).
- This is where the B0 direct-LLM comparison becomes meaningful

## Final — v1.0 (tested product and evidence)

- 40-task evaluation, 15 hard cases, 5 user journeys (incl. failure/recovery)
- Usability review with ≥3 people outside the team
- Final report: metrics, limitations, cost, demo
- Last commit / update mid-January 2027

## Working cadence

- Weekly: update `PROGRESS.md` with what was done and commit it.
- Whenever the team meets: reorder this file, not a calendar.
- Small commits, PRs that reference backlog ids (`SN-0xx`).

## Superseded

[plan-2026-12-07.md](plan-2026-12-07.md) was a dated week plan; it is kept for history only. The task
set that replaced its "tiny catalog" item is #2 above: the catalog is the upstream 1,000 products.
