# Dataset, environment and licence review

Required by the proposal checklist: dataset access, licence review and what we do *not* commit.

## Upstream

| Item | Value |
| --- | --- |
| Dataset / environment | WebShop |
| Source | <https://github.com/princeton-nlp/WebShop> |
| Task type | Simulated e-commerce product search with a navigable storefront |
| Scale | Small mode: **1,000 products + ≈6,910 human instructions**; full set is 1.18 M products, 12,087 instructions, ≈5.7 GB |
| Licence | **MIT** — "Copyright (c) 2023 Princeton Natural Language Processing" ([LICENSE.md](https://github.com/princeton-nlp/WebShop/blob/master/LICENSE.md)) |
| Access | Upstream code is public; the three data files' Google Drive IDs are **dead — HTTP 404, verified 2026-12-07** — so the files come from a public Hugging Face mirror (`YWZBrandon/webshop-data`) and are validated by `scripts/verify_data.py` |
| Redistribution | Upstream **code**: MIT, we keep the copyright notice and link back. Upstream **data**: not redistributed by us — downloaded into `data/raw/` (git-ignored); only file names and SHA256 are committed |

Setup runbook: [env-setup.md](env-setup.md).

## Data files (small mode)

| File | Role | Committed? |
| --- | --- | --- |
| `items_shuffle_1000.json` | 1,000 product records (title, description, pricing, options) | No — `data/raw/` |
| `items_ins_v2_1000.json` | Per-product attributes used for goal checking | No — `data/raw/` |
| `items_human_ins.json` | Human instructions that become task goals | No — `data/raw/` |

Record the SHA256 of each file in `PROGRESS.md` when downloaded; that hash is the reproducibility
anchor for every later result.

## Known setup friction

The original environment targets Python 3.8, Java 11 and Linux-style shell scripts, and the data
lives behind Google Drive links. The full runbook, including the exact commands and the two
shortcuts we take (skip `torch`/`transformers`, replace the Java/Lucene index with an in-repo BM25
retriever), is [env-setup.md](env-setup.md).

Fallback ladder if the pilot fails:

1. **Windows-native small mode** with the BM25 shim — the current plan.
2. Same data files but a **recreated tiny local store** (100–300 products) if the upstream
   `WebAgentTextEnv` cannot be imported at all.
3. Linux/WSL + upstream `setup.sh` — only if we later need the real Lucene ranking.

Whichever option is chosen: document the exact commands, versions and seeds, and log the decision in
`PROGRESS.md`.

## Repository data policy

| Path | Committed? | Contents |
| --- | --- | --- |
| `data/raw/` | No (`.gitkeep` only) | Downloaded upstream files |
| `data/processed/` | No | Cleaned catalog, task inputs, seeds |
| `data/tasks/` | No (small, hand-written samples may be added later with review) | Task definitions |
| `evaluation/tasks/` | No | Held-out evaluation tasks |
| `evaluation/results/` | No | Raw run outputs and metrics |
| `.env` | No — git-ignored | Local API keys |
| `.env.example` | Yes | Empty template |

**Never commit:** API keys or tokens, `.env`, private or personal data, restricted dataset copies,
scraped pages from real retailers, or held-out answers that would leak into prompts.

## Leakage controls

- Test tasks are held out from prompt templates and from the agent's available context.
- Product labels/answers are not exposed to the planner — only the observable page state.
- Prompt templates and any few-shot examples are reviewed for accidental test data before release.
