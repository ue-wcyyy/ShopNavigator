# Feature backlog

Prioritised, living list. Every item needs **acceptance criteria** and, once it starts, a dated
issue or PR link. Keep completed items at the bottom so the history stays auditable.

Priority: `P0` blocks the milestone · `P1` needed for `v1.0` acceptance · `P2` nice to have.

| ID | Priority | Feature | Acceptance criteria | Milestone | Issue / PR | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SN-001 | P0 | Simulated store: catalog + search + product pages | A seeded catalog subset loads offline; `search`/`open_product` return observation objects; prices and options come from simulator state only | v0.1 | TODO | Mohammed | in progress — `Store` adapter and 1,000-product environment work (2026-12-14); open: decision on the `catalog.py` stub, and whether a curated task set is required (scope to confirm with the professor) |
| SN-002 | P0 | Constraint checklist model | A goal string yields budget, mandatory properties and soft preferences as a structured, user-visible checklist | v0.1 | TODO | Aakash | in progress — parser extracts budget + labelled options and keeps the description (`bd95e41`, 4 tests, merged 2026-12-23); **next: part 2 — split description into product type + attributes with tests on real goal texts (2026-12-24, see docs/plan.md)**; still open: soft preferences, checker |
| SN-003 | P0 | Reactive baseline agent | Baseline completes a scripted task set and logs success rate, violations and action count | v0.1 | TODO | Mohammed (runner); Weican built the first version | in progress — 10 random goals run and reproduced on one machine (1/10 success, mean reward 0.2445, 49 violations); open: reproduce the run on Mohammed's machine and in a fresh clone (`docs/run-guide.md`) |
| SN-004 | P0 | Constraint-aware navigation loop | Agent searches, opens, compares and selects using observed page data; hard step/time caps enforced; bounded replanning on errors | v0.2 | TODO | Weican | in progress — constraint-aware policy: 90% success / 0.980 reward / 39.5 steps on 10 goals, seed 42; query reformulation when the first query misses; step/time caps enforced from `configs/default.yaml` (2026-12-24); `--goal-source {structured,text}` switch (2026-12-25, text ready for parser part 2); open: use Aakash's checker, 40-task run |
| SN-005 | P0 | Integrated UI | Goal entry → checklist → status → comparison → cart review, with validation and recoverable errors | v0.2 | TODO | Aakash | in progress — Streamlit shell runs on the real environment (connect, goal by index or **custom text** via `parse_goal` + editable checklist, candidate comparison matrix, purchase confirmation, replay); open: auto-fill product type + attributes once parser part 2 lands; reactive custom goals are not verified |
| SN-006 | P0 | Run tracing and replay | Every run saves tool calls, costs, invalid actions and the final constraint check; a saved run can be replayed | v0.2 | TODO | Weican | in progress — per-task trace files + `scripts/replay_run.py`; replay of task 327 matches; open: cost fields once the LLM planner lands |
| SN-007 | P1 | Evaluation harness (40 tasks) | 40 varied tasks run reproducibly; results exported with metrics defined in `docs/evaluation-plan.md` | v1.0 | TODO | Weican | todo |
| SN-008 | P1 | Hard-case suite (15) | Unavailable products, misleading descriptions, changing options — expected outcomes documented | v1.0 | TODO | TODO | todo |
| SN-009 | P1 | Baseline comparison report | Reactive vs constraint-aware compared on success, violations, unnecessary actions, cost | v1.0 | TODO | TODO | todo |
| SN-010 | P1 | Usability review | ≥3 non-team participants, think-aloud protocol, defects logged, at least one change or a justified no-change | v1.0 | TODO | TODO | todo |
| SN-011 | P2 | CSV / report export | Saved runs export to CSV plus a human-readable summary | v1.0 | TODO | TODO | todo |
| SN-012 | P2 | Ambiguity clarification | Ambiguous goals trigger a targeted question instead of a guess; recorded in the trace | v1.0 | TODO | TODO | todo |

## Done

| ID | Completed | Commit / PR | Note |
| --- | --- | --- | --- |
| — | — | — | — |
