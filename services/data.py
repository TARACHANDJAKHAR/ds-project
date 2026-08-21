import pandas as pd
import json
import os
import glob
import math

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class DataService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(DataService, cls).__new__(cls)
            cls._instance._load_data()
        return cls._instance

    def _load_data(self):
        """Loads all base CSVs into memory once at startup."""
        self.matches_df = pd.DataFrame()
        self.summary = {}
        
        try:
            path = os.path.join(BASE_DIR, "json_to_csv", "matches.csv")
            if os.path.exists(path):
                self.matches_df = pd.read_csv(path, low_memory=False)
                # Convert date
                self.matches_df['date'] = pd.to_datetime(self.matches_df['date'], errors='coerce')
        except Exception as e:
            print(f"Error loading matches.csv: {e}")

        try:
            path = os.path.join(BASE_DIR, "data", "summary.json")
            if os.path.exists(path):
                with open(path, "r") as f:
                    self.summary = json.load(f)
        except Exception as e:
            print(f"Error loading summary.json: {e}")

    def get_summary(self):
        return self.summary

    def get_matches_df(self):
        return self.matches_df

    def get_all_matches_list(self):
        """Replaces the expensive glob.glob on 2500 JSON files."""
        if self.matches_df.empty:
            return []
        
        # Sort by date descending
        df = self.matches_df.sort_values(by='date', ascending=False)
        
        # We need to fill NaNs to safely convert to dict
        df = df.fillna('Unknown')
        
        # Map to the format expected by the frontend
        matches_list = []
        for _, row in df.iterrows():
            matches_list.append({
                'match_id': str(row['match_id']),
                'team1': row['team1'],
                'team2': row['team2'],
                'venue': row['venue'],
                'city': row['city'],
                'season': row['season'],
                'date': str(row['date'].date()) if hasattr(row['date'], 'date') and row['date'] != 'Unknown' else str(row['date']),
                'match_type': row['match_type'],
                'outcome': {'winner': row['winner']} if row['winner'] != 'Unknown' else {}
            })
        return matches_list

    def filter_matches(self, season=None, team=None, opponent=None, venue=None):
        if self.matches_df.empty:
            return []
            
        df = self.matches_df.copy()
        
        if season:
            df = df[df['season'].astype(str) == season]
        if team:
            df = df[(df['team1'] == team) | (df['team2'] == team)]
        if opponent:
            if team:
                df = df[
                    ((df['team1'] == team) & (df['team2'] == opponent)) |
                    ((df['team2'] == team) & (df['team1'] == opponent))
                ]
            else:
                df = df[(df['team1'] == opponent) | (df['team2'] == opponent)]
        if venue:
            df = df[df['venue'] == venue]
            
        df = df.sort_values(by='date', ascending=False)
        df = df.fillna('Unknown')
        
        matches_list = []
        for _, row in df.iterrows():
            matches_list.append({
                'match_id': str(row['match_id']),
                'team1': row['team1'],
                'team2': row['team2'],
                'venue': row['venue'],
                'city': row['city'],
                'season': row['season'],
                'date': str(row['date'].date()) if hasattr(row['date'], 'date') and row['date'] != 'Unknown' else str(row['date']),
                'match_type': row['match_type'],
                'outcome': {'winner': row['winner']} if row['winner'] != 'Unknown' else {}
            })
        return matches_list
        
    def get_match_details(self, match_id):
        """Fallback to glob to find the specific JSON only when actually needed for deep details."""
        search_pattern = os.path.join(BASE_DIR, "data", "**", f"{match_id}.json")
        found_files = glob.glob(search_pattern, recursive=True)
        if not found_files:
            return None
        
        try:
            with open(found_files[0], 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error reading match JSON: {e}")
            return None

data_service = DataService()
