import pandas as pd
import re

def clean_venue(v):
    if pd.isna(v):
        return v
    
    v = str(v).strip()
    
    # Common manual overrides
    overrides = {
        "M.Chinnaswamy Stadium": "M Chinnaswamy Stadium",
        "R.Premadasa Stadium": "R Premadasa Stadium",
        "R.Premadasa Stadium, Khettarama": "R Premadasa Stadium",
        "W.A.C.A. Ground": "WACA Ground",
        "Western Australia Cricket Association Ground": "WACA Ground",
        "The Wanderers Stadium": "Wanderers Stadium",
        "New Wanderers Stadium": "Wanderers Stadium",
        "VRA Ground": "VRA Cricket Ground",
        "Vidarbha C.A. Ground": "Vidarbha Cricket Association Ground",
        "Sher-e-Bangla National Cricket Stadium": "Shere Bangla National Stadium",
        "Sardar Patel (Gujarat) Stadium, Motera": "Narendra Modi Stadium",
        "Sardar Patel Stadium, Motera": "Narendra Modi Stadium",
        "Feroz Shah Kotla": "Arun Jaitley Stadium",
        "Punjab Cricket Association IS Bindra Stadium, Mohali": "Punjab Cricket Association Stadium",
        "Darren Sammy National Cricket Stadium": "Daren Sammy National Cricket Stadium",
        "Zohur Ahmed Chowdhury Stadium": "Zahur Ahmed Chowdhury Stadium",
        "St George's Park": "St George's Park",
        "The Rose Bowl": "Rose Bowl",
        "The Royal & Sun Alliance County Ground, Bristol": "County Ground, Bristol",
        "The Village, Malahide": "Malahide",
        "Kennington Oval": "The Oval",
        "Lord's": "Lord's",
    }
    
    # 1. Apply strict overrides first
    if v in overrides:
        return overrides[v]
        
    # 2. Strip city/country suffixes separated by commas
    # Example: "Lord's, London" -> "Lord's"
    if "," in v:
        v = v.split(",")[0].strip()
        
    # 3. Handle trailing "Stadium" aliases if needed, but comma strip handles 90% of it
    
    # Apply override again just in case the comma strip matched something (e.g. "Kennington Oval, London" -> "Kennington Oval" -> "The Oval")
    if v in overrides:
        return overrides[v]
        
    return v

def main():
    filepath = "json_to_csv/matches.csv"
    print(f"Loading {filepath}...")
    df = pd.read_csv(filepath, low_memory=False)
    
    original_unique = df["venue"].nunique()
    
    # Apply cleaning
    df["venue"] = df["venue"].apply(clean_venue)
    
    cleaned_unique = df["venue"].nunique()
    print(f"Reduced unique venues from {original_unique} to {cleaned_unique}")
    
    # Save back
    df.to_csv(filepath, index=False)
    print("Saved cleaned dataset successfully.")

if __name__ == "__main__":
    main()
