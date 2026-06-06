# GitHub Upload Checklist

Use this checklist before pushing `Github_Portfolio/` to a public repository.

## Documentation

- [x] **README.md** — English, portfolio-oriented, with screenshots and run instructions
- [x] **PROJECT_INFO.md** — Project summary for recruiters
- [x] **DEMO.md** — Step-by-step demo walkthrough
- [x] **LICENSE** — MIT License included
- [x] **requirements.txt** — Combined Python dependencies
- [x] **.env.example** — Placeholder environment variables (no real secrets)
- [x] **.gitignore** — Excludes node_modules, venv, logs, weights, data, .env

## Screenshots

- [x] `screenshots/01-dashboard.png`
- [x] `screenshots/02-experiment-config-data.png`
- [x] `screenshots/03-experiment-config-models.png`
- [x] `screenshots/04-results-workbench.png`
- [x] `screenshots/05-results-metrics-stability.png`
- [x] `screenshots/06-confusion-matrix-boxplot.png`
- [x] `screenshots/07-confusion-pairs.png`
- [x] `screenshots/08-model-comparison.png`
- [x] `screenshots/09-stability-analysis.png`

## Architecture

- [x] Mermaid diagram in `README.md`
- [x] Detailed architecture doc in `docs/architecture.md`

## Security Review

- [x] No API keys, passwords, or tokens in source files
- [x] No raw datasets included (`models/data/` excluded)
- [x] No model weight files (`.pt`, `.pth`, `.ckpt`)
- [x] No log files included
- [x] Runtime configs with absolute local paths **removed**
- [x] No `.env` files (only `.env.example`)

## Code Structure

- [x] `backend/` — FastAPI service (path updated to `models/`)
- [x] `frontend/` — React app (no `node_modules/`, no `dist/`)
- [x] `models/` — ML core source + demo results
- [x] `screenshots/` — 9 UI demo images

## Pre-Upload Commands

```bash
cd Github_Portfolio

# Verify no secrets
grep -rIinE '(api_key|secret_key|password\s*=)' --include='*.py' --include='*.js' --include='*.env' . | grep -v node_modules | grep -v '.env.example'

# Verify structure
ls -la README.md LICENSE requirements.txt .gitignore .env.example
ls backend/ frontend/ models/ screenshots/

# Test backend starts
pip install -r requirements.txt
python -m uvicorn backend.main:app --port 8000 &
curl http://127.0.0.1:8000/api/health

# Test frontend builds
cd frontend && npm install && npm run build
```

## Ready to Upload?

| Check | Status |
|-------|--------|
| README complete | ✅ |
| Screenshots present (9/9) | ✅ |
| Architecture diagram present | ✅ |
| Sensitive info cleaned | ✅ |
| requirements.txt exists | ✅ |
| LICENSE exists | ✅ |
| .gitignore exists | ✅ |
| Can upload to GitHub | ✅ |

### Optional Before Upload

- [ ] Add English UI labels (current UI is partially Chinese)
- [ ] Record a 2-minute demo GIF for README
- [ ] Add GitHub Actions CI for `npm run build` + API health check
- [ ] Create a separate public repo (do not upload the conda environment parent folder)
