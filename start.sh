#!/bin/bash

# Cricket Analytics Dashboard - Startup Script

echo "========================================="
echo "Cricket Analytics Dashboard - Starting"
echo "========================================="
echo ""

# Step 1: Activate virtual environment
echo "Step 1: Activating virtual environment..."
source venv/bin/activate

# Step 2: Install/Update dependencies
echo "Step 2: Installing dependencies..."
pip install -r requirements.txt -q

# Step 3: Verify data files
echo "Step 3: Verifying data files..."
if [ -f "json_to_csv/matches.csv" ] && [ -f "data/summary.json" ]; then
    echo "✓ Data files found"
else
    echo "✗ Error: Data files not found!"
    exit 1
fi

# Step 4: Start Flask application
echo "Step 4: Starting Flask application..."
echo ""
echo "========================================="
echo "Server starting on http://0.0.0.0:\${PORT:-8000}"
echo "========================================="
echo ""
echo "Login Credentials:"
echo "  Username: admin  | Password: admin123"
echo "  Username: user   | Password: user123"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

export PORT=${PORT:-8000}
gunicorn App:app -w 1 -b 0.0.0.0:$PORT