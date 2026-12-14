# Environment setup — WebShop small mode on Windows (no WSL)

Lane A deliverable (Mohammed, 4 h timebox). Status: **executed 2026-12-07** on Windows + Python 3.11 —
results in [PROGRESS.md](../PROGRESS.md). Every command below was checked against the upstream source
on 2026-12-06.

## Decision

| Item | Choice | Why |
| --- | --- | --- |
| Dataset | WebShop **small mode**: 1,000 products + ≈6,910 instructions | the brief suggests it; the full set is 1.18 M products / 5.7 GB |
| OS | **Windows 10/11, native — no WSL** | one installer and a plain `pip` run; a teacher can reproduce it without admin rights, a second filesystem or a reboot |
| Python | **3.11 via Miniconda** | 3.8 is end-of-life and upstream's 2022 pins no longer build; 3.11 is the newest version every needed wheel supports |
| Retrieval | **BM25 shim in this repo** (`src/shopnavigator/simulator/webshop_bm25.py`) | upstream needs Java + Lucene; see below |
| Upstream code | cloned to `X:\webshop`, **outside this repo**, pinned commit | third-party code and 300 MB of data must not enter our history |

`X:` is a placeholder for the drive or folder where you keep your projects (any letter works — the
examples were written on `D:`). Every command in this file is copy-paste ready once you substitute it.

## Why we do not run `setup.sh`

`setup.sh` is a bash script, and three of its steps have no Windows equivalent:

| Step in `setup.sh` | What happens on Windows |
| --- | --- |
| `pip install -r requirements.txt` | dies on `pyserini==0.17.0`, which pulls **nmslib** — it ships no Windows wheel and its C++ build normally fails |
| `conda install -c pytorch faiss-cpu` | no Windows build on that channel |
| `./run_indexing.sh` | bash + pyserini + Java 11 + a Lucene index |

Google Drive is reachable from this machine, so the **official `gdown` IDs** are the primary data
source (step 4); the Hugging Face mirror stays as a fallback.

So we keep every step that does work — the Python 3.8 environment, the same data files, the same
upstream code, the same action space, observations and **reward function** — and replace only the
retriever: identical documents, identical `search(query, k) → hits` interface, BM25 in Python instead
of BM25 inside Lucene. Recorded as a deviation in [limitations.md](limitations.md).

## Steps

### 0. Prerequisites

- [Miniconda for Windows](https://docs.conda.io/en/latest/miniconda.html) — per-user install, **no admin rights needed**
- ≈3 GB free disk, a working network
- `conda --version` answers in a new PowerShell window

Miniconda's installer does **not** add itself to `PATH` by default, which is the usual
"`conda` is not recognized" error right after installing. Fix it once, in the shell you will use:

```powershell
& "$env:USERPROFILE\miniconda3\shell\condabin\conda-hook.ps1"
conda init powershell          # writes a block into your PowerShell profile
# close and reopen the window, then:
conda --version
```

Undo with `conda init --reverse`. Without any configuration, the Start-menu entry
**Anaconda Prompt (miniconda3)** already has conda initialised, and
`conda run -n webshop <cmd>` works without activating anything.

`conda init` activates `base` in every new shell (the `(base)` prompt prefix). Leave it with
`conda deactivate`, or stop the automatic activation with
`conda config --set auto_activate_base false` and activate `webshop` explicitly when needed.

### 1. Create the environment (README step 4, on a supported Python)

```powershell
conda create -n webshop python=3.11 -y
conda activate webshop
python -V            # expect Python 3.11.x
```

Python 3.8 was tried first and failed: modern pip resolves spaCy 3.3's dependency chain to
`cymem`/`murmurhash` source builds, which need MSVC and have no cp38 wheels any more. 3.9–3.12 would
work; 3.11 is chosen because every package in `requirements-webshop.txt` ships a cp311 wheel.

### 2. Clone upstream and pin it (README step 3)

```powershell
git clone https://github.com/princeton-nlp/WebShop.git "X:\webshop"
cd "X:\webshop"
git rev-parse HEAD   # record this SHA in PROGRESS.md
```

### 3. Install the environment dependencies

```powershell
cd X:\ShopNavigator
pip install -r requirements-webshop.txt
```

That file pins modern versions of the same libraries (`numpy`, `pandas`, `Flask`, `gym`, `selenium`,
`spaCy`, `beautifulsoup4`, `cleantext`, `rank_bm25`, `rich`, `tqdm`, `thefuzz`). The upstream code is
not modified; only library versions move forward.

Deliberately absent: `torch` (imported by the upstream text env but used only for image features —
our compat shim stubs it), `pyserini` (replaced by the in-repo BM25 shim), `transformers` and
`scikit-learn` (paper baselines only), `gradio`, `faiss`.

### 4. Data — use the mirror (upstream's Drive links are dead)

`setup.sh` downloads three Google Drive files. On **2026-12-07 all three IDs returned HTTP 404
"the file does not exist"**, so the official path can no longer be reproduced; the same files are
re-hosted in a public Hugging Face dataset. This belongs in the report: it is precisely the kind of
upstream breakage the brief asks us to check before the project is approved.

```powershell
cd "X:\webshop\data"
$base = "https://huggingface.co/datasets/YWZBrandon/webshop-data/resolve/main"
curl.exe -L -o items_shuffle_1000.json "$base/items_shuffle_1000.json"
curl.exe -L -o items_ins_v2_1000.json  "$base/items_ins_v2_1000.json"
curl.exe -L -o items_human_ins.json    "$base/items_human_ins.json"
```

The `_1000` names are the **small** set; `items_shuffle.json` / `items_ins_v2.json` are the 5.7 GB
full set and must not be downloaded.

Because the mirror is third-party, validate the shape before building anything on it:

```powershell
cd X:\ShopNavigator
python scripts/verify_data.py --data-dir "X:\webshop\data"
```

Expect six `[PASS]` lines, then `<n> of 1000 products have human instructions`. A tiny file (a few KB)
is usually a Drive "can't scan for viruses" page, not JSON — re-download it.

If the official IDs ever come back, `python -m pip install "gdown>=5.1,<6"` and
`python -m gdown <url> -O <exact-name>` also works; the filenames must stay
`items_shuffle_1000.json`, `items_ins_v2_1000.json`, `items_human_ins.json` because
`web_agent_site/utils.py` hard-codes them.

Record **which source** you used and the three SHA256 values in `PROGRESS.md`:

```powershell
Get-ChildItem *.json | Select-Object Name, @{n="MB";e={[math]::Round($_.Length/1MB,1)}}
Get-FileHash *.json -Algorithm SHA256 | Format-Table -AutoSize
```

### 5. spaCy model — **`en_core_web_sm`, not `lg`**

`web_agent_site/engine/goal.py` does `spacy.load("en_core_web_sm")` at import time, so the small
model is the one that must exist. (Upstream `setup.sh` downloads `en_core_web_lg`, which is 600 MB and
is *not* what the text environment loads.)

```powershell
python -m spacy download en_core_web_sm
python -c "import spacy; print(spacy.load('en_core_web_sm').pipe_names[:3])"
```

### 6. Build the search documents (replaces `convert_product_file_format.py` + `run_indexing.sh`)

```powershell
cd X:\ShopNavigator
python scripts/build_index.py --webshop-home "X:\webshop"
```

Expected output: `Products loaded.` / `Attributes loaded.` / `wrote 1000 documents to …\search_engine\resources_1k\documents.jsonl`.
No Java, no index build, seconds instead of minutes.

### 7. Smoke test

```powershell
cd X:\ShopNavigator
python scripts/smoke_test.py --webshop-home "X:\webshop"
```

It builds `WebAgentTextEnv` through the compat shims and runs reset → search → click → buy, printing
the instruction, the clickables, and the reward. Expected: `Loaded 6910 goals.`, the instruction line,
ten product links after the search, and a reward after `click[buy now]`.

Run it **as a file**, not by piping a here-string into `python -`. Windows PowerShell sends stdin as
ASCII, so a Chinese path gets mangled and the failure looks like
`ModuleNotFoundError: No module named 'shopnavigator'` even though the path is correct.

`Loaded N goals` should be ≈6910 — those are **synthetic** goals built from the attributes file
(`human_goals=False` is the default). Only ~13 of the 1,000 sampled products carry MTurk
instructions, because the 1k catalogue is a random sample of the full 1.18 M, while human
instructions exist only for the annotated products. If the number differs, record the real one.

### 8. Status check, then record it

```powershell
python scripts/check_env.py --webshop-home "X:\webshop"
```

Expect every line to read `[PASS]` (the earlier run failed only because the script defaulted to
`C:\Users\<you>\webshop`). Then record in `PROGRESS.md` (dated): upstream commit SHA, data SHA256s,
package versions, timings, disk usage, every error and its fix. In
[data-and-license.md](data-and-license.md): fill the redistribution row.

## Definition of done for lane A1

- [x] `conda activate webshop` gives Python 3.11.x
- [x] `pip install -r requirements-webshop.txt` finishes without building C extensions
- [x] `en_core_web_sm` loads
- [x] three data files present with recorded SHA256
- [x] `python scripts/verify_data.py --data-dir …` passes all six checks
- [x] `search_engine/resources_1k/documents.jsonl` has ≈1,000 lines
- [x] `python scripts/build_index.py` runs on a clean env without Java
- [x] `python scripts/check_env.py --webshop-home …` reports every check as `[PASS]`
- [x] smoke test prints an instruction and product cards for `search[...]`
- [ ] a 20-step random rollout completes without exception
- [ ] timings, disk usage and errors logged in `PROGRESS.md`

## If it fails

| Failure | Fallback |
| --- | --- |
| `conda` cannot create the env | `py -3.11 -m venv .venv` with CPython 3.11 from python.org |
| `gdown` fails (quota, dead ID) | use the Hugging Face mirror in step 4 — same three files, record the hashes |
| `pip` still tries to build an extension | `pip install --only-binary=:all: -r requirements-webshop.txt` to see which package lacks a wheel, then pin the nearest release that has one |
| `spacy` model version mismatch | `python -m spacy download en_core_web_sm` after activating the env, so it matches the installed spaCy |
| Data file schema mismatch | compare keys with `data/README.md`; a wrong mirror is worse than no mirror |
| You genuinely need the Lucene index | that needs Linux/WSL or a Linux box and `setup.sh`; only worth it if we later show Lucene-vs-BM25 retrieval changes results |

**Hard stop at 4 h.** A failed install with a logged error and a chosen fallback is a valid lane A
result — the brief only requires the check to happen and be reported.
