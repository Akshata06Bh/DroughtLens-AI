# DroughtLens AI

### AI-Powered Climate Analytics & Agricultural Drought Risk Assessment Platform

**Region:** Maharashtra, India — Pune, Solapur, Ahilyanagar, Nashik & Satara  
**Study Period:** 2015–2025

DroughtLens AI is an end-to-end data science platform that combines climate data engineering, statistical analytics, machine learning, and explainable AI to analyze drought-related patterns and agricultural vulnerability across selected districts of Maharashtra.

## Key Features

- **Climate Data Integration:** NASA POWER API integration with real daily and monthly climate datasets.
- **Data Engineering:** Automated data collection, preprocessing, data quality checks, and ETL pipelines.
- **Data Warehouse:** SQLite warehouse with dimensional modeling and multidimensional OLAP analytics.
- **Exploratory Data Analysis:** Climate trends, rainfall distribution, temperature patterns, and district-level comparisons.
- **Statistical Analytics:** Hypothesis testing, correlation, regression, and association rule mining.
- **Machine Learning:** Multiple classification models, model benchmarking, and chronological validation.
- **Explainable AI:** Feature importance, decision-tree rules, and local prediction explanations.
- **Agricultural Vulnerability:** Regional Agricultural Vulnerability Index (RAVI) with sensitivity analysis.
- **Climate Scenario Simulator:** Interactive what-if analysis with out-of-distribution warnings.
- **Interactive Dashboard:** Daily and monthly climate analytics, visualizations, and model insights.

## Technology Stack

- **Languages:** Python, SQL, TypeScript
- **Data Analysis:** Pandas, NumPy, SciPy, Statsmodels
- **Machine Learning:** Scikit-learn
- **Visualization:** Matplotlib, Seaborn, Recharts
- **Database:** SQLite
- **Backend:** FastAPI, Uvicorn
- **Frontend:** React, TypeScript, Tailwind CSS, Vite
- **Data Source:** NASA POWER Agroclimatology API

## Project Architecture

`NASA POWER API → Data Collection → Preprocessing → ETL Pipeline → SQLite Data Warehouse → Analytics & ML → FastAPI → React Dashboard`

## Installation & Execution

### 1. Setup Environment

```powershell
cd DroughtLens_AI
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2. Run Data Pipeline

```powershell
python scripts\verify_env.py
python run_pipeline.py
```

### 3. Run Tests

```powershell
pytest tests -v
```

### 4. Start Backend

```powershell
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

API Documentation: http://localhost:8000/docs

### 5. Start Frontend

Open another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Dashboard: http://localhost:5173

---

**Disclaimer:** Academic analytical and decision-support project. Not an officially validated government or IMD drought forecasting system.

**DroughtLens AI — From Climate Data to Explainable Risk Insights.**
