#!/usr/bin/env python
# coding: utf-8

# In[2]:


# Cell 1 — Setup
# -------------------------
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os, json

# ensure folders
os.makedirs("static/charts", exist_ok=True)
os.makedirs("data", exist_ok=True)

# display settings
pd.set_option('display.max_columns', None)
pd.set_option('display.width', 120)

print("✅ Setup done")


# In[3]:


# Cell 2 — Load data
# -------------------------
matches = pd.read_csv("json_to_csv/matches.csv", low_memory=False)
print("matches shape:", matches.shape)
display(matches.head())


# In[4]:


# Cell 3 — Basic info & cleaning
# -------------------------
# Common columns: id, season, city, date, team1, team2, toss_winner, toss_decision,
# result, dl_applied, winner, win_by_runs, win_by_wickets, player_of_match, venue, umpire1, umpire2

# Convert date if present
if 'date' in matches.columns:
    matches['date'] = pd.to_datetime(matches['date'], errors='coerce')

# Trim whitespace from object cols
for c in matches.select_dtypes(['object']).columns:
    matches[c] = matches[c].str.strip()

# Drop exact duplicates
dup = matches.duplicated().sum()
matches = matches.drop_duplicates()
print(f"duplicates removed: {dup}")

# Quick missing counts
print("\nMissing values per column:")
print(matches.isna().sum().sort_values(ascending=False).head(20))

# Save cleaned copy
matches.to_csv("data/cleaned_matches.csv", index=False)
print("\n✅ Cleaned matches saved to data/cleaned_matches.csv")


# In[25]:


# Cell 4 — Basic stats
# -------------------------
print("Seasons:", sorted(matches['season'].dropna().unique()))
print("Unique teams:", pd.unique(matches[['team1','team2']].values.ravel('K')).size)
print("Unique venues:", matches['venue'].nunique())
print("\nResult value counts:")
print(matches['winner'].value_counts(dropna=False))


# In[6]:


# Cell 5 — Matches per season (bar) + save
# -------------------------
season_count = matches['season'].value_counts().sort_index()
plt.figure(figsize=(10,4))
season_count.plot(kind='bar')
plt.title("Matches per Season")
plt.xlabel("Season")
plt.ylabel("Matches")
plt.tight_layout()
plt.savefig("static/charts/matches_per_season.png")
plt.close()
print("✅ static/charts/matches_per_season.png saved")


# In[7]:


# Cell 6 — Matches over time (line)
# -------------------------
if 'date' in matches.columns and matches['date'].notna().any():
    daily = matches.groupby(matches['date'].dt.date).size()
    plt.figure(figsize=(12,4))
    daily.plot()
    plt.title("Matches over Time (by date)")
    plt.xlabel("Date")
    plt.ylabel("Matches")
    plt.tight_layout()
    plt.savefig("static/charts/matches_over_time.png")
    plt.close()
    print("✅ static/charts/matches_over_time.png saved")
else:
    print("No valid date column to plot time series.")


# In[8]:


# Cell 7 — Matches by city (top 20)
# -------------------------
if 'city' in matches.columns:
    top_cities = matches['city'].value_counts().head(20)
    plt.figure(figsize=(10,5))
    top_cities.plot(kind='barh')
    plt.gca().invert_yaxis()
    plt.title("Top 20 Cities by Matches")
    plt.xlabel("Matches")
    plt.tight_layout()
    plt.savefig("static/charts/top_cities.png")
    plt.close()
    print("✅ static/charts/top_cities.png saved")


# In[24]:


# Cell 8 — Result types (only if available)
# -------------------------
if 'winner' in matches.columns:
    plt.figure(figsize=(6,4))
    matches['winner'].value_counts().plot(kind='pie', autopct='%1.1f%%')
    plt.title("Match Result Types")
    plt.ylabel("")
    plt.tight_layout()
    plt.savefig("static/charts/result_types_pie.png")
    plt.close()

    plt.figure(figsize=(6,4))
    matches['winner'].value_counts().plot(kind='bar')
    plt.title("Match Result Counts")
    plt.xlabel("Result")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig("static/charts/result_types_bar.png")
    plt.close()
    print("✅ result charts saved")
else:
    print("ℹ️ Skipped — no 'winner' column in matches.csv")


# In[10]:


# Cell 9 — Toss winner vs match winner (who wins after winning toss)
# -------------------------
if {'toss_winner','winner','toss_decision'}.issubset(matches.columns):
    toss_df = matches.copy()
    toss_df['toss_win_and_match_win'] = (toss_df['toss_winner'] == toss_df['winner'])
    by_team = toss_df.groupby('toss_winner')['toss_win_and_match_win'].agg(['count','sum'])
    by_team['win_pct_after_toss'] = by_team['sum'] / by_team['count'] * 100
    top = by_team.sort_values('win_pct_after_toss', ascending=False).head(15)
    plt.figure(figsize=(8,5))
    top['win_pct_after_toss'].plot(kind='bar')
    plt.title("Top teams: % of matches won after winning toss (min 1 toss)")
    plt.ylabel("Win % after toss")
    plt.tight_layout()
    plt.savefig("static/charts/toss_advantage_pct.png")
    plt.close()
    print("✅ static/charts/toss_advantage_pct.png saved")


# In[11]:


# Cell 10 — Toss decision (bat/field) effect on result
# -------------------------
if {'toss_decision','winner','toss_winner'}.issubset(matches.columns):
    dec = matches.groupby(['toss_decision','result']).size().unstack(fill_value=0)
    plt.figure(figsize=(8,4))
    dec.plot(kind='bar', stacked=True)
    plt.title("Toss Decision vs Result")
    plt.xlabel("Toss Decision")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig("static/charts/toss_decision_vs_result.png")
    plt.close()
    print("✅ static/charts/toss_decision_vs_result.png saved")


# In[12]:


# Cell 11 — Top teams (total wins)
# -------------------------
if 'winner' in matches.columns:
    wins = matches['winner'].value_counts().head(15)
    plt.figure(figsize=(10,4))
    wins.plot(kind='bar')
    plt.title("Top 15 Teams by Wins")
    plt.xlabel("Team")
    plt.ylabel("Wins")
    plt.tight_layout()
    plt.savefig("static/charts/top_teams_wins.png")
    plt.close()
    print("✅ static/charts/top_teams_wins.png saved")


# In[13]:


# Cell 12 — Venue popularity
# -------------------------
if 'venue' in matches.columns:
    top_venues = matches['venue'].value_counts().head(20)
    plt.figure(figsize=(10,6))
    top_venues.plot(kind='barh')
    plt.gca().invert_yaxis()
    plt.title("Top 20 Venues by Matches")
    plt.xlabel("Matches")
    plt.tight_layout()
    plt.savefig("static/charts/top_venues.png")
    plt.close()
    print("✅ static/charts/top_venues.png saved")


# In[14]:


# Cell 13 — Win margins distribution (runs & wickets)
# -------------------------
fig, axes = plt.subplots(1,2,figsize=(12,4))
if 'win_by_runs' in matches.columns:
    axes[0].hist(matches['win_by_runs'].dropna(), bins=30)
    axes[0].set_title("Win by Runs Distribution")
    axes[0].set_xlabel("Runs")
if 'win_by_wickets' in matches.columns:
    axes[1].hist(matches['win_by_wickets'].dropna(), bins=11)
    axes[1].set_title("Win by Wickets Distribution")
    axes[1].set_xlabel("Wickets")
plt.tight_layout()
plt.savefig("static/charts/win_margin_distribution.png")
plt.close()
print("✅ static/charts/win_margin_distribution.png saved")


# In[15]:


# Cell 14 — Player of the match counts (top 20)
# -------------------------
if 'player_of_match' in matches.columns:
    pom = matches['player_of_match'].value_counts().head(20)
    plt.figure(figsize=(10,5))
    pom.plot(kind='bar')
    plt.title("Top 20 Players of the Match")
    plt.xlabel("Player")
    plt.ylabel("Count")
    plt.tight_layout()
    plt.savefig("static/charts/top_players_of_match.png")
    plt.close()
    print("✅ static/charts/top_players_of_match.png saved")


# In[27]:


# Cell 15 — Season-wise winner counts heatmap
# -------------------------
if 'season' in matches.columns and 'winner' in matches.columns:
    season_winners = matches.pivot_table(index='winner', columns='season', values='match_id', aggfunc='count', fill_value=0)
    # keep top 20 winners overall
    top_winners = season_winners.sum(axis=1).sort_values(ascending=False).head(20).index
    df_heat = season_winners.loc[top_winners]
    plt.figure(figsize=(12,6))
    sns.heatmap(df_heat, annot=True, fmt='d', linewidths=.5)
    plt.title("Winners per Season (top teams)")
    plt.tight_layout()
    plt.savefig("static/charts/season_winner_heatmap.png")
    plt.close()
    print("✅ static/charts/season_winner_heatmap.png saved")


# In[17]:


# Cell 16 — Correlations (numeric columns)
# -------------------------
num = matches.select_dtypes(include=[np.number]).drop(columns=['id'], errors='ignore')
if not num.empty:
    corr = num.corr()
    plt.figure(figsize=(6,5))
    sns.heatmap(corr, annot=True, fmt=".2f", linewidths=0.4)
    plt.title("Numeric Feature Correlations")
    plt.tight_layout()
    plt.savefig("static/charts/numeric_correlations.png")
    plt.close()
    print("✅ static/charts/numeric_correlations.png saved")
else:
    print("No numeric columns to correlate")


# In[18]:


# Cell 17 — Extras: matches per month and hour (if date present)
# -------------------------
if 'date' in matches.columns and matches['date'].notna().any():
    matches['month'] = matches['date'].dt.month
    matches['year'] = matches['date'].dt.year
    month_count = matches['month'].value_counts().sort_index()
    plt.figure(figsize=(8,4))
    month_count.plot(kind='bar')
    plt.title("Matches by Month (1=Jan ... 12=Dec)")
    plt.xlabel("Month")
    plt.ylabel("Matches")
    plt.tight_layout()
    plt.savefig("static/charts/matches_by_month.png")
    plt.close()
    print("✅ static/charts/matches_by_month.png saved")


# In[19]:


# Cell 18 — Simple summary JSON for Flask dashboard
# -------------------------
summary = {}
summary['total_matches'] = int(matches.shape[0])
summary['seasons'] = sorted(matches['season'].dropna().unique().tolist())
if 'winner' in matches.columns:
    summary['top_5_teams_by_wins'] = matches['winner'].value_counts().head(5).to_dict()
if 'venue' in matches.columns:
    summary['top_5_venues'] = matches['venue'].value_counts().head(5).to_dict()
if 'player_of_match' in matches.columns:
    summary['top_5_players_of_match'] = matches['player_of_match'].value_counts().head(5).to_dict()

with open("data/summary.json","w") as f:
    json.dump(summary, f, indent=2)
print("✅ data/summary.json saved")
display(summary)


# In[20]:


# Cell 19 — Final check: list saved charts
# -------------------------
charts = os.listdir("static/charts")
print("Saved chart files (static/charts):")
for c in sorted(charts):
    print(" -", c)


# In[ ]:




