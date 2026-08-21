# 🏏 Winner Prediction System / Cricket Analytics

A comprehensive, production-ready ODI cricket analytics and machine-learning application. 
It allows users to explore historical matches, analyze team statistics, and predict the likely winner of future matches using pre-match information via an interactive Flask web interface.

## 🚀 Live Demo

**Live Application:** [winner-prediction-system.onrender.com](https://winner-prediction-system.onrender.com/)

> The application is successfully deployed on Render!

---

## 📸 Application Walkthrough

### 🏠 Dashboard
![Dashboard](screenshots/home.png)

The dashboard provides an overview of the cricket dataset, including match statistics, top performing teams, popular venues, and temporal analytical visualizations.

### 🏏 Match Explorer
![Match Explorer](screenshots/matches_exapmle.png)

Allows users to efficiently browse, filter, and explore historical ODI matches available in the dataset using a paginated, interactive table.

### 🔮 Match Winner Prediction
![Match Winner Prediction](screenshots/winner_perdiction.png)

Users can select relevant pre-match information (teams and venue) and obtain an ML-based winner prediction, complete with visual probability breakdowns and confidence scores.

---

## 🌟 Features

- **Historical Match Exploration:** Browse and filter through decades of ODI matches.
- **Match Statistics:** Quick summaries of match outcomes, runs, and wickets.
- **Team Performance Analysis:** Analytical breakdown of team performance into High, Medium, and Low tiers.
- **Interactive Visualizations:** Chart.js integration for dynamic trend analysis.
- **Match Winner Prediction:** Ensemble ML model predictions based on historical contexts.
- **Machine-Learning Model Comparison:** Transparent readout of model accuracy, metrics, and architecture.
- **Authentication:** Secure login system using `werkzeug.security` password hashing.

---

## 🧠 Machine Learning

The application predicts the **Winner** of an ODI cricket match.

**Input Features:**
- Team 1 & Team 2
- Venue & City
- Home-ground advantage (Engineered feature)
- Neutral venue status (Engineered feature)

**Models Used:**
The core of the prediction engine relies on an ensemble approach using a **Stacking Classifier**:
- **Base Estimators:** XGBoost, CatBoost, RandomForest
- **Meta-Estimator:** Gradient Boosting Classifier

**Evaluation:**
The model achieves approximately ~62-68% accuracy depending on the venue fragmentation, demonstrating strong predictive capabilities based purely on historical foundational team strengths.

---

## 📊 Dataset

- **Source:** Historical ODI cricket match data.
- **Scope:** Contains match information spanning decades of men's ODI cricket.
- **Volume:** Approximately 2,500 cleaned and processed matches used for training and analytics.

---

## 🛠️ Technology Stack

- **Backend:** Python, Flask, Gunicorn
- **Data & ML:** Pandas, NumPy, Scikit-Learn, XGBoost, CatBoost
- **Frontend:** HTML5, Vanilla CSS, JavaScript (Chart.js)
- **Deployment:** Render

---

## 📁 Project Structure

```text
Winner-Prediction-System/
├── App.py                  # Main Flask application and routing
├── data/                   # Required application data (matches, model, users)
│   ├── cleaned_matches.csv
│   ├── summary.json
│   ├── users.json
│   └── winner_model.pkl
├── json_to_csv/            # Raw CSV datasets
├── services/               # Business logic & ML inference Singletons
├── static/                 # CSS and generated static charts
├── templates/              # HTML Jinja2 templates
├── render.yaml             # Render infrastructure configuration
├── requirements.txt        # Python dependencies
└── start.sh                # Local startup script
```

---

## 🚀 Local Setup

### 1. Clone the repository
```bash
git clone https://github.com/yourusername/Winner-Prediction-System.git
cd Winner-Prediction-System
```

### 2. Create a Virtual Environment & Install Dependencies
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Setup Environment Variables
Copy the example environment file:
```bash
cp .env.example .env
```
Ensure you set a unique `FLASK_SECRET_KEY` inside `.env`.

### 4. Run the Application
The application is configured to run using Gunicorn for high reliability. Use the provided startup script:
```bash
chmod +x start.sh
./start.sh
```
Or run directly via Gunicorn:
```bash
PORT=8000 gunicorn App:app
```
Visit `http://localhost:8000` to view the dashboard!

---

## ☁️ Deployment

The application is production-ready and configured for **Render**. It uses `gunicorn App:app` as the startup command and binds dynamically to Render's provided `$PORT`. A `render.yaml` Blueprint is included for automated Infrastructure-as-Code deployment.

---

## 🔧 Troubleshooting

- **Port 8000 already in use:** Run `lsof -i :8000` and `kill -9 <PID>` to clear the port.
- **Module not found:** Ensure you have activated the virtual environment (`source venv/bin/activate`) before running the server.
- **Data files not found:** Ensure `json_to_csv/matches.csv` and `data/summary.json` exist. The application uses `BASE_DIR` paths and requires the raw data to be present on first boot.

---

## 🔮 Future Improvements

- Migrate the in-memory Pandas caching to a lightweight PostgreSQL database for improved memory scalability.
- Integrate real-time sports APIs to automatically fetch and append recent matches to the dataset.
- Implement User Profiles to save prediction histories and customized dashboard views.
