# ShopNavigator

**Web Shopping Agent in a Simulated Store** — DSC 120C final project, Topic 5.

An autonomous shopping agent navigates a *simulated* storefront to satisfy a detailed
natural-language instruction (budget, mandatory product properties, soft preferences), and shows the
evidence behind every decision. The agent must plan from what it actually observes — the pages it
opens and the options it selects — instead of recommending a product from model memory. No real
purchases, no payment data, no commercial accounts.

> **Status:** `v0.2` in progress (2026-12-24) — `Store`, reactive baseline (v0.1 numbers measured),
> constraint-aware policy, Streamlit UI with custom-text goal entry, trace/replay and config caps;
> parser part 2 and the constraint checker are still pending.
> Weekly log: [PROGRESS.md](PROGRESS.md) · Prioritised tasks: [BACKLOG.md](BACKLOG.md) ·
> Releases: [CHANGELOG.md](CHANGELOG.md).

## Problem

A shopper asks for something like *"a 15-inch laptop under $900, at least 16 GB RAM, silver, no
gaming branding"*. A plausible-sounding recommendation is not enough: the agent has to search the
simulated catalog, open product pages, check attributes, prices and option combinations, and either
justify a selection from observed evidence or stop and explain which constraint cannot be met.
Free-form LLM text is never treated as proof of task success — the simulator state is.

## Intended users

| User | Need |
| --- | --- |
| Shopper (primary) | Describe a goal once, get a defensible shortlist, review before any final action |
| Product reviewer / teaching staff | Inspect a saved run: every step, tool call, cost and final constraint check |
| (TODO) | Confirm personas and journeys in [docs/user-journeys.md](docs/user-journeys.md) |

## Milestones

| Tag | Scope | Status |
| --- | --- | --- |
| `v0.1` | Simulator feasibility pilot (tiny local store, reproducible tasks) + reactive baseline | measured 2026-12-14; tag pending |
| `v0.2` | Closed-loop constraint-aware navigation agent + integrated UI (goal → comparison → cart review) | in progress |
| `v1.0` | 40-task evaluation, 15 hard cases, 5 end-to-end journeys, usability review, final report | planned |

## Repository map

| Path | Purpose |
| --- | --- |
| `app.py` | UI entry point (`streamlit run app.py`) |
| `src/shopnavigator/simulator/` | Catalog, store state, action space — the only environment the agent may act on |
| `src/shopnavigator/constraints/` | Natural-language goal → structured constraint checklist, product checks |
| `src/shopnavigator/agent/` | Planner, policy (reactive vs constraint-aware), tool/action layer |
| `src/shopnavigator/ui/` | Screens: goal entry, checklist, agent status, comparison, cart review, run replay |
| `src/shopnavigator/evaluation/` | Metrics and batch evaluation runner |
| `src/shopnavigator/tracing.py` | Structured run traces (steps, actions, costs, failures) |
| `configs/` | Committed, secret-free configuration |
| `data/` | `raw/` → `processed/` → `tasks/` (contents not committed) |
| `evaluation/` | Task set and result artifacts (results not committed) |
| `docs/` | Proposal, architecture, journeys, evaluation plan, cost budget, limitations, roadmap |
| `tests/` | Unit and integration tests |
| `scripts/` | Data preparation and demo CLI |
| `.github/` | CI workflow, issue/PR templates |

## Quick start

A teammate with a clean Windows machine can follow [docs/run-guide.md](docs/run-guide.md) end to end
(~30 min, mostly downloads). Short version:

```powershell
conda create -n webshop python=3.11 -y
conda activate webshop
cd X:\ShopNavigator
pip install -r requirements-webshop.txt
python -m spacy download en_core_web_sm
python scripts/check_env.py --webshop-home "X:\webshop"
python scripts/run_baseline.py --webshop-home "X:\webshop" --goals 10 --seed 42 --out runs/v0.1
```

The upstream WebShop checkout is expected at `X:\webshop` (see the guide); the LLM planner is not
wired in yet (provider decision: Gemini), and its runtime dependencies are not pinned yet — see the
`TODO` in `pyproject.toml`.

Caps come from `configs/default.yaml` (`app.max_steps` and `app.timeout_seconds`, both required and
positive) and are enforced by the runner and the UI. Override them per run with `--max-steps` /
`--timeout-seconds` or the `SHOPNAV_MAX_STEPS` / `SHOPNAV_TIMEOUT_SECONDS` / `SHOPNAV_POLICY`
environment variables. The loader also rejects a `navigation_whitelist` that differs from
`ALLOWED_ACTIONS`.

The runner can build the policy's goal from the visible sentence only with `--goal-source text`
(`instruction_text` → `parse_goal`); the current default `structured` passes the simulator's
pre-parsed goal fields and is kept as the upper-bound ablation until parser part 2 lands.

### UI (v0.2)

```powershell
conda activate webshop
pip install streamlit "pyarrow<25"   # pyarrow>=26 needs NumPy 2, WebShop needs NumPy 1.26
cd X:\ShopNavigator
streamlit run app.py
```

`pyarrow<25` is required because the WebShop environment is pinned to NumPy 1.26 (gym 0.26 and spaCy
3.7), while pyarrow 26 refuses to import with NumPy 1.x. Streamlit 1.69 already excludes the broken
`pyarrow==25.0.0`, so `<25` resolves to a working 24.x.

In the sidebar connect the WebShop checkout. Pick a WebShop goal by index, or choose **Custom text**
and type a sentence; `parse_goal` fills the budget and labelled options, and you complete (or edit)
product type and required attributes in the checklist. Then run the agent, inspect the evidence,
confirm the simulated purchase and replay the run.

## Team

| Member | Role | Owns |
| --- | --- | --- |
| Weican Ye | Team leader | Proposal, agent, tracing & evaluation, CI, integration |
| Mohammed Parvez | Member | Simulator, catalog and task data, baseline runner |
| Aakash Reddy | Member | Constraint model, tests, UI |

All three members must be able to explain the whole system (see
[docs/team-and-roles.md](docs/team-and-roles.md)).

## Documentation

- [docs/proposal.md](docs/proposal.md) — the required first commit
- [docs/run-guide.md](docs/run-guide.md) — from a fresh machine to a baseline number
- [docs/plan.md](docs/plan.md) — current order of work (rolling, no fixed dates)
- [docs/architecture.md](docs/architecture.md) — components and data flow
- [docs/evaluation-plan.md](docs/evaluation-plan.md) — baselines, metrics, test sets
- [docs/v0.1-test-plan.md](docs/v0.1-test-plan.md) — how v0.1 is tested and accepted
- [docs/user-journeys.md](docs/user-journeys.md) — five end-to-end journeys
- [docs/data-and-license.md](docs/data-and-license.md) — dataset access and licence review
- [docs/env-setup.md](docs/env-setup.md) — WebShop small-mode environment runbook
- [docs/api-cost-budget.md](docs/api-cost-budget.md) — cost assumptions and hard caps
- [docs/limitations.md](docs/limitations.md) · [docs/roadmap.md](docs/roadmap.md)

## Data and secrets

Upstream dataset: [WebShop](https://github.com/princeton-nlp/WebShop) (MIT). Decision: the
**1,000-product small mode** runs **natively on Windows** (Python 3.11 via conda) against the upstream
code, with a small BM25 shim replacing the Java/Lucene retriever — runbook in
[docs/env-setup.md](docs/env-setup.md). **Never commit** API keys, `.env` files, private data or
dataset copies; see [docs/data-and-license.md](docs/data-and-license.md) and `.gitignore`.
