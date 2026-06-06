# DEMO

Quick walkthrough for recruiters and interviewers. Estimated time: 3–5 minutes.

## 1. Login

No authentication is required. Start the backend and frontend, then open:

```
http://127.0.0.1:5188
```

The dashboard loads immediately. A green status bar confirms the experiment service is connected.

## 2. Main Workflow

```
Dashboard → Experiment Config → Run Experiment → Results Analysis
                ↓
         Model Compare / Stability Analysis
```

**Step-by-step:**

1. **Home** — Review dataset summary, experiment count, and latest metrics.
2. **Experiment Config** — Select TF-IDF or BERT features, choose a model (NB recommended for quick demo), set K-fold = 5 and seed = 42.
3. **Start Experiment** — Click "开始实验" (Start Experiment). TF-IDF + NB completes in under a minute.
4. **Results** — View accuracy, precision, recall, F1, confusion matrix, and training logs.
5. **Compare** — Switch to Model Compare to see all five models side by side.
6. **Stability** — Check performance variance across random seeds (42, 52, 62, 72, 82).

## 3. Core Functions

| Page | Function |
|------|----------|
| **Home** | Dashboard overview with dataset and experiment summary |
| **Experiment Config** | Configure data, features (TF-IDF/BERT), model, CV, and seed |
| **Data Analysis** | Dataset exploration and distribution view |
| **Model Compare** | Bar chart comparing NB, RF, RNN, BiLSTM, BERT metrics |
| **Stability Analysis** | Line charts of accuracy and macro-F1 across random seeds |
| **Results** | Interactive workbench: metrics, confusion matrix, logs, config |

### API Endpoints (Backend)

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Service health check |
| POST | `/api/run-experiment` | Run a new experiment synchronously |
| GET | `/api/final-results` | List precomputed experiment results |
| GET | `/api/final-result/{name}` | Get details for one experiment |
| GET | `/api/result-file?path=...` | Serve result images (confusion matrices) |

## 4. Example Results

### Model Comparison (Dashboard Demo)

| Model | Accuracy | Macro-F1 |
|-------|----------|----------|
| NB | 0.682 ± 0.024 | 0.612 ± 0.031 |
| RF | 0.721 ± 0.019 | 0.658 ± 0.027 |
| RNN | 0.695 ± 0.028 | 0.631 ± 0.035 |
| BiLSTM | 0.748 ± 0.021 | 0.691 ± 0.024 |
| BERT | 0.793 ± 0.017 | 0.742 ± 0.021 |

### Stability Summary

* Overall accuracy: **0.728 ± 0.041**
* Overall macro-F1: **0.665 ± 0.048**
* BERT shows the highest and most stable performance across all seeds.

### Confusion Matrix

6-class classification including: depression, anxiety, schizophrenia, depression with anxiety, bipolar, and normal. Diagonal values are highest, indicating correct predictions dominate.

## 5. Screenshot List

| # | File | Description |
|---|------|-------------|
| 1 | `screenshots/01-dashboard.png` | Home dashboard with summary cards |
| 2 | `screenshots/02-experiment-config-data.png` | Data settings and path configuration |
| 3 | `screenshots/03-experiment-config-models.png` | Feature and model selection |
| 4 | `screenshots/04-results-workbench.png` | Results workbench with experiment list |
| 5 | `screenshots/05-results-metrics-stability.png` | Multi-model metrics table and stability chart |
| 6 | `screenshots/06-confusion-matrix-boxplot.png` | Confusion matrix heatmap and F1 box plot |
| 7 | `screenshots/07-confusion-pairs.png` | Easily confused category-pair ranking |
| 8 | `screenshots/08-model-comparison.png` | Model performance bar chart |
| 9 | `screenshots/09-stability-analysis.png` | Stability line charts across seeds |
