# System Architecture

## Overview

Three-layer architecture: React frontend, FastAPI backend, Python ML core.

## Component Diagram

```mermaid
flowchart TB
    subgraph Frontend["frontend/ — React + Vite"]
        UI[Dashboard UI]
        API_Client[experimentApi.js]
    end

    subgraph Backend["backend/ — FastAPI"]
        Routes["/api/run-experiment\n/api/final-results\n/api/result-file"]
        ConfigBuilder[config_builder.py]
        Runner[runner.py — subprocess]
        ResultReader[result_reader.py]
    end

    subgraph ML["models/ — Training Core"]
        RunPy[run.py]
        Configs[configs/*.yaml]
        Trainers[trainers/]
        Eval[evaluation/]
        Results[results/]
    end

    UI --> API_Client
    API_Client -->|HTTP| Routes
    Routes --> ConfigBuilder
    Routes --> Runner
    Routes --> ResultReader
    ConfigBuilder -->|temp YAML| RunPy
    Runner -->|subprocess| RunPy
    RunPy --> Trainers
    Trainers --> Eval
    Eval --> Results
    ResultReader --> Results
    API_Client -->|GET result-file| Results
```

## Data Flow

1. User selects experiment parameters in React UI.
2. Frontend POSTs JSON to `/api/run-experiment`.
3. Backend generates a runtime YAML config in `models/runtime_configs/`.
4. Backend spawns `python models/run.py --config <yaml>`.
5. ML core trains, evaluates, and writes artifacts to `models/results/`.
6. Backend reads summary CSV and confusion matrix path, returns JSON.
7. Frontend renders metrics and loads images via `/api/result-file`.

## Directory Responsibilities

| Directory | Role |
|-----------|------|
| `frontend/src/pages/` | UI pages: Home, Experiment, Compare, Stability, Results |
| `frontend/src/api/` | API client and payload builders |
| `backend/routes/` | FastAPI route handlers |
| `backend/services/` | Config generation, subprocess runner, result reader |
| `models/src/trainers/` | ML/DL/BERT training with K-fold CV |
| `models/src/evaluation/` | Metrics, stability, confusion-pair analysis |
| `models/configs/` | Base YAML templates for each model type |
| `models/results/` | Demo metrics, figures (no raw data or weights) |

## API Contract

### POST /api/run-experiment

```json
{
  "dataset_name": "test_data.csv",
  "feature_type": "tfidf",
  "model_type": "nb",
  "k_fold": 5,
  "seed": 42,
  "stability_enabled": false,
  "cv_shuffle": true
}
```

### GET /api/final-results

Returns a list of precomputed experiments from `models/results/final_runs/`.

### GET /api/result-file?path=results/...

Serves PNG files from `models/results/` with path-traversal protection.
