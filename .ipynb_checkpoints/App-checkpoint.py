# App.py
from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin, current_user
import pandas as pd
import json, os
import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score

app = Flask(__name__)
app.secret_key = "replace_this_with_a_random_secret"  # change for production

# Flask-Login setup
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

USERS_FILE = "data/users.json"

# Simple user class
class User(UserMixin):
    def __init__(self, id_, name):
        self.id = id_
        self.name = name

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return {}

def save_users(u):
    with open(USERS_FILE, "w") as f:
        json.dump(u, f, indent=2)

@login_manager.user_loader
def load_user(user_id):
    users = load_users()
    if user_id in users:
        return User(user_id, users[user_id]['name'])
    return None

# --- helpers to load summary + preds + data ---
def load_summary():
    path = "data/summary.json"
    if os.path.exists(path):
        with open(path,"r") as f:
            return json.load(f)
    return {}

def load_predictions_df():
    path = "data/predictions.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame(columns=['visitorid','purchase_probability'])

def load_cleaned_events():
    path = "data/cleaned_events.csv"
    if os.path.exists(path):
        return pd.read_csv(path, parse_dates=['timestamp'])
    return pd.DataFrame()

def load_user_features():
    path = "data/user_features.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()

# --- main dashboard ---
@app.route('/')
def dashboard():
    summary = load_summary()
    preds = load_predictions_df().nlargest(15, 'purchase_probability')
    return render_template("index.html", summary=summary, predictions=preds.to_dict(orient='records'))

# --- category time chart page ---
@app.route('/category-time')
@login_required
def category_time():
    # simple page view; chart data via API below
    return render_template("category_time.html")

@app.route('/api/category-time-data')
@login_required
def api_category_time():
    """
    Returns daily counts per category for top N categories.
    Query params:
     - top (int): number of top categories to return (default 5)
     - days (int): last n days to include (optional)
    """
    top_n = int(request.args.get('top', 5))
    days = request.args.get('days', None)
    events = load_cleaned_events()
    if events.empty:
        return jsonify({"error":"no cleaned events found"}), 400
    events['date'] = pd.to_datetime(events['timestamp']).dt.date
    # require category linkage in events (categoryid column from earlier merge)
    if 'categoryid' not in events.columns:
        return jsonify({"error":"events missing categoryid column. Re-run prepare_data/merge step."}), 400

    # top categories by total events
    top_cats = (events.groupby('categoryid')['event']
                .count()
                .sort_values(ascending=False)
                .head(top_n).index.tolist())

    df = events[events['categoryid'].isin(top_cats)].copy()
    if days:
        import datetime
        cutoff = pd.to_datetime(df['date'].max()) - pd.Timedelta(days=int(days))
        df = df[pd.to_datetime(df['date']) >= cutoff]

    pivot = (df.groupby(['date','categoryid'])['event'].count()
               .reset_index()
               .pivot(index='date', columns='categoryid', values='event')
               .fillna(0))
    pivot.index = pivot.index.astype(str)
    return jsonify({
        "dates": pivot.index.tolist(),
        "series": { str(col): pivot[col].tolist() for col in pivot.columns }
    })

# --- user segmentation page ---
@app.route('/segmentation')
@login_required
def segmentation():
    return render_template("segmentation.html")

@app.route('/api/segmentation-data')
@login_required
def api_segmentation_data():
    """
    Returns counts for high/medium/low segments OR list of users in a segment.
    Query params:
      - mode=count  (default) -> return counts
      - mode=list & segment=high/medium/low -> return sample users
    """
    mode = request.args.get('mode','count')
    preds = load_predictions_df()
    if preds.empty:
        return jsonify({"error":"no predictions.csv"}), 400

    if mode == 'count':
        high = int((preds['purchase_probability'] > 0.7).sum())
        mid  = int(((preds['purchase_probability']>0.4)&(preds['purchase_probability']<=0.7)).sum())
        low  = int((preds['purchase_probability']<=0.4).sum())
        return jsonify({"high":high,"medium":mid,"low":low})
    else:
        seg = request.args.get('segment','high')
        if seg == 'high':
            sel = preds[preds['purchase_probability']>0.7]
        elif seg == 'medium':
            sel = preds[(preds['purchase_probability']>0.4)&(preds['purchase_probability']<=0.7)]
        else:
            sel = preds[preds['purchase_probability']<=0.4]
        # return top 200 users in that segment
        return jsonify(sel.sort_values('purchase_probability', ascending=False).head(200).to_dict(orient='records'))

# --- model comparison page ---
@app.route('/model-compare')
@login_required
def model_compare():
    # page; metrics via API
    return render_template("model_compare.html")

@app.route('/api/model-comparison')
@login_required
def api_model_comparison():
    """
    Loads saved models if available:
      - data/purchase_model.pkl (RandomForest)
      - data/purchase_model_lr.pkl (LogisticRegression)
    If LR missing it will train a quick LR on user_features.csv (if available).
    Returns classification metrics and ROC AUC.
    """
    out = {}
    # load user features for training if needed
    uf = load_user_features()
    if uf.empty:
        return jsonify({"error":"user_features.csv missing. Run feature pipeline."}), 400

    features = [c for c in uf.columns if c not in ('visitorid','label')]
    X = uf[features].fillna(0)
    y = uf['label']
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

    # RandomForest metrics (if model file exists)
    rf_path = "data/purchase_model.pkl"
    if os.path.exists(rf_path):
        rf = joblib.load(rf_path)
        y_pred = rf.predict(X_test)
        y_prob = rf.predict_proba(X_test)[:,1]
        out['random_forest'] = {
            "classification_report": classification_report(y_test, y_pred, output_dict=True),
            "roc_auc": float(round(roc_auc_score(y_test, y_prob),4))
        }
    else:
        out['random_forest'] = {"error":"data/purchase_model.pkl not found"}

    # Logistic Regression (try load, otherwise train and save)
    lr_path = "data/purchase_model_lr.pkl"
    if os.path.exists(lr_path):
        lr = joblib.load(lr_path)
    else:
        lr = LogisticRegression(max_iter=200, class_weight='balanced')
        lr.fit(X_train, y_train)
        joblib.dump(lr, lr_path)

    y_pred_lr = lr.predict(X_test)
    y_prob_lr = lr.predict_proba(X_test)[:,1]
    out['logistic_regression'] = {
        "classification_report": classification_report(y_test, y_pred_lr, output_dict=True),
        "roc_auc": float(round(roc_auc_score(y_test, y_prob_lr),4))
    }
    return jsonify(out)

# --- Login / Logout routes ---
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'GET':
        return render_template("login.html")
    users = load_users()
    username = request.form.get('username')
    password = request.form.get('password')
    # simple plaintext check from users.json (for demo only!)
    if username in users and users[username]['password'] == password:
        user = User(username, users[username]['name'])
        login_user(user)
        flash("Logged in", "success")
        next_page = request.args.get('next') or url_for('dashboard')
        return redirect(next_page)
    flash("Invalid credentials", "danger")
    return redirect(url_for('login'))

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out", "info")
    return redirect(url_for('login'))

# --- APIs used by old pages ---
@app.route('/api/summary')
@login_required
def api_summary():
    return jsonify(load_summary())

@app.route('/api/predictions')
@login_required
def api_predictions():
    return jsonify(load_predictions_df().to_dict(orient='records'))

if __name__ == "__main__":
    app.run(debug=True)
