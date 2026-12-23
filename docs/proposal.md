# Project proposal — ShopNavigator

> **Version 1.0 — 2026-12-14.** Topic 5: Web Shopping Agent in a Simulated Store.
> An autonomous agent shops a simulated storefront to satisfy a detailed instruction, and proves
> every step from what it actually observed.
>
> *Status:* the WebShop 1,000-product environment runs on native Windows + Python 3.11 with no Java
> and was verified end to end on 2026-12-07 (see [`PROGRESS.md`](../PROGRESS.md) and
> [`env-setup.md`](env-setup.md)). The remaining v0.1 work is the `Store` adapter, the 10-task pilot
> set and the reactive baseline.

## 1. Problem statement

Shoppers rarely have a single crisp query; they have a bundle of constraints — a budget, mandatory
properties ("16 GB RAM", "15-inch"), soft preferences ("silver", "quiet") — spread across a catalog
where availability, prices and option combinations change from page to page. Current LLM shopping
assistants answer fluently from parametric memory and cannot show whether a recommended product
actually satisfies the constraints or even exists in the catalog.

This project builds an agent that treats the store as the source of truth. It must search, open
product pages, compare candidates, select options, and either justify a finalist from observed page
content or stop and explain which constraint is unreachable. Task success is measured in simulator
state, never in the fluency of the explanation.

**Research question:** how much does constraint-aware, observation-grounded navigation improve
task success and rule compliance over a reactive "search once, recommend" baseline, and at what
cost in steps, runtime and API spend?

## 2. Intended users

| User | Context | Primary need | Success looks like |
| --- | --- | --- | --- |
| Shopper (primary) | Non-expert, has a goal but not a product name | A shortlist they can trust, with reasons | Understands *why* each item was chosen/rejected; can correct the checklist |
| Reviewer (grader/teammate) | Audits quality after the fact | Replayable evidence: steps, actions, costs, final check | Can reproduce a run and see exactly where it failed |
| Product designer / store owner | Studies how people shop | Constraint-aware search that reports its own failures | A verifier view that separates retrieval, selection and price-limit failures |

**Personas** (each with a concrete instruction in the WebShop format):

- **Maya, graduate student.** "Find me slim fit, machine wash women's jumpsuits, rompers & overalls
  with short sleeve, high waist, polyester spandex for daily wear with color: green stripe, and size:
  large, and price lower than 60.00 dollars." She knows the fabric and the style, not the ASIN.
- **Sam, gift buyer.** "wireless over-ear headphones, noise cancelling, black, under $200." He will
  accept a near miss on colour but not on the price cap — so the checklist must separate hard
  constraints from soft preferences.
- **The assessor.** Has 20 minutes to check whether the final answer is grounded. Needs the exact
  search keywords, the pages opened, the option clicks, and the reward breakdown.

## 3. Scope

**In scope:** simulated storefront only; text-mode navigation actions (`search[...]`, `click[...]`);
budget and attribute constraints; comparison and explanation; simulated cart with explicit user
review; saved/replayed runs; batch evaluation.

**Out of scope:** real purchasing, payment data, real retailer scraping, accounts or credentials,
price prediction, investment-style recommendations, GPU training.

## 4. Functional requirements

Derived from the Topic 5 brief; IDs are stable so tests and backlog items can cite them.

| ID | Requirement | Acceptance evidence |
| --- | --- | --- |
| FR-1 | Parse a natural-language shopping goal into constraints and preferences | Checklist shown to the user before navigation starts |
| FR-2 | Search the simulated catalog and open product detail pages | Observations returned per action; no page content invented |
| FR-3 | Compare attributes, prices and option combinations | Comparison panel with per-constraint pass/fail |
| FR-4 | Choose actions and record every decision | Trace with action, observation digest, rationale, cost |
| FR-5 | Maintain a simulated cart and validate the final product | Final validation before any confirmation step |
| FR-6 | Explain unmet constraints and stop when no valid option exists | Infeasible task ends with a specific blocking constraint |
| FR-7 | Deliver an integrated, usable application (not a notebook or one API call) | Goal entry, status, comparison, cart review, retained state |
| FR-8 | Closed-loop navigation verified against actual simulator observations | Each state transition checked; invalid actions logged |
| FR-9 | Structured, user-visible constraint checklist (budget, hard, soft) | User can edit and re-run |
| FR-10 | Selection/rejection explanations grounded in observed page data | Every claim links to an observation |
| FR-11 | Handle unavailable products, odd option combinations, inconsistent descriptions, navigation errors | Bounded replanning; no infinite loops |
| FR-12 | Save, replay and compare complete shopping runs | Tool calls, costs, invalid actions, final satisfaction |
| FR-13 | Input validation and recoverable failures | Bad goal/empty catalog/expired session handled without a crash |
| FR-14 | Export a saved run to JSON and CSV | Trace, per-constraint verdict and cost exportable for the report |
| FR-15 | A reviewer can override a parsed constraint and re-score the run | Override is stored with the run; the verdict changes accordingly |

## 5. Non-functional requirements

| ID | Requirement |
| --- | --- |
| NFR-1 | No live purchasing, payment, or commercial account data — simulator only |
| NFR-2 | Hard caps on navigation steps, wall-clock time and API spend, enforced in code |
| NFR-3 | Reproducible catalog/task snapshots with recorded seeds |
| NFR-4 | Navigation whitelist: only permitted actions may be issued; everything else is rejected and logged |
| NFR-5 | Success is defined by simulator state, never by textual recommendation |
| NFR-6 | No hidden product-label leakage into prompts; no test-task answers in the repo |
| NFR-7 | Reproducible local startup, sample config without secrets, automated core-component tests |
| NFR-8 | Documented API-cost and compute budget; CPU-only is acceptable |
| NFR-9 | Local-first: simulator, tests and evaluation run offline; only the agent's LLM call leaves the machine |
| NFR-10 | A 10-task baseline batch finishes in under 5 minutes on one CPU without a GPU |

## 6. Dataset and licence review

- Upstream: **WebShop** — <https://github.com/princeton-nlp/WebShop>, pinned at commit
  `64fa2a5c15c7daa698b9ac93f5bb5437b634c9bd`.
- Scale used: the **1,000-product small mode** — 1,000 products, ≈6,910 synthetic goals (human
  instructions exist for 13 of the sampled products; the default environment builds synthetic goals).
- Environment: **native Windows + Python 3.11**. Upstream's 2022 pins no longer build (Python 3.8 is
  end-of-life, `pyserini` needs Java and `nmslib`, `en_core_web_sm` is what the code loads, not `lg`).
  We kept the upstream code, data and reward function unchanged and replaced only the retriever with
  an in-repo BM25 shim; `torch` is stubbed because only image features use it. Runbook:
  [env-setup.md](env-setup.md); deviations: [limitations.md](limitations.md).
- Data source: the official Google Drive IDs in `setup.sh` returned **404** on 2026-12-07, so the
  same three files come from a public Hugging Face mirror, pinned by SHA256 and checked by
  `scripts/verify_data.py`. Details: [data-and-license.md](data-and-license.md#provenance-recorded-2026-12-07).
- Licence: **MIT** (Princeton NLP). We redistribute no upstream data; see
  [data-and-license.md](data-and-license.md).
- Never commit: restricted dataset copies, scraped pages, API keys, `.env`.

## 7. Architecture

See [architecture.md](architecture.md) for the diagram and data flow. Layers: simulator (state +
actions) → constraint model → agent (planner, policy, tools) → UI → trace/evaluation. The two
decisions that shape everything else: text-mode `WebAgentTextEnv` instead of a browser, and the BM25
shim instead of Java/Lucene (both recorded in [architecture.md](architecture.md)).

## 8. Baseline

Three systems, all evaluated on the same tasks and seeds:

| System | What it does | What it must *not* do |
| --- | --- | --- |
| B0 — direct LLM | One prompt, no tools; names a product from memory | — |
| B1 — reactive agent (the baseline) | Rule-based keyword extraction → one `search[...]` → click the first result → `click[buy now]` | No comparison, no constraint check, no replanning |
| Ours — constraint-aware agent | Parse the goal into a checklist, search, open candidates, compare attributes/options/price against the checklist, buy only when every hard constraint passes, otherwise stop and say which one blocks | Never treats a textual recommendation as success |

**Definition of success:** the final simulator reward is ≥ 0.999 (all goal attributes, options and the
price cap matched). Partial reward is reported separately, never rounded up to success.
`env.server.user_sessions[session]["verbose_info"]` gives the per-component breakdown
(`r_att`, `r_option`, `r_price`, `r_type`) that we report as constraint violations.

**Metrics:** success rate, mean reward, hard-constraint violations, unnecessary page actions,
environment steps, wall-clock runtime, API cost. The baseline must use the same task set, seeds and
step cap as the improved pipeline, and every failure is reported — no hand-picked successes.

## 9. Evaluation plan

Full detail in [evaluation-plan.md](evaluation-plan.md). Summary:

- **v0.1 pilot (this week):** 10 tasks + 5 held out, B0/B1 vs ours on success, violations, steps,
  runtime — the first real numbers.
- **v1.0:** ≥40 simulated shopping tasks with varied hard constraints and budgets; ≥15 difficult cases
  (unavailable products, misleading descriptions, changing options); five end-to-end journeys
  including a failure/recovery case, tested after integration; one meaningful baseline plus a
  genuinely improved pipeline on held-out cases; a small usability review with ≥3 people outside the
  team.

## 10. Milestones

| Tag | Milestone | Content | When |
| --- | --- | --- | --- |
| `v0.1` | Feasibility and baseline | Environment pilot (done 2026-12-07), `Store` adapter, 10 tasks + 5 held out, reactive baseline numbers | when the pilot numbers exist |
| `v0.2` | Integrated end-to-end workflow | Constraint-aware agent, editable checklist UI, trace/replay, comparison panel | before the final report |
| `v1.0` | Tested product and final evidence | 40-task evaluation, 15 hard cases, 5 journeys, usability review, report | final update, mid-January 2027 |

The course only requires a weekly update, not fixed release dates: milestones are tagged when the
content is ready, and the order of work is kept in [plan.md](plan.md). Suggested sequence from the
brief: WebShop environment pilot → search and navigation agent → constraint and success tests.

## 11. Risks

| Risk | Likelihood | Impact | Mitigation |
| --- | --- | --- | --- |
| Upstream data or links rot (already happened: Drive 404) | High | Medium | Mirror + SHA256 + `verify_data.py`; hashes are recorded and committed |
| Agent loops or burns budget on navigation | High | Medium | Hard step/time/USD caps, loop detection, bounded replan attempts |
| Success measured from LLM text instead of state | Medium | High | Final validation reads simulator state only; text claims are not evidence |
| Constraint parser misreads the goal (wrong budget or attribute) | Medium | High | Checklist shown to the user before search; parser unit tests on 15 real goals; missing values returned as `missing` |
| Test-set leakage into prompts | Medium | High | Held-out tasks, no labels in prompts, audit of prompt templates |
| Evaluation set too small to compare baselines | Medium | Medium | Fix the 40-task set early; report per-category numbers, not one average |
| Dependency drift (upstream targets 3.8; we run 3.11 with a torch stub) | Medium | Medium | Upstream code unmodified; compat shims covered by tests; deviations in [limitations.md](limitations.md) |
| Team member unavailable near presentations | Medium | High | Shared ownership, weekly commits, documented setup so anyone can run it |

## 12. Team responsibilities

| Member | Primary ownership | Secondary | Deliverables |
| --- | --- | --- | --- |
| Weican Ye (leader) | Proposal and docs, agent layer, tracing/evaluation, CI | Integration and review | `docs/proposal.md`, planner/policy/tools, trace format, CI workflow, evaluation report |
| Mohammed Parvez | Environment: simulator store, catalog, task data, baseline runner | UI | Store and action layer, `data/processed/`, `data/tasks/`, baseline numbers |
| Aakash Reddy | Constraint model: parser, checker, tests | UI, evaluation metrics | `constraints/`, ≥15 unit tests, constraint-aware selection logic |

The split was fixed on 2026-12-06 and is kept in sync with
[team-and-roles.md](team-and-roles.md); weekly plans and results live in
[`PROGRESS.md`](../PROGRESS.md). All three members must be able to explain the full system during the
final presentation, and any member may be questioned on any part of it.
