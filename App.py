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

# --- helpers to load cricket data ---
def load_summary():
    path = "data/summary.json"
    if os.path.exists(path):
        with open(path,"r") as f:
            return json.load(f)
    return {}

def load_matches_df():
    path = "json_to_csv/matches.csv"
    if os.path.exists(path):
        df = pd.read_csv(path)
        df['date'] = pd.to_datetime(df['date'], errors='coerce')
        return df
    return pd.DataFrame()

def load_deliveries_df():
    path = "json_to_csv/deliveries.csv"
    if os.path.exists(path):
        return pd.read_csv(path)
    return pd.DataFrame()

def load_winner_model():
    """Load the trained winner prediction model"""
    model_path = "data/winner_model.pkl"
    if os.path.exists(model_path):
        try:
            return joblib.load(model_path)
        except Exception as e:
            print(f"Error loading model: {e}")
            return None
    return None

def prepare_prediction_features(team1, team2, venue, city, season):
    """Prepare features for prediction matching the training data format"""
    
    # Extract season_start (year) from season string
    if "/" in str(season):
        season_start = int(str(season).split("/")[0])
    else:
        season_start = int(season)
    
    # Calculate home_advantage (1 if team1 is at home, 0 otherwise)
    home_cities = {
        "India": ["Mumbai", "Delhi", "Kolkata", "Chennai"],
        "Australia": ["Sydney", "Melbourne", "Brisbane"],
        "England": ["London", "Manchester", "Nottingham"],
        "Pakistan": ["Lahore", "Karachi"]
    }
    
    home_advantage = 0
    for country, cities in home_cities.items():
        if team1 == country and city in cities:
            home_advantage = 1
            break
    
    # Calculate is_neutral_venue (1 if city is Dubai, Abu Dhabi, or Doha)
    neutral_cities = ["Dubai", "Abu Dhabi", "Doha"]
    is_neutral_venue = 1 if city in neutral_cities else 0
    
    # Handle missing city
    if pd.isna(city) or city == "":
        city = "Unknown"
    
    # Create DataFrame with the same structure as training data
    features_df = pd.DataFrame({
        "team1": [team1],
        "team2": [team2],
        "venue": [venue],
        "city": [city],
        "season_start": [season_start],
        "home_advantage": [home_advantage],
        "is_neutral_venue": [is_neutral_venue]
    })
    
    return features_df

# --- main dashboard ---
@app.route('/')
def dashboard():
    summary = load_summary()
    matches = load_matches_df()
    
    # Calculate additional statistics for dashboard
    if not matches.empty:
        total_teams = len(set(matches['team1'].tolist() + matches['team2'].tolist()))
        total_venues = matches['venue'].nunique()
        completed_matches = matches[matches['winner'].notna()].shape[0]
        no_result_matches = matches[matches['winner'].isna()].shape[0]
        
        summary['total_teams'] = total_teams
        summary['total_venues'] = int(total_venues)
        summary['completed_matches'] = int(completed_matches)
        summary['no_result_matches'] = int(no_result_matches)
        
        # Top teams by wins for display
        top_teams = matches['winner'].value_counts().head(10).to_dict()
        summary['top_teams_list'] = [{'team': team, 'wins': int(wins)} for team, wins in top_teams.items() if pd.notna(team)]
    
    return render_template("index.html", summary=summary)

# --- matches over time chart page ---
@app.route('/category-time')
@login_required
def category_time():
    # Matches over time by season/venue
    return render_template("category_time.html")

@app.route('/api/category-time-data')
@login_required
def api_category_time():
    """
    Returns match counts over time by season or venue.
    Query params:
     - top (int): number of top venues/seasons to return (default 5)
     - group_by: 'season' or 'venue' (default 'season')
    """
    top_n = int(request.args.get('top', 5))
    group_by = request.args.get('group_by', 'season')
    matches = load_matches_df()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    if group_by == 'season':
        # Group by season - show all seasons sorted chronologically
        season_counts = matches['season'].value_counts().sort_index()
        # Filter out NaN seasons and create matching labels and data
        filtered = [(str(s), int(c)) for s, c in zip(season_counts.index, season_counts.values) if pd.notna(s)]
        labels = [item[0] for item in filtered]
        data = [item[1] for item in filtered]
        return jsonify({
            "labels": labels,
            "data": data,
            "group_by": "season"
        })
    else:
        # Group by top venues over time
        top_venues = matches['venue'].value_counts().head(top_n).index.tolist()
        matches_filtered = matches[matches['venue'].isin(top_venues)]
        matches_filtered['year'] = pd.to_datetime(matches_filtered['date'], errors='coerce').dt.year
        
        pivot = (matches_filtered.groupby(['year', 'venue'])['match_id']
                 .count()
                 .reset_index()
                 .pivot(index='year', columns='venue', values='match_id')
                 .fillna(0))
        
        return jsonify({
            "labels": [str(int(y)) for y in pivot.index if pd.notna(y)],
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
    """
    Returns team performance segments (high/medium/low win rates) OR list of teams in a segment.
    Query params:
      - mode=count  (default) -> return counts
      - mode=list & segment=high/medium/low -> return teams
    """
    mode = request.args.get('mode','count')
    matches = load_matches_df()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    # Calculate win rates for each team
    all_teams = set(matches['team1'].tolist() + matches['team2'].tolist())
    team_stats = []
    
    for team in all_teams:
        if pd.isna(team):
            continue
        team_matches = matches[(matches['team1'] == team) | (matches['team2'] == team)]
        total = team_matches.shape[0]
        wins = team_matches[team_matches['winner'] == team].shape[0]
        win_rate = wins / total if total > 0 else 0
        team_stats.append({'team': team, 'wins': int(wins), 'total': int(total), 'win_rate': float(win_rate)})
    
    df_stats = pd.DataFrame(team_stats)
    
    if mode == 'count':
        # Segment teams by win rate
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
        # return top 50 teams in that segment
        return jsonify(sel.head(50).to_dict(orient='records'))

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
    Returns cricket model comparison if available.
    Currently returns match prediction statistics.
    """
    matches = load_matches_df()
    
    if matches.empty:
        return jsonify({"error":"no matches data found"}), 400
    
    # Calculate basic match statistics
    total_matches = matches.shape[0]
    completed_matches = matches[matches['winner'].notna()].shape[0]
    no_result = matches[matches['winner'].isna()].shape[0]
    
    # Win by runs vs win by wickets
    wins_by_runs = matches[(matches['won_by_runs'] > 0) & matches['winner'].notna()].shape[0]
    wins_by_wickets = matches[(matches['won_by_wickets'] > 0) & matches['winner'].notna()].shape[0]
    
    # Average win margin
    avg_runs_margin = matches[matches['won_by_runs'] > 0]['won_by_runs'].mean() if wins_by_runs > 0 else 0
    avg_wickets_margin = matches[matches['won_by_wickets'] > 0]['won_by_wickets'].mean() if wins_by_wickets > 0 else 0
    
    out = {
        "match_statistics": {
            "total_matches": int(total_matches),
            "completed_matches": int(completed_matches),
            "no_result_matches": int(no_result),
            "completion_rate": float(round(completed_matches / total_matches * 100, 2)) if total_matches > 0 else 0
        },
        "win_analysis": {
            "wins_by_runs": int(wins_by_runs),
            "wins_by_wickets": int(wins_by_wickets),
            "avg_runs_margin": float(round(avg_runs_margin, 2)),
            "avg_wickets_margin": float(round(avg_wickets_margin, 2))
        },
        "note": "Cricket match prediction models can be added here when trained"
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
    print("Loaded users:", users)
    print("Attempt login:", username, password)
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

# --- matches page ---
@app.route('/matches')
@login_required
def matches_page():
    """Matches page with filters"""
    matches = load_matches_df()
    
    # Get unique values for filters
    teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
    teams = [t for t in teams if pd.notna(t)]
    
    venues = sorted(matches['venue'].dropna().unique().tolist())
    seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return render_template("matches.html", 
                         teams=teams, 
                         venues=venues, 
                         seasons=seasons)

@app.route('/api/matches-list')
@login_required
def api_matches_list():
    """Load all matches from JSON files with basic info"""
    import glob
    
    matches_list = []
    json_files = glob.glob("data/*.json")
    
    # Exclude users.json and summary.json
    json_files = [f for f in json_files if not f.endswith(('users.json', 'summary.json'))]
    
    for json_file in json_files:  # Process all matches
        try:
            match_id = json_file.split('/')[-1].replace('.json', '')
            with open(json_file, 'r') as f:
                data = json.load(f)
            
            info = data.get('info', {})
            
            # Extract teams
            teams = info.get('teams', [])
            team1 = teams[0] if len(teams) > 0 else "Unknown"
            team2 = teams[1] if len(teams) > 1 else "Unknown"
            
            # Extract other info
            match_info = {
                'match_id': match_id,
                'team1': team1,
                'team2': team2,
                'venue': info.get('venue', 'Unknown'),
                'city': info.get('city', 'Unknown'),
                'season': info.get('season', 'Unknown'),
                'date': info.get('dates', ['Unknown'])[0] if isinstance(info.get('dates'), list) else str(info.get('dates', 'Unknown')),
                'match_type': info.get('match_type', 'Unknown'),
                'outcome': info.get('outcome', {}),
                'player_of_match': info.get('player_of_match', [])
            }
            
            matches_list.append(match_info)
        except Exception as e:
            print(f"Error loading {json_file}: {e}")
            continue
    
    return jsonify(matches_list)

@app.route('/api/matches-filter', methods=['POST'])
@login_required
def api_matches_filter():
    """Filter matches based on criteria"""
    import glob
    
    try:
        filters = request.get_json() or {}
        season = filters.get('season', '')
        team = filters.get('team', '')
        opponent = filters.get('opponent', '')
        venue = filters.get('venue', '')
        
        matches_list = []
        json_files = glob.glob("data/*.json")
        json_files = [f for f in json_files if not f.endswith(('users.json', 'summary.json'))]
        
        for json_file in json_files[:500]:  # Limit for performance
            try:
                match_id = json_file.split('/')[-1].replace('.json', '')
                with open(json_file, 'r') as f:
                    data = json.load(f)
                
                info = data.get('info', {})
                
                # Extract teams
                teams = info.get('teams', [])
                team1 = teams[0] if len(teams) > 0 else ""
                team2 = teams[1] if len(teams) > 1 else ""
                
                # Apply filters
                if season and info.get('season', '') != season:
                    continue
                if team and team not in [team1, team2]:
                    continue
                if opponent:
                    if team == team1 and opponent != team2:
                        continue
                    elif team == team2 and opponent != team1:
                        continue
                    elif not team and opponent not in [team1, team2]:
                        continue
                if venue and info.get('venue', '') != venue:
                    continue
                
                match_info = {
                    'match_id': match_id,
                    'team1': team1,
                    'team2': team2,
                    'venue': info.get('venue', 'Unknown'),
                    'city': info.get('city', 'Unknown'),
                    'season': info.get('season', 'Unknown'),
                    'date': info.get('dates', ['Unknown'])[0] if isinstance(info.get('dates'), list) else str(info.get('dates', 'Unknown')),
                    'match_type': info.get('match_type', 'Unknown'),
                    'outcome': info.get('outcome', {}),
                    'player_of_match': info.get('player_of_match', [])
                }
                
                matches_list.append(match_info)
            except Exception as e:
                continue
        
        return jsonify(matches_list)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/match-details/<match_id>')
@login_required
def api_match_details(match_id):
    """Get detailed match information from JSON file"""
    json_file = f"data/{match_id}.json"
    
    if not os.path.exists(json_file):
        return jsonify({"error": "Match not found"}), 404
    
    try:
        with open(json_file, 'r') as f:
            data = json.load(f)
        
        # Return full match data
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": f"Error loading match: {str(e)}"}), 500

# --- prediction page ---
@app.route('/predict')
@login_required
def predict_page():
    """Prediction page with form"""
    matches = load_matches_df()
    
    # Get unique values for dropdowns
    teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
    teams = [t for t in teams if pd.notna(t)]
    
    venues = sorted(matches['venue'].dropna().unique().tolist())
    cities = sorted(matches['city'].dropna().unique().tolist())
    seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return render_template("predict.html", 
                         teams=teams, 
                         venues=venues, 
                         cities=cities, 
                         seasons=seasons)

@app.route('/api/predict', methods=['POST'])
@login_required
def api_predict():
    """API endpoint for match winner prediction"""
    try:
        data = request.get_json()
        
        # Get input parameters
        team1 = data.get('team1')
        team2 = data.get('team2')
        venue = data.get('venue')
        city = data.get('city', '')
        season = data.get('season')
        
        # Validate inputs
        if not all([team1, team2, venue, season]):
            return jsonify({"error": "Missing required parameters: team1, team2, venue, season"}), 400
        
        # Load model
        model = load_winner_model()
        if model is None:
            return jsonify({"error": "Model not found. Please ensure data/winner_model.pkl exists."}), 500
        
        # Prepare features
        features_df = prepare_prediction_features(team1, team2, venue, city, season)
        
        # Make prediction
        try:
            predicted_winner = model.predict(features_df)[0]
            probabilities = model.predict_proba(features_df)[0]
            
            # Get classes from the model (pipeline -> final estimator)
            # StackingClassifier stores classes in the final estimator
            if hasattr(model, 'classes_'):
                classes = model.classes_
            elif hasattr(model, 'named_steps') and 'model' in model.named_steps:
                # For pipeline, get classes from the model step
                final_model = model.named_steps['model']
                if hasattr(final_model, 'classes_'):
                    classes = final_model.classes_
                else:
                    # Fallback: get from final_estimator for StackingClassifier
                    classes = final_model.final_estimator_.classes_ if hasattr(final_model, 'final_estimator_') else None
            else:
                classes = None
            
            # If we can't get classes, just return the prediction
            if classes is None:
                return jsonify({
                    "predicted_winner": str(predicted_winner),
                    "probabilities": {
                        team1: 0.5,
                        team2: 0.5
                    },
                    "confidence": 0.5,
                    "note": "Probability details not available"
                })
            
            # Get probabilities for both teams
            prob_dict = {str(team): float(prob) for team, prob in zip(classes, probabilities)}
            team1_prob = prob_dict.get(team1, 0.0)
            team2_prob = prob_dict.get(team2, 0.0)
            
            return jsonify({
                "predicted_winner": str(predicted_winner),
                "probabilities": {
                    team1: float(team1_prob),
                    team2: float(team2_prob)
                },
                "confidence": float(max(team1_prob, team2_prob)),
                "all_probabilities": prob_dict
            })
        except Exception as e:
            import traceback
            error_msg = f"Prediction error: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)  # Log for debugging
            return jsonify({"error": f"Prediction error: {str(e)}"}), 500
            
    except Exception as e:
        return jsonify({"error": f"Server error: {str(e)}"}), 500

# --- APIs used by pages ---
@app.route('/api/summary')
@login_required
def api_summary():
    return jsonify(load_summary())

@app.route('/api/matches')
@login_required
def api_matches():
    matches = load_matches_df()
    if matches.empty:
        return jsonify({"error": "no matches data found"}), 400
    # Return recent matches
    return jsonify(matches.head(100).to_dict(orient='records'))

@app.route('/api/prediction-options')
@login_required
def api_prediction_options():
    """Get options for prediction form (teams, venues, cities, seasons)"""
    matches = load_matches_df()
    
    if matches.empty:
        return jsonify({"error": "no matches data found"}), 400
    
    teams = sorted(set(matches['team1'].tolist() + matches['team2'].tolist()))
    teams = [t for t in teams if pd.notna(t)]
    
    venues = sorted(matches['venue'].dropna().unique().tolist())
    cities = sorted(matches['city'].dropna().unique().tolist())
    seasons = sorted(matches['season'].dropna().unique().tolist())
    
    return jsonify({
        "teams": teams,
        "venues": venues,
        "cities": cities,
        "seasons": seasons
    })

if __name__ == "__main__":
    app.run(host='10.42.0.1', port=8000, debug=True)