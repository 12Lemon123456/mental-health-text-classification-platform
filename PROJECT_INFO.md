# PROJECT_INFO

## Project Name

**Mental Health Text Classification Platform**

## Project Type

Full-stack AI application prototype — NLP text classification with experiment management dashboard.

## Tech Stack

| Category | Stack |
|----------|-------|
| Backend | Python, FastAPI, Uvicorn, Pydantic |
| Frontend | React 18, Vite 5, Tailwind CSS 3, Recharts |
| ML / NLP | PyTorch, Hugging Face Transformers, scikit-learn |
| Config | YAML with `extends` inheritance |
| Visualization | matplotlib, seaborn, Recharts |

## Dataset

* **Not included** in this portfolio repository (privacy and size).
* Sample data can be auto-generated: `python models/scripts/gen_test_data.py`
* Expected CSV format: `text` (string), `label` (category name)
* Demo categories: depression, anxiety, schizophrenia, depression with anxiety

## Architecture

```
React Dashboard (frontend/)
        ↓ REST API
FastAPI Backend (backend/)
        ↓ subprocess
ML Training Core (models/run.py)
        ↓
results/ — metrics, figures, tables
```

Three-layer design:
1. **Presentation** — experiment config, model comparison, stability charts, results workbench
2. **API** — health check, run experiment, browse final results, serve result files
3. **ML** — feature extraction, model training, K-fold CV, evaluation, export

## My Contributions

* End-to-end system design and implementation (frontend + backend + ML pipeline)
* FastAPI REST API with experiment orchestration and result serving
* React dashboard with 6 functional pages and interactive visualizations
* Multi-model training framework (TF-IDF+ML, RNN/BiLSTM, BERT)
* Cross-validation, stability analysis, and confusion-pair diagnostics
* Portfolio packaging: sanitized repo structure for public GitHub upload

## Key Features

* Configurable experiment pipeline (dataset, feature, model, CV folds, seed)
* Five model families: Naive Bayes, Random Forest, RNN, BiLSTM, BERT
* Two feature modes: TF-IDF and BERT embeddings
* K-fold cross-validation with mean ± std reporting
* Multi-seed stability analysis for classical ML models
* Confusion matrix heatmaps and easily confused category-pair tables
* Precomputed demo results browsable without retraining
* Auto-generated sample dataset for quick local testing

## Results

| Context | Best Model | Key Metric |
|---------|-----------|------------|
| Small-sample formal runs | BERT (frozen) | 44.7% accuracy, 38.7% macro-F1 |
| Dashboard demo (screenshots) | BERT | 79.3% accuracy, 74.2% macro-F1 |
| Stability analysis | BERT | Lowest variance across 5 random seeds |

Precomputed artifacts included:
* `models/results/final_runs/` — 5 experiment summaries + confusion matrices
* `models/results/formal/mental_illness/` — model comparison figures

## Suitable Job Roles

* Python Developer
* Backend Developer (FastAPI)
* Frontend Developer (React)
* AI Application Developer
* Machine Learning Engineer
* NLP Engineer
* Data Scientist (NLP)
* Full-Stack ML Engineer
* MLOps Engineer (Junior)
