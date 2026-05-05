#!/bin/bash
set -e

if [ ! -d "backend/venv" ]; then
  echo "❌ backend/venv not found. Run ./setup.sh first."
  exit 1
fi

if [ ! -f "backend/.env" ]; then
  echo "❌ backend/.env not found. Run ./setup.sh and add your API keys."
  exit 1
fi

echo ""
echo "🍽️  Starting DishLens..."
echo ""

# ── Backend ──────────────────────────────────────────────────────────
echo "▸ Backend  → http://localhost:8000"
echo "  API docs → http://localhost:8000/docs"
cd backend
source venv/bin/activate
uvicorn main:app --reload --port 8000 &
BACKEND_PID=$!
deactivate
cd ..

sleep 1

# ── Frontend ─────────────────────────────────────────────────────────
echo "▸ Frontend → http://localhost:3000"
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "Press Ctrl+C to stop both servers."
echo ""
echo "Note: If this is your first run, CLIP (~350 MB) is downloading."
echo "      The identify button will work once you see '[DishLens] CLIP ready ✓' in the backend log."

trap "echo ''; echo 'Stopping...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM
wait
