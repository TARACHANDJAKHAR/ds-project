import joblib
import os
import pandas as pd
import traceback

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

class MLService:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(MLService, cls).__new__(cls)
            cls._instance.model = None
            cls._instance._load_model()
        return cls._instance

    def _load_model(self):
        """Load the trained winner prediction model once at startup."""
        model_path = os.path.join(BASE_DIR, "data", "winner_model.pkl")
        if os.path.exists(model_path):
            try:
                print(f"Loading ML Model from {model_path}...")
                self.model = joblib.load(model_path)
                print("Model loaded successfully.")
            except Exception as e:
                print(f"Error loading model: {e}")
                self.model = None
        else:
            print(f"Model file not found at {model_path}.")

    def predict(self, team1, team2, venue, city=""):
        if self.model is None:
            return {"error": "Model not loaded. Please ensure data/winner_model.pkl exists."}
            
        try:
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
            
            # Calculate is_neutral_venue
            neutral_cities = ["Dubai", "Abu Dhabi", "Doha"]
            is_neutral_venue = 1 if city in neutral_cities else 0
            
            if pd.isna(city) or city == "":
                city = "Unknown"
            
            features_df = pd.DataFrame({
                "team1": [team1],
                "team2": [team2],
                "venue": [venue],
                "city": [city],
                "home_advantage": [home_advantage],
                "is_neutral_venue": [is_neutral_venue]
            })
            
            # Make prediction
            predicted_winner = self.model.predict(features_df)[0]
            probabilities = self.model.predict_proba(features_df)[0]
            
            # Get classes
            if hasattr(self.model, 'classes_'):
                classes = self.model.classes_
            elif hasattr(self.model, 'named_steps') and 'model' in self.model.named_steps:
                final_model = self.model.named_steps['model']
                if hasattr(final_model, 'classes_'):
                    classes = final_model.classes_
                else:
                    classes = final_model.final_estimator_.classes_ if hasattr(final_model, 'final_estimator_') else None
            else:
                classes = None
            
            if classes is None:
                return {
                    "predicted_winner": str(predicted_winner),
                    "confidence": 0.5,
                    "probabilities": {team1: 0.5, team2: 0.5}
                }
            
            prob_dict = {str(team): float(prob) for team, prob in zip(classes, probabilities)}
            team1_prob = prob_dict.get(team1, 0.0)
            team2_prob = prob_dict.get(team2, 0.0)
            
            return {
                "predicted_winner": str(predicted_winner),
                "probabilities": {
                    team1: float(team1_prob),
                    team2: float(team2_prob)
                },
                "confidence": float(max(team1_prob, team2_prob)),
                "all_probabilities": prob_dict
            }
            
        except Exception as e:
            error_msg = f"Prediction error: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            return {"error": str(e)}

ml_service = MLService()
