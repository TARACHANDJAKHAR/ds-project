#!/usr/bin/env python
# coding: utf-8

# In[55]:


import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import joblib, os, json
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier, StackingClassifier
from xgboost import XGBClassifier
from catboost import CatBoostClassifier
from sklearn.metrics import accuracy_score, classification_report
import warnings
warnings.filterwarnings("ignore")

os.makedirs("data", exist_ok=True)
os.makedirs("static/charts", exist_ok=True)
print("✅ Libraries imported and directories ready")


# In[56]:


df = pd.read_csv("json_to_csv/matches.csv", low_memory=False)
print("Loaded shape:", df.shape)
print(df.head().to_string())

# drop missing winners
df = df.dropna(subset=["winner"])
df["city"] = df["city"].fillna("Unknown")

# normalize season
df["season_start"] = df["season"].astype(str).apply(lambda x: int(x.split("/")[0]) if "/" in str(x) else int(x))

# home advantage
df["home_advantage"] = np.where(
    (df["city"].isin(["Mumbai","Delhi","Kolkata","Chennai"]) & (df["team1"]=="India")) |
    (df["city"].isin(["Sydney","Melbourne","Brisbane"]) & (df["team1"]=="Australia")) |
    (df["city"].isin(["London","Manchester","Nottingham"]) & (df["team1"]=="England")) |
    (df["city"].isin(["Lahore","Karachi"]) & (df["team1"]=="Pakistan")),
    1, 0
)

# neutral venues
df["is_neutral_venue"] = np.where(df["city"].isin(["Dubai","Abu Dhabi","Doha"]), 1, 0)

print("✅ Cleaned data ready:", df.shape)


# In[57]:


X = df[["team1","team2","venue","city","home_advantage","is_neutral_venue"]]
y = df["winner"]

print("Input shape:", X.shape)
print("Unique target classes:", y.nunique())


# In[58]:


categorical = ["team1","team2","venue","city"]
numeric = ["home_advantage","is_neutral_venue"]

preprocessor = ColumnTransformer([
    ("cat", OneHotEncoder(handle_unknown="ignore"), categorical),
    ("num", StandardScaler(), numeric)
])
print("✅ Preprocessor ready")


# In[59]:


xgb = XGBClassifier(
    n_estimators=150, learning_rate=0.05,
    max_depth=5, subsample=0.8,
    colsample_bytree=0.8, random_state=42,
    eval_metric="mlogloss"
)

cat = CatBoostClassifier(
    iterations=150, learning_rate=0.05,
    depth=5, loss_function="MultiClass",
    verbose=0, random_seed=42
)

stack = StackingClassifier(
    estimators=[("xgb", xgb), ("cat", cat)],
    final_estimator=GradientBoostingClassifier(
        n_estimators=100, learning_rate=0.05, max_depth=3, random_state=42
    ),
    n_jobs=1
)

pipeline = Pipeline([
    ("pre", preprocessor),
    ("model", stack)
])

print("✅ Models built")


# In[60]:


# Remove very rare teams (with < 2 wins)
team_counts = y.value_counts()
valid_teams = team_counts[team_counts >= 2].index
X = X[y.isin(valid_teams)]
y = y[y.isin(valid_teams)]

# Now split safely
from sklearn.model_selection import train_test_split
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)

print(f"✅ Split done — train: {X_train.shape}, test: {X_test.shape}, classes: {len(valid_teams)}")


# In[61]:


print("🚀 Training started...")
pipeline.fit(X_train, y_train)
print("✅ Training complete!")
y_pred = pipeline.predict(X_test)

acc = accuracy_score(y_test, y_pred)
print(f"🎯 Accuracy: {acc:.4f}\n")
print(classification_report(y_test, y_pred))

# Save model
joblib.dump(pipeline, "data/winner_model.pkl")
print("✅ Model saved to data/winner_model.pkl")


# In[66]:


from sklearn.preprocessing import LabelEncoder
import matplotlib
matplotlib.use("Agg")  # non-GUI backend, safe for scripts


# Encode team names -> integers
le = LabelEncoder()
y_encoded = le.fit_transform(y)

# Fit XGB for feature importance visualization
xgb.fit(pd.get_dummies(X, drop_first=True), y_encoded)

importances = xgb.feature_importances_
plt.figure(figsize=(12,6))
plt.barh(range(len(importances)), importances)
plt.title("Feature Importances (XGBoost)")
plt.xlabel("Importance")
plt.ylabel("Feature Index")
plt.tight_layout()
plt.savefig("static/charts/feature_importance.png")
plt.close()
print("✅ static/charts/feature_importance.png saved")


# In[74]:


def predict_match(team1, team2, venue, city):
    new = pd.DataFrame({
        "team1": [team1],
        "team2": [team2],
        "venue": [venue],
        "city": [city],
        "home_advantage": [0],
        "is_neutral_venue": [1 if city in ["Dubai","Abu Dhabi","Doha"] else 0]
    })
    proba = pipeline.predict_proba(new)[0]
    pred = pipeline.named_steps["model"].final_estimator_.classes_[np.argmax(proba)]
    conf = np.max(proba)
    print(f"🏏 Predicted Winner: {pred}  |  Confidence: {conf*100:.2f}%")

# example
predict_match("India","Australia","Lord's","London")


# In[75]:


pred_df = X_test.copy()
pred_df["actual_winner"] = y_test
pred_df["predicted_winner"] = y_pred
pred_df.to_csv("data/predictions.csv", index=False)

summary = {
    "accuracy": float(acc),
    "total_matches": int(len(df)),
    "unique_teams": int(len(pd.unique(df[["team1","team2"]].values.ravel()))),
    "unique_venues": int(df["venue"].nunique())
}

with open("data/summary.json","w") as f:
    json.dump(summary, f, indent=2)

print("✅ Saved predictions and summary")


# In[77]:


print("Charts in static/charts:")
for f in os.listdir("static/charts"):
    print(" -", f)
print("\nData files in data/:")
for f in os.listdir("data"):
    print(" -", f)

