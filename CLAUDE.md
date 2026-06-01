# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Overview

This is a workspace containing three independent Python projects for noise monitoring data processing and a student management system. All projects share a Python 3.10 virtualenv at `.venv/`.

```
.venv/                           # Python 3.10 virtualenv (shared by all projects)
Noise_Automation_Project/        # Noise ledger automation (pandas + fuzzy matching)
python/                          # Standalone Excel manipulation scripts + Dify uploader
student_management_system/       # FastAPI + Jinja2 web app (in-memory CRUD)
```

## Common Commands

Activate the virtualenv before running anything:
```bash
source .venv/bin/activate
```

Install dependencies (per project):
```bash
pip install -r student_management_system/requirements.txt
pip install -r Noise_Automation_Project/requirements.txt
```

### Student Management System

```bash
cd student_management_system
uvicorn main:app --reload          # Start dev server on port 8000
```

The app is a single-file FastAPI server (`main.py`) with Jinja2 templates in `templates/` and static assets in `static/`. Data is stored in-memory (a Python list); restarting the server clears all data. The frontend is vanilla HTML/CSS/JS — no build step.

### Noise Automation Project

All scripts are standalone — they don't import from each other. Run them directly with `python <script>.py`. Most hardcode input/output file paths and read from `data/raw/` or `excel_update/source/`.

Script categories:
- **Header flattening**: `paipingsuoyin.py` (multi-sheet merge), `yapingduosheet.py` (per-sheet flatten)
- **Fuzzy matching**: `dianweichachong.py` (difflib), `froma.py` (rapidfuzz), `updateAfromB.py` (difflib + multi-sheet target)
- **Merging**: `combzeropoint.py` (glob-based merge with multi-level headers)
- **Dify API**: `dify_upload.py` — uploads files to Dify API and runs workflows; requires `DIFY_API_KEY` env var

Key dependency note: `froma.py` uses `rapidfuzz` which is not in `requirements.txt`. The other matching scripts use stdlib `difflib`.

### Excel Update Pipeline (`excel_update/`)

Source files go in `source/`, the master ledger goes in `target/`, output lands in `output/`. Scripts in the parent `python/` directory are used to drive this pipeline — they reference files by explicit paths.

## Architecture Notes

- **No tests, no CI, no linting/type-checking configuration** exists in any project.
- **File paths are hardcoded** in scripts — they assume you run them from specific working directories. Pay attention to relative paths when executing.
- The noise project's `scripts/` folder is empty — the README references `01_flatten.py` and `02_fuzzy_merge.py` that don't exist yet. The actual working scripts live in the project root and in `python/`.
- `createfile.py` is a one-shot project scaffolding tool that created the `Noise_Automation_Project/` directory structure.
- The `.cursor/` and `.agents/` directories are empty — no custom rules or agent configs.
