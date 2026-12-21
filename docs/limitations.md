# Known limitations

Living document — updated as evidence arrives. The final version must accompany the `v1.0` results.

## Current (skeleton stage)

- No implementation yet: the repository contains the structure, plans and placeholder modules.
- No measured results; every number in the docs is a target, not a finding.
- Dataset mode undecided (upstream small mode vs a recreated tiny local store).

## Expected limitations to verify

| Area | Limitation | How we will check |
| --- | --- | --- |
| Retrieval fidelity | Our BM25 shim (k1=1.5, b=0.75, no stemming) replaces Lucene BM25 with an English analyzer, so the top-50 list can differ from upstream | Measure top-10 overlap against a Lucene run on sample queries, once/if a Linux box is available |
| Retrieval recall | For some goals the target product is not in the top 50 of the goal's own query (tasks 6684 and 875, seed 42); a reformulated query (attributes + option values) finds it at rank 4–8 | Report success with and without the reformulated query; count "not retrievable" goals |
| Upstream option reward | WebShop passes goal options as dict items (tuples), so the goal-side colour is not normalised while the purchased side is (`christmasgoo1729` → `christmas`); some goals can never score option 1.0 | Document as an environment quirk; report the affected task (2233 caps at 0.8) |
| Dependency drift | Upstream targets Python 3.8 with 2022 pins; we run 3.11 with `requirements-webshop.txt` and a stubbed `torch` (image features unavailable) | Upstream code is unmodified; if a behaviour differs, bisect against the original pins on a Linux box |
| Environment fidelity | A recreated tiny store may be easier than the real WebShop environment | Compare task difficulty and success rates; document the delta |
| Catalog scale | 100–1,000 products is far smaller than a real store | Report success per constraint complexity, not just an average |
| Language | Goals in one language only (TODO: which) | State the supported input language explicitly |
| Reasoning | The planner may still rely on priors when pages are sparse | Check every claim against a logged observation |
| Cost | LLM calls per step make long runs expensive | Report cost per successful task |
| Evaluation size | 40 tasks gives coarse confidence intervals | Report per-category counts and failure examples |
| Usability | ≥3 participants is a small sample | Present it as a defect-finding exercise, not a benchmark |

## Out of scope

Real purchases, payment data, live retailer scraping, price forecasting, investment advice.
