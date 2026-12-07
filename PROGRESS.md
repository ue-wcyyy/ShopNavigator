# Progress log

Dated, append-only record of what the team actually did. Updated **at least weekly** and never
rewritten into a final-week summary. Newest entry on top.

Every entry records: what was completed · who contributed · experiments and results · design
changes · obstacles · fixes · links to commits / issues / PRs.

## Log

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
