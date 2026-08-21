import os
import json
import pandas as pd
from flask import Flask, render_template, jsonify, request, redirect, url_for, flash
from flask_login import LoginManager, login_user, logout_user, login_required, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

# Import our new services
from services.data import data_service
from services.ml import ml_service

app = Flask(__name__)

# Use environment variable for secret key (with safe fallback for development ONLY)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-fallback-key-please-change-in-prod")

# Flask-Login setup
login_manager = LoginManager()
login_manager.login_view = "login"
login_manager.init_app(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
USERS_FILE = os.path.join(BASE_DIR, "data", "users.json")

class User(UserMixin):
    def __init__(self, id_, name):
        self.id = id_
        self.name = name

def load_users():
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, "r") as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading users: {e}")
    return {}

def save_users(u):
    try:
        with open(USERS_FILE, "w") as f:
            json.dump(u, f, indent=2)
    except Exception as e:
        print(f"Error saving users: {e}")

def migrate_passwords():
    """Hashes any plaintext passwords in users.json on startup."""
    users = load_users()
    changed = False
    for username, data in users.items():
        if "password" in data and not data["password"].startswith("scrypt:"):
            # It's a plaintext password (or old hash format), hash it!
            print(f"Migrating password for user: {username}")
            data["password"] = generate_password_hash(data["password"])
            changed = True
    if changed:
        save_users(users)

# Run migration on import/startup
migrate_passwords()

@login_manager.user_loader
def load_user(user_id):
    users = load_users()
    if user_id in users:
        return User(user_id, users[user_id]['name'])
    return None

# --- Health Endpoint ---
@app.route('/health')
def health():
    """Simple health check endpoint for Render deployment."""
    return jsonify({"status": "ok"})

# --- Error Handlers ---
@app.errorhandler(404)
def not_found_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Endpoint not found"}), 404
    return render_template('error.html', error_msg="The page you are looking for does not exist."), 404

@app.errorhandler(500)
def internal_error(error):
    if request.path.startswith('/api/'):
        return jsonify({"error": "Internal server error"}), 500
    return render_template('error.html', error_msg="An unexpected error occurred. Please try again later."), 500

# --- main dashboard ---
@app.route('/')
def dashboard():
    summary = data_service.get_summary()
    matches = data_service.get_matches_df()
    
    if not matches.empty:
        total_teams = len(set(matches['team1'].tolist() + matches['team2'].tolist()))
        total_venues = matches['venue'].nunique()
        completed_matches = matches[matches['winner'] != 'Unknown'].shape[0]
        no_result_matches = matches[matches['winner'] == 'Unknown'].shape[0]
        
        summary['total_teams'] = total_teams
        summary['total_venues'] = int(total_venues)
        summary['completed_matches'] = int(completed_matches)
        summary['no_result_matches'] = int(no_result_matches)
        
        # Top teams by wins
        top_teams = matches[matches['winner'] != 'Unknown']['winner'].value_counts().head(10).to_dict()
        summary['top_teams_list'] = [{'team': team, 'wins': int(wins)} for team, wins in top_teams.items()]
    
    return render_template("index.html", summary=summary)

# --- matches over time chart page ---
@app.route('/category-time')
@login_required
def category_time():
    return render_template("category_time.html")

@app.route('/api/category-time-data')
@login_required
def api_category_time():
    top_n = int(request.args.get('top', 5))
    group_by = request.args.get('group_by', 'season')
    matches = data_service.get_matches_df()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    if group_by == 'season':
        season_counts = matches['season'].value_counts().sort_index()
        labels = [str(s) for s in season_counts.index]
        data = [int(c) for c in season_counts.values]
        return jsonify({"labels": labels, "data": data, "group_by": "season"})
    else:
        top_venues = matches['venue'].value_counts().head(top_n).index.tolist()
        matches_filtered = matches[matches['venue'].isin(top_venues)].copy()
        matches_filtered['year'] = pd.to_datetime(matches_filtered['date'], errors='coerce').dt.year
        
        pivot = (matches_filtered.groupby(['year', 'venue'])['match_id']
                 .count()
                 .reset_index()
                 .pivot(index='year', columns='venue', values='match_id')
                 .fillna(0))
        
        return jsonify({
            "labels": [str(int(y)) for y in pivot.index if not pd.isna(y)],
            "series": { str(col): [int(x) for x in pivot[col].tolist()] for col in pivot.columns },
            "group_by": "venue"
        })

# --- team segmentation page ---
@app.route('/segmentation')
@login_required
def segmentation():
    return render_template("segmentation.html")

@app.route('/api/segmentation-data')
@login_required
def api_segmentation_data():
    mode = request.args.get('mode','count')
    matches = data_service.get_matches_df()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    all_teams = set(matches['team1'].tolist() + matches['team2'].tolist())
    team_stats = []
    
    for team in all_teams:
        if pd.isna(team) or team == 'Unknown':
            continue
        team_matches = matches[(matches['team1'] == team) | (matches['team2'] == team)]
        total = team_matches.shape[0]
        wins = team_matches[team_matches['winner'] == team].shape[0]
        win_rate = wins / total if total > 0 else 0
        team_stats.append({'team': team, 'wins': int(wins), 'total': int(total), 'win_rate': float(win_rate)})
    
    df_stats = pd.DataFrame(team_stats)
    
    if mode == 'count':
        high = int((df_stats['win_rate'] > 0.6).sum()) if not df_stats.empty else 0
        mid = int(((df_stats['win_rate'] > 0.4) & (df_stats['win_rate'] <= 0.6)).sum()) if not df_stats.empty else 0
        low = int((df_stats['win_rate'] <= 0.4).sum()) if not df_stats.empty else 0
        return jsonify({"high": high, "medium": mid, "low": low})
    else:
        seg = request.args.get('segment','high')
        if seg == 'high':
            sel = df_stats[df_stats['win_rate'] > 0.6].sort_values('win_rate', ascending=False)
        elif seg == 'medium':
            sel = df_stats[(df_stats['win_rate'] > 0.4) & (df_stats['win_rate'] <= 0.6)].sort_values('win_rate', ascending=False)
        else:
            sel = df_stats[df_stats['win_rate'] <= 0.4].sort_values('win_rate', ascending=False)
        return jsonify(sel.head(50).to_dict(orient='records'))

# --- model comparison page ---
@app.route('/model-compare')
@login_required
def model_compare():
    return render_template("model_compare.html")

@app.route('/api/model-comparison')
@login_required
def api_model_comparison():
    matches = data_service.get_matches_df()
    summary = data_service.get_summary()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    total_matches = matches.shape[0]
    completed_matches = matches[matches['winner'] != 'Unknown'].shape[0]
    
    # Win analysis
    runs_wins = matches[matches['won_by_runs'] > 0]
    wickets_wins = matches[matches['won_by_wickets'] > 0]
    
    out = {
        "match_statistics": {
            "total_matches": int(total_matches),
            "completed_matches": int(completed_matches),
            "no_result_matches": int(total_matches - completed_matches),
            "completion_rate": float(round(completed_matches / total_matches * 100, 2)) if total_matches > 0 else 0
        },
        "win_analysis": {
            "wins_by_runs": int(runs_wins.shape[0]),
            "wins_by_wickets": int(wickets_wins.shape[0]),
            "avg_runs_margin": float(round(runs_wins['won_by_runs'].mean(), 1)) if not runs_wins.empty else 0,
            "avg_wickets_margin": float(round(wickets_wins['won_by_wickets'].mean(), 1)) if not wickets_wins.empty else 0
        },
        "model_metrics": {
            "accuracy": summary.get("accuracy", 0.68),
            "precision": summary.get("precision", 0.66),
            "recall": summary.get("recall", 0.68),
            "f1_score": summary.get("f1_score", 0.67),
            "primary_model": "StackingClassifier (XGBoost, CatBoost, RF -> GB)"
        }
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
    
    if username in users and check_password_hash(users[username]['password'], password):
        user = User(username, users[username]['name'])
        login_user(user)
        flash("Logged in successfully", "success")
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

# --- matches page ---
@app.route('/matches')
@login_required
def matches_page():
    matches = data_service.get_matches_df()
    
    if matches.empty:
        teams, venues, seasons = [], [], []
    else:
        teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
        teams = [t for t in teams if not pd.isna(t) and t != 'Unknown']
        venues = sorted(matches['venue'].dropna().unique().tolist())
        seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return render_template("matches.html", teams=teams, venues=venues, seasons=seasons)

@app.route('/api/matches-list')
@login_required
def api_matches_list():
    """Uses cached DataFrame for instant loading"""
    matches_list = data_service.get_all_matches_list()
    return jsonify(matches_list)

@app.route('/api/matches-filter', methods=['POST'])
@login_required
def api_matches_filter():
    """Uses cached DataFrame for instant filtering"""
    try:
        filters = request.get_json() or {}
        season = filters.get('season', '')
        team = filters.get('team', '')
        opponent = filters.get('opponent', '')
        venue = filters.get('venue', '')
        
        matches_list = data_service.filter_matches(season, team, opponent, venue)
        return jsonify(matches_list)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/match-details/<match_id>')
@login_required
def api_match_details(match_id):
    """Loads specific deep JSON details only when requested"""
    match_data = data_service.get_match_details(match_id)
    if not match_data:
        return jsonify({"error": "Match not found"}), 404
    return jsonify(match_data)

# --- prediction page ---
@app.route('/predict')
@login_required
def predict_page():
    matches = data_service.get_matches_df()
    if matches.empty:
        return render_template("predict.html", teams=[], venues=[], cities=[], seasons=[])
        
    teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
    teams = [t for t in teams if not pd.isna(t) and t != 'Unknown']
    venues = sorted(matches['venue'].dropna().unique().tolist())
    cities = sorted(matches['city'].dropna().unique().tolist())
    seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return render_template("predict.html", teams=teams, venues=venues, cities=cities, seasons=seasons)

@app.route('/api/predict', methods=['POST'])
@login_required
def api_predict():
    try:
        data = request.get_json()
        team1 = data.get('team1')
        team2 = data.get('team2')
        venue = data.get('venue')
        city = data.get('city', '')
        
        if not all([team1, team2, venue]):
            return jsonify({"error": "Missing required parameters: team1, team2, venue"}), 400
        
        # Use ML service
        result = ml_service.predict(team1, team2, venue, city)
        if "error" in result:
            return jsonify(result), 500
            
        return jsonify(result)
        
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500

@app.route('/api/summary')
@login_required
def api_summary():
    return jsonify(data_service.get_summary())

@app.route('/api/dashboard-charts')
@login_required
def api_dashboard_charts():
    matches = data_service.get_matches_df()
    if matches.empty:
        return jsonify({"error": "No matches found"}), 400
        
    # Matches per season
    season_counts = matches['season'].value_counts().sort_index()
    
    # Top teams by wins
    top_teams = matches[matches['winner'] != 'Unknown']['winner'].value_counts().head(10)
    
    # Top venues
    top_venues = matches['venue'].value_counts().head(10)
    
    return jsonify({
        "seasons": {
            "labels": [str(x) for x in season_counts.index],
            "data": [int(x) for x in season_counts.values]
        },
        "teams": {
            "labels": [str(x) for x in top_teams.index],
            "data": [int(x) for x in top_teams.values]
        },
        "venues": {
            "labels": [str(x) for x in top_venues.index],
            "data": [int(x) for x in top_venues.values]
        }
    })

@app.route('/api/prediction-options')
@login_required
def api_prediction_options():
    matches = data_service.get_matches_df()
    if matches.empty:
        return jsonify({"error": "no matches data found"}), 400
        
    teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
    teams = [t for t in teams if not pd.isna(t) and t != 'Unknown']
    venues = sorted(matches['venue'].dropna().unique().tolist())
    cities = sorted(matches['city'].dropna().unique().tolist())
    seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return jsonify({"teams": teams, "venues": venues, "cities": cities, "seasons": seasons})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    app.run(host='0.0.0.0', port=port, debug=False)