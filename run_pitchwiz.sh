#!/usr/bin/env bash
set -e

# 1. Create venv if it doesn't exist
if [ ! -d ".venv" ]; then
    echo "🔧 Creating virtual environment..."
    python3 -m venv .venv
fi

# 2. Activate it
echo "🛠️  Activating virtual environment..."
# shellcheck disable=SC1091
source .venv/bin/activate

# 3. Install dependencies
echo "📦 Installing/upgrading dependencies..."
pip install --upgrade pip
pip install -r requirements.txt

# 4. Run the app
echo "🚀 Launching PitchWiz..."
python -m pitchwiz.main
