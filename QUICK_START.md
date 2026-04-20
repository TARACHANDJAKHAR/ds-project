# 🏏 Cricket Analytics Dashboard - Quick Start Guide

## ⚡ Quick Start (One Command)

```bash
./start.sh
```

That's it! The script will handle everything.

---

## 📋 Manual Step-by-Step Instructions

If you prefer to run commands manually, follow these steps:

### Step 1: Activate Virtual Environment

```bash
cd "/home/tarachandjakhar/Desktop/5th sem/DS-I/Project"
source venv/bin/activate
```

**Expected output:** You should see `(venv)` at the start of your terminal prompt.

---

### Step 2: Install Dependencies

```bash
pip install -r requirements.txt
```

**What this does:**
- Installs Flask (web framework)
- Installs Flask-Login (authentication)
- Installs Pandas, NumPy (data processing)
- Installs other required packages

**Expected output:** Packages will be downloaded and installed.

---

### Step 3: Verify Data Files

```bash
ls -la json_to_csv/matches.csv
ls -la data/summary.json
ls -la data/users.json
```

**Expected output:** All three files should exist.

---

### Step 4: Run the Flask Application

```bash
python App.py
```

**Expected output:**
```
 * Running on http://10.42.0.1:8000
 * Debug mode: on
 * Serving Flask app 'App'
 * Debug mode: on
```

---

### Step 5: Access the Dashboard

1. **Open your web browser** (Chrome, Firefox, etc.)

2. **Navigate to:**
   ```
   http://10.42.0.1:8000
   ```

3. **Login with credentials:**
   - **Username:** `admin` | **Password:** `admin123`
   - OR
   - **Username:** `user` | **Password:** `user123`

4. **Explore the Dashboard:**
   - **Home** - View cricket statistics and charts
   - **Matches Over Time** - Analyze matches by season/venue
   - **Team Performance** - View team segmentation
   - **Statistics** - View detailed match statistics

---

### Step 6: Stop the Server

Press `Ctrl + C` in the terminal to stop the Flask server.

---

## 🔧 Troubleshooting

### Problem: Port 8000 already in use

**Solution 1:** Find and kill the process
```bash
lsof -i :8000
kill -9 <PID>
```

**Solution 2:** Change the port in `App.py` (last line)
```python
app.run(host='10.42.0.1', port=8001, debug=True)
```

---

### Problem: Module not found error

**Solution:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

---

### Problem: Data files not found

**Solution:**
```bash
# Check if files exist
ls -la json_to_csv/matches.csv
ls -la data/summary.json

# If missing, check the file paths in App.py
```

---

### Problem: Cannot access from browser

**Solution 1:** Check if server is running
```bash
# Look for the "Running on http://..." message
```

**Solution 2:** Try different IP/port
```python
# In App.py, change to:
app.run(host='0.0.0.0', port=8000, debug=True)
# This allows access from any network interface
```

**Solution 3:** Check firewall
```bash
# Allow port 8000 in firewall
sudo ufw allow 8000
```

---

## 📁 File Structure

```
Project/
├── App.py                 # Main Flask application
├── start.sh              # Quick start script
├── requirements.txt      # Python dependencies
├── data/
│   ├── summary.json     # Cricket summary statistics
│   └── users.json       # User credentials (login)
├── json_to_csv/
│   └── matches.csv      # Match data (cricket matches)
├── static/
│   └── charts/          # PNG chart images
│       ├── matches_per_season.png
│       ├── top_teams_wins.png
│       └── ... (other charts)
└── templates/           # HTML templates
    ├── base.html
    ├── index.html
    ├── login.html
    ├── category_time.html
    ├── segmentation.html
    └── model_compare.html
```

---

## 🔑 Login Credentials

Default users are stored in `data/users.json`:

- **Username:** `admin`
  - **Password:** `admin123`
  - **Name:** Administrator

- **Username:** `user`
  - **Password:** `user123`
  - **Name:** Test User

**⚠️ Note:** For production, change these passwords and use proper authentication!

---

## 🌐 Access from Other Devices

To access the dashboard from other devices on the same network:

1. **Find your IP address:**
   ```bash
   hostname -I
   # or
   ip addr show
   ```

2. **Update App.py:**
   ```python
   app.run(host='0.0.0.0', port=8000, debug=True)
   ```

3. **Access from other device:**
   ```
   http://<YOUR_IP_ADDRESS>:8000
   ```

---

## 📊 Dashboard Features

### Home Page
- Total Matches, Teams, Venues
- Completed vs No Result matches
- Visual charts (matches per season, top teams, etc.)
- Top teams and venues tables

### Matches Over Time
- Interactive charts showing matches by season
- Matches by venue over time
- Customizable filters (top N, group by)

### Team Performance
- Teams segmented by win rate
- High performers (>60% win rate)
- Medium performers (40-60% win rate)
- Low performers (≤40% win rate)

### Statistics
- Match completion statistics
- Win analysis (runs vs wickets)
- Average win margins
- Raw data view

---

## ✅ Checklist Before Running

- [ ] Virtual environment exists (`venv/` folder)
- [ ] Python 3.8+ installed
- [ ] `json_to_csv/matches.csv` exists
- [ ] `data/summary.json` exists
- [ ] `data/users.json` exists
- [ ] Charts exist in `static/charts/` folder
- [ ] Port 8000 is available

---

## 🎯 Next Steps

1. Run `./start.sh` or follow manual steps
2. Open browser to `http://10.42.0.1:8000`
3. Login with credentials
4. Explore the dashboard!

---

## 💡 Tips

- **Debug Mode:** The app runs in debug mode, so code changes auto-reload
- **Charts:** All charts are pre-generated PNG files in `static/charts/`
- **Data:** Match data is loaded from `json_to_csv/matches.csv`
- **Login:** Home page is public, but other pages require login

---

## 🆘 Need Help?

Check the `RUN_INSTRUCTIONS.md` file for more detailed instructions.

Or check the terminal output for error messages - Flask provides helpful error messages in debug mode.

---

**Happy Analyzing! 🏏📊**

