# Archived version: phase2-price-only-v1.1

Frozen on 28 November 2026, before any Phase 4 change. This is the price-only
reference that every Phase 4 variant is compared with, and the archived starting
version required by the project brief.

| File | What it is |
|---|---|
| `phase2_algorithm.py` | The Phase 2 algorithm, byte-identical to `Phase2_EzgiDonmez` and `Phase3_EzgiDonmez` |
| `config.json` | Its settings (`Config` defaults) |
| `phase3_backtest.py`, `run_phase3.py` | The Phase 3 simulator and runner, unchanged |
| `phase3_summary.csv` | Phase 3 results of this version (13 weekly decisions, 29 Jun to 21 Sep 2026) |
| `eligible_universe_by_decision.csv` | Assets that passed the data checks at each Phase 3 decision |
| `MANIFEST.json` | Config, evaluation rules (`SimConfig`), decision rule, SHA-256 of the code and of every input file, package versions |

Rules of this archive: the files here are never edited. New market data may enter the
same weekly procedure, but the rules and configuration stay as recorded in `MANIFEST.json`.
To check that a later copy is the same version, compare its SHA-256 with `code_sha256`.
