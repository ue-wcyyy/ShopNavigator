# Run guide — from a fresh machine to a baseline number

For a teammate with a clean Windows 10/11 machine. About 30 minutes, mostly downloads. Everything
here was executed on 2026-12-14 and produced the numbers at the bottom.

> **Paths:** `X:` is a placeholder for any drive or folder where you keep your projects (for example
> `C:` or `D:`). Nothing in the code depends on that letter.

## 0. You need

- Windows 10/11, **Miniconda** installed (see [env-setup.md](env-setup.md) step 0 if `conda` is not
  recognised), git, a working network.
- Write access to `ue-wcyyy/ShopNavigator` (ask the owner to add you under Settings → Access).

## 1. Get the two repositories

```powershell
cd X:\
git clone https://github.com/ue-wcyyy/ShopNavigator.git
git clone https://github.com/princeton-nlp/WebShop.git webshop
```

`ShopNavigator` is our code; `webshop` is the upstream simulator we wrap. Keep them as siblings —
the scripts take `--webshop-home` pointing at the second one.

## 2. Create the Python 3.11 environment

```powershell
conda create -n webshop python=3.11 -y
conda activate webshop                 # prompt must show (webshop)
cd X:\ShopNavigator
pip install -r requirements-webshop.txt
python -m spacy download en_core_web_sm
python -m pip install pytest
```

Python 3.8 does **not** work (spaCy 3.3 has no wheels any more); 3.11 is what everything was pinned
against. `requirements-webshop.txt` explains each choice in comments.

## 3. Data

The official Google Drive links in `setup.sh` are dead (404 since 2026-12-07). Download the same three
files from the mirror and **check the hashes**:

```powershell
cd X:\webshop\data
$base = "https://huggingface.co/datasets/YWZBrandon/webshop-data/resolve/main"
curl.exe -L -o items_shuffle_1000.json "$base/items_shuffle_1000.json"
curl.exe -L -o items_ins_v2_1000.json  "$base/items_ins_v2_1000.json"
curl.exe -L -o items_human_ins.json    "$base/items_human_ins.json"
Get-FileHash *.json -Algorithm SHA256
```

Expected hashes are in [data-and-license.md](data-and-license.md#provenance-recorded-2026-12-07)
(`30A4765C…`, `F88A3631…`, `CF786675…`). A mismatch means a wrong or truncated file.

```powershell
cd X:\ShopNavigator
python scripts/verify_data.py --data-dir "X:\webshop\data"
```

## 4. Build the search documents

```powershell
python scripts/build_index.py --webshop-home "X:\webshop"
```

Expect `wrote 1000 documents to …\search_engine\resources_1k\documents.jsonl`. Seconds, no Java.

## 5. Check the environment

```powershell
python scripts/check_env.py --webshop-home "X:\webshop"
python -m pytest -q
```

All `[PASS]`, and **20 passed**.

## 6. Run the demo and the baseline

```powershell
python scripts/run_demo.py --webshop-home "X:\webshop" --seed 42 --sweep
python scripts/run_baseline.py --webshop-home "X:\webshop" --goals 10 --seed 42 --out runs/v0.1
```

The demo ends with `BEST: reward=1.0000 product=…`; the baseline prints ten rows and:

```
tasks=10  success=10.0%  mean_reward=0.2445  mean_steps=5.20  violations=49  seconds=0.8x
```

Those numbers are the v0.1 reactive baseline (1 of 10 goals solved). If you get them, your
environment matches everyone else's.

## 7. Reproducibility check (optional but quick)

```powershell
python scripts/run_baseline.py --webshop-home "X:\webshop" --goals 10 --seed 42 --out runs/v0.1b
python scripts/compare_runs.py runs/v0.1/results.json runs/v0.1b/results.json
```

Expected: `identical: 10 tasks — same success, reward, violations, actions`.

## Shorten the commands

Set the path once and drop `--webshop-home`:

```powershell
setx SHOPNAV_WEBSHOP_HOME "X:\webshop"
```

(open a new terminal afterwards). `check_env.py`, `run_demo.py` and `run_baseline.py` all read it.

## When something fails

| Symptom | Cause | Fix |
| --- | --- | --- |
| `conda` is not recognised | Miniconda not initialised | `& "$env:USERPROFILE\miniconda3\shell\condabin\conda-hook.ps1"; conda init powershell`, reopen the window |
| `No module named 'gym'` (or spacy/selenium/flask) | running in `(base)` | `conda activate webshop` — the scripts now print this hint instead of a traceback |
| `ModuleNotFoundError: shopnavigator` | wrong folder, or a non-ASCII path piped through PowerShell stdin | run from `X:\ShopNavigator`; never pipe code via `python -` |
| `Can't find model 'en_core_web_sm'` | model not downloaded in this env | `python -m spacy download en_core_web_sm` |
| `resources_1k/documents.jsonl` missing | documents not built | `python scripts/build_index.py --webshop-home …` |
| `Gym has been unmaintained since 2022…` | gym banner, harmless with numpy 1.26 | ignore |
| different baseline numbers | different data bytes | compare the three SHA256 values above |

## What to read next

- [plan.md](plan.md) — what is being worked on now and who owns it
- [v0.1-test-plan.md](v0.1-test-plan.md) — the L0–L5 layers you just executed
- [PROGRESS.md](../PROGRESS.md) — dated log of what was done and what the numbers were
