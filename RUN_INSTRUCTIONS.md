# Step-by-Step Instructions to Run Cricket Analytics Dashboard

## Prerequisites
- Python 3.8 or higher
- Virtual environment (venv) already set up in the project

## Step 1: Activate Virtual Environment

```bash
cd "/home/tarachandjakhar/Desktop/5th sem/DS-I/Project"
source venv/bin/activate
```

You should see `(venv)` in your terminal prompt.

## Step 2: Install/Update Dependencies

```bash
pip install -r requirements.txt
```

This will install:
- Flask (web framework)
- Flask-Login (authentication)
- Pandas (data processing)
- NumPy, Matplotlib, Seaborn (data visualization)
- scikit-learn (machine learning)
- Other required packages

## Step 3: Verify Data Files Exist

Check that these files exist:
```bash
ls -la json_to_csv/matches.csv
ls -la data/summary.json
ls -la data/users.json
```

## Step 4: Run the Flask Application

```bash
python App.py
```

Or:
```bash
flask run --host=10.42.0.1 --port=8000
```

You should see output like:
```
 * Running on http://10.42.0.1:8000
 * Debug mode: on
```

## Step 5: Access the Dashboard

1. **Open your web browser** and navigate to:
   ```
   http://10.42.0.1:8000
   ```

2. **Login** with one of these credentials:
   - Username: `admin` | Password: `admin123`
   - Username: `user` | Password: `user123`

3. **Explore the Dashboard**:
   - **Home**: View cricket statistics and charts
   - **Matches Over Time**: Analyze matches by season or venue
   - **Team Performance**: View team segmentation by win rate
   - **Statistics**: View detailed match statistics

## Step 6: Stop the Server

Press `Ctrl + C` in the terminal to stop the Flask server.

## Troubleshooting

### Issue: Port already in use
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or change port in App.py (last line)
app.run(host='10.42.0.1', port=8001, debug=True)
```

### Issue: Module not found
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### Issue: Data files not found
- Make sure `json_to_csv/matches.csv` exists
- Make sure `data/summary.json` exists
- Check file paths in App.py if you moved files

### Issue: Cannot access from other devices
- Check if firewall allows port 8000
- Verify IP address: `hostname -I` or `ip addr show`
- Try `0.0.0.0` instead of `10.42.0.1` in App.py for all interfaces

## Notes

- The app runs in **debug mode** by default (auto-reloads on code changes)
- Default host: `10.42.0.1` (change if needed)
- Default port: `8000` (change if needed)
- Login is required for most pages (except home/dashboard)
- Charts are loaded from `static/charts/*.png` files

## File Structure

```
Project/
├── App.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── data/
│   ├── summary.json      # Cricket summary statistics
│   └── users.json        # User credentials
├── json_to_csv/
│   └── matches.csv       # Match data
├── static/
│   └── charts/           # PNG chart images
└── templates/            # HTML templates
    ├── base.html
    ├── index.html
    ├── login.html
    ├── category_time.html
    ├── segmentation.html
    └── model_compare.html
```

