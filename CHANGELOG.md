# Changelog

All notable changes to this project are documented here. Format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/); versions follow the course milestone tags.

Each release must ship a short change log plus a reproducible demonstration or test run.

## [Unreleased]

### Added

- Repository skeleton: package layout under `src/shopnavigator/`, `docs/`, `configs/`, `data/`,
  `evaluation/`, `tests/`, `scripts/`, GitHub CI and issue/PR templates.
- `Store` adapter over the upstream WebShop text environment, validated action whitelist, stdlib
  BM25 shim and environment/data verification scripts.
- Reactive baseline (B1) runner with per-task traces; 10 goals, seed 42: 10% success, mean reward
  0.2445.
- Constraint-aware policy: per-candidate attribute/option/price verification, query reformulation,
  candidate paging and confirm-before-buy; structured-goal pilot 90% success (10 goals, seed 42).
- Streamlit UI (`app.py`): connect to the WebShop checkout, WebShop goals by index or custom text
  via `parse_goal`, editable checklist, per-constraint evidence tables, simulated purchase
  confirmation, replay of saved runs.
- Trace files per task (`runs/<out>/traces/task-*.json`) and `scripts/replay_run.py`.
- Constraint parser part 1 (budget + labelled options) with tests, and `scripts/verify_parser.py`
  (validated against all 6,910 WebShop goals).
- Config loader (`configs/default.yaml`): positive step/time caps and navigation-whitelist
  validation, enforced by the runner and UI (`--max-steps`, `--timeout-seconds`, `SHOPNAV_*`
  overrides); PyYAML added to `requirements-webshop.txt`.

### Changed

- Runner reports `checklist_success` alongside the upstream success rate; parser/checker and
  text-only evaluation are the next v0.2 items.

### Fixed

- `xx-large` no longer matched to `x-large` (exact option values win), the evidence panel shows a
  per-constraint check table, and the UI budget widget accepts the no-price goals.

## [0.1.0] — v0.1 feasibility and baseline — _measured 2026-12-14, not tagged_

- Simulated WebShop pilot (1,000 products, 6,910 goals), data verification, environment check.
- `Store` adapter and reactive baseline (B1): 10 goals, seed 42 — 10% success, mean reward 0.2445,
  49 violations.
- Repeated on a second machine (macOS, 2026-12-23) and in a fresh clone (2026-12-24) with the same
  baseline result; the fresh-clone comparison is `identical: 10 tasks — same success, reward,
  violations, actions`.

## [0.2.0] — v0.2 integrated end-to-end workflow — _in progress_

- Constraint-aware navigation, Streamlit UI (custom text + editable checklist), trace/replay and
  config caps are in place.
- Pending: parser part 2 (product type + attributes), the constraint checker, text-only evaluation,
  UI auto-fill and the final comparison table.

## [1.0.0] — v1.0 tested product and final evidence — _planned_

- 40-task evaluation, 15 difficult cases, baseline comparison, usability review.
- Final report, known limitations, demonstration.
- TODO: fill in on release.

[Unreleased]: https://github.com/ue-wcyyy/ShopNavigator/compare/v1.0.0...HEAD
