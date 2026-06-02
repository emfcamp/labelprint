# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

EMF Label Printing — prints asset labels from a [Snipe-IT](https://snipeitapp.com/) inventory system to Zebra label printers via CUPS/lp. Built for EMF Camp asset management.

## Setup

Requires a `.env` file:
```
ASSET_PREFIX=EMF
SNIPEIT_URL=https://assets.orga.emfcamp.org
SNIPEIT_TOKEN=<token>
```

## Commands

```bash
# Run the interactive label printing tool
uv run python -m emf_labelprint_ql.labelprint

# With options
uv run python -m emf_labelprint_ql.labelprint --printer <printer_name> --template box

# Type checking
uv run mypy emf_labelprint_ql/

# Linting
uv run pylint emf_labelprint_ql/
```

No test suite exists in this project.

## Architecture

Three modules plus ZPL template files:

- **`labelprint.py`** — Click CLI entry point and interactive loop. Handles user input, fetches assets from Snipe-IT, formats data, and orchestrates printing. The `do_print()` function runs in an infinite loop, accepting asset IDs on each iteration.

- **`snipeit.py`** — Thin HTTP client wrapping the Snipe-IT REST API (`/api/v1/`). The `SnipeIt` class fetches assets by ID or tag. `ALL_ASSETS` in `labelprint.py` is a lazy-loaded global cache of all hardware — needed because Snipe-IT has no endpoint to query assets checked out *to* a specific asset (used for box contents).

- **`printing.py`** — Sends ZPL to printers via the `lp` command (CUPS). `send_zpl_templated()` builds ZPL recall sequences that reference templates stored on the printer.

- **`templates/*.zpl`** — ZPL label templates. At startup, `load_templates()` uploads every `.zpl` file to the printer's flash storage using `^DFE:<name>` (store) commands. Print jobs then use `^XFE:<name>` (recall) and `^FN`-numbered fields to inject data:
  - FN1 = asset name, FN2 = asset tag, FN3 = QR code URL, FN4 = box contents

Two templates exist:
- `asset.zpl` — 50.8×25.4mm stock, for individual assets
- `box.zpl` — 76.2×50.8mm stock, for storage crates (includes contents field)

## Key Behaviours

- Asset IDs/tags are accepted as comma-separated values and ranges, e.g. `EMF00001,EMF00005-EMF00010`
- `ASSET_PREFIX` (e.g. `EMF`) is prepended to numeric IDs when formatting tags, and stripped when parsing
- Box contents are assembled from: child assets checked out to the box (grouped by model) + the Snipe-IT `Contents` custom field (HTML-unescaped)
- Printer auto-detection uses `lpstat -p` and selects the only available printer; fails if multiple are found
