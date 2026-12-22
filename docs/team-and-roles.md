# Team and responsibilities

Three members, all able to explain the entire system. Update this file when ownership changes, and
keep `PROGRESS.md` consistent with it.

## Members

| Member | GitHub | Role | Primary area | Secondary area |
| --- | --- | --- | --- | --- |
| Weican Ye | @ue-wcyyy | Team leader | Proposal, agent, tracing/evaluation, CI, integration | Review across packages |
| Mohammed Parvez | handle pending | Member | Simulator, catalog and task data (lane A) | Baseline runner |
| Aakash Reddy | handle pending | Member | Constraint model, tests, UI (lane B) | Evaluation metrics |

Split agreed on 2026-12-06; the current order of work is in [plan.md](plan.md). Two GitHub handles are
still missing — fill them in once the collaborator invites are accepted, and keep this table and the
README team table in sync.

## Work packages

| Package | Description | Owner | Backup |
| --- | --- | --- | --- |
| Simulator & catalog | Store state, actions, observations, seeds, snapshots | Mohammed Parvez | Aakash Reddy |
| Constraint model | Goal parsing, checklist, product validation | Aakash Reddy | Weican Ye |
| Agent | Planner, policy, tool layer, bounded replanning | Weican Ye | Aakash Reddy |
| UI | Goal entry, checklist, status, comparison, cart review, replay | Aakash Reddy | Mohammed Parvez |
| Tracing & evaluation | Trace format, metrics, batch runner, report tables | Weican Ye | Mohammed Parvez |
| Docs & demo | Proposal, README, report, presentation, demo script | Weican Ye | all three |

## Collaboration rules

- One feature per branch, small commits with a message that says *why*.
- Every PR links its backlog item (`SN-0xx`) and updates `PROGRESS.md` when it changes the plan.
- Review: at least one other member reads each PR; the author merges.
- Never commit secrets or restricted data — check `git status` before pushing.
- Weekly sync: update `PROGRESS.md` first, then decide next week's backlog items.

## Presentation readiness

Every member should be able to answer questions on: architecture and data flow, why the simulator is
the source of truth, the evaluation design and its limitations, and what each failure case taught us.
