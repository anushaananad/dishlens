#!/bin/bash
set -e

echo ""
echo "🍽️  DishLens — local setup"
echo "──────────────────────────"

# ── Backend ──────────────────────────────────────────────────────────
echo ""
echo "▸ Creating Python virtual environment at backend/venv ..."
cd backend

python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip -q

echo "▸ Installing PyTorch (CPU build — smaller, fine for local dev) ..."
pip install torch==2.2.2 torchvision==0.17.2 \
    --index-url https://download.pytorch.org/whl/cpu --quiet

echo "▸ Installing remaining dependencies ..."
pip install -r requirements.txt -q

echo "▸ Installing CLIP from GitHub ..."
pip install git+https://github.com/openai/CLIP.git -q

deactivate

if [ ! -f .env ]; then
  cat > .env << 'EOF'
# Required — get a free key at spoonacular.com/food-api
SPOONACULAR_API_KEY=

# Optional — enables more accurate dish recognition via Gemini Vision
# Get a free key at aistudio.google.com
GEMINI_API_KEY=
EOF
  echo ""
  echo "  ⚠️  Created backend/.env — fill in your API keys before starting."
  echo ""
fi

cd ..

# ── Frontend ─────────────────────────────────────────────────────────
echo "▸ Installing frontend Node.js dependencies ..."
cd frontend
npm install --silent
cd ..

echo ""
echo "✅ Setup complete!"
echo ""
echo "Note: First startup downloads the CLIP ViT-B/32 model (~350 MB)."
echo "      Subsequent startups are instant."
echo ""
echo "Next steps:"
echo "  1. Add your API keys to backend/.env"
echo "  2. Run: ./start.sh"
echo ""
