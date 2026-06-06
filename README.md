# Mental Health Text Classification Platform

## Project Overview

A full-stack prototype for classifying mental-health-related text into categories such as depression, anxiety, schizophrenia, and mixed symptoms. Researchers and engineers can configure experiments from a web dashboard or YAML files, run K-fold cross-validation across classical and deep learning models, and inspect metrics, confusion matrices, and stability charts.

The platform combines a **React dashboard**, a **FastAPI backend**, and a **config-driven ML core** supporting TF-IDF + scikit-learn, char-level RNN/BiLSTM (PyTorch), and BERT fine-tuning (Hugging Face `bert-base-chinese`). Outputs include accuracy, precision, recall, macro-F1, confusion-matrix heatmaps, and easily confused label-pair analysis.

> **Disclaimer:** This is a research and portfolio demo. It does not provide medical advice or clinical diagnosis.

## Key Features

* Multi-model NLP pipeline: TF-IDF + Naive Bayes/Random Forest, char RNN/BiLSTM, BERT fine-tuning
* RESTful FastAPI backend with experiment execution and precomputed result APIs
* React experiment dashboard with configuration, comparison, stability, and results workbench
* YAML-based reproducible experiments with composable configs and deterministic seeds
* K-fold cross-validation with multi-seed stability analysis (mean ± std)
* Confusion-pair diagnostics for clinically similar categories
* Interactive charts: bar plots, line charts, box plots, and confusion-matrix heatmaps
* Sample data auto-generation via `models/scripts/gen_test_data.py`

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Backend** | Python, FastAPI, Uvicorn, Pydantic, PyYAML, pandas |
| **Frontend** | React 18, React Router 6, Vite 5, Tailwind CSS 3, Recharts, Framer Motion |
| **ML / NLP** | PyTorch, Hugging Face Transformers, scikit-learn, NumPy, matplotlib, seaborn |
| **Database** | Not used (prototype) |
| **Infrastructure** | Git, Vite dev proxy, Bash scripts |

## System Architecture

```mermaid
flowchart LR
    User[User] --> Frontend[React Dashboard]
    Frontend -->|REST /api/*| API[FastAPI Backend]
    API -->|subprocess| ML[models/run.py]
    ML --> Artifacts[(results/ tables figures)]
    API --> Artifacts
    Frontend -->|GET /api/result-file| Artifacts
```

1. User configures an experiment in the React UI.
2. Frontend sends parameters to `POST /api/run-experiment`.
3. Backend generates a temporary YAML config and invokes `models/run.py`.
4. Training outputs are saved under `models/results/` and returned as JSON.
5. Precomputed runs in `models/results/final_runs/` can be browsed without retraining.

## Project Structure

```text
Github_Portfolio/
├── README.md
├── LICENSE
├── requirements.txt
├── PROJECT_INFO.md
├── DEMO.md
├── GITHUB_UPLOAD_CHECKLIST.md
├── .env.example
├── .gitignore
├── backend/           # FastAPI service
├── frontend/          # React + Vite dashboard
├── models/            # ML training, configs, scripts
│   ├── configs/       # YAML experiment templates
│   ├── scripts/       # batch runs, data generation
│   ├── src/           # data, features, models, trainers
│   └── results/       # demo metrics and figures
├── docs/              # supplementary documentation
└── screenshots/       # UI demo images
```

## My Contributions

* Designed the end-to-end experiment workflow: YAML configs → training runners → standardized artifacts
* Built the FastAPI backend with experiment execution, final-result APIs, and secure result-file serving
* Implemented the React dashboard with experiment configuration, model comparison, stability views, and results workbench
* Developed multi-model trainers for TF-IDF + ML, char RNN/BiLSTM, and BERT fine-tuning with K-fold CV
* Added evaluation modules for macro metrics, confusion-matrix analysis, and multi-seed stability reporting
* Integrated frontend-to-backend orchestration via Vite proxy and structured API payloads

## Results

### Demo Dataset

Run `python models/scripts/gen_test_data.py` to generate a balanced sample CSV (52 rows, 4 classes). No raw dataset is included in this repository.

### Precomputed Demo Metrics (small-sample runs)

| Model | Accuracy (mean ± std) | Macro-F1 (mean ± std) |
|-------|----------------------:|----------------------:|
| TF-IDF + Naive Bayes | 29.3% ± 8.0% | 11.2% ± 2.4% |
| TF-IDF + Random Forest | 18.7% ± 1.6% | 7.9% ± 0.6% |
| BERT (frozen features) | 44.7% ± 9.3% | 38.7% ± 3.7% |
| Char RNN (demo) | 24.7% ± 16.5% | 14.0% ± 13.4% |
| Char BiLSTM (demo) | 15.3% ± 7.8% | 8.7% ± 4.6% |

### Dashboard Demo Metrics (UI screenshots)

The dashboard screenshots show a richer demo evaluation with BERT reaching **~79.3% accuracy** and **~74.2% macro-F1** across five models (NB, RF, RNN, BiLSTM, BERT) under K-fold CV with multiple random seeds.

## Screenshots

### Dashboard

![Dashboard home](screenshots/01-dashboard.png)

### Experiment Configuration

![Experiment configuration — data settings](screenshots/02-experiment-config-data.png)

![Experiment configuration — feature and model selection](screenshots/03-experiment-config-models.png)

### Results Workbench

![Results workbench](screenshots/04-results-workbench.png)

![Multi-model metrics and stability overview](screenshots/05-results-metrics-stability.png)

![Confusion matrix heatmap and Macro-F1 box plot](screenshots/06-confusion-matrix-boxplot.png)

![Easily confused category-pair analysis](screenshots/07-confusion-pairs.png)

### Model Comparison & Stability

![Model performance comparison](screenshots/08-model-comparison.png)

![Stability analysis across random seeds](screenshots/09-stability-analysis.png)

## How to Run

### Prerequisites

* Python 3.10+
* Node.js 18+

### 1. Install dependencies

```bash
cd Github_Portfolio
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

### 2. Start backend

```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

API docs: `http://127.0.0.1:8000/docs`

### 3. Start frontend

```bash
cd frontend
npm run dev
```

Open `http://127.0.0.1:5188` (Vite proxies `/api` to port 8000).

### 4. Generate sample data (first run)

```bash
cd models
python scripts/gen_test_data.py
```

### 5. Run experiments via CLI (optional)

```bash
cd models
python run.py --config configs/tfidf_nb.yaml
python run.py --config configs/bert.yaml
```

## Future Improvements

* Add Docker Compose for one-command deployment
* Implement real-time inference endpoint with saved model artifacts
* Expand dataset and add proper train/validation/test splits
* Add user authentication and role-based access
* Introduce CI/CD with automated smoke tests
* Add unit tests for trainers, config builder, and API schemas
* Provide English-localized UI labels

## License

MIT License — see [LICENSE](LICENSE).
