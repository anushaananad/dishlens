# 🍽️ DishLens

**Snap a photo of any dish — get the recipe instantly.**

DishLens uses AI to identify food from photos and surfaces matching recipes with full nutritional info. No account needed.

**👉 [Try it live](https://anushaananad.github.io/dishlens/)**

---

## How it works

1. **Drop a food photo** — drag and drop, or tap to upload from your phone or computer
2. **AI identifies the dish** — Gemini Vision recognizes the food first, with a local CLIP model as fallback
3. **Browse recipes** — calories, protein, carbs, and fat shown at a glance
4. **Dive deeper** — click any card for the full nutritional breakdown and a link to the full recipe

No photo? Just type any dish name and search directly.

---

## Screenshots

<img width="1511" height="898" alt="image" src="https://github.com/user-attachments/assets/f5da583a-5289-4142-a447-5d89c46eec7c" />
<img width="1506" height="860" alt="image" src="https://github.com/user-attachments/assets/41d858b8-005b-4120-a7e6-0b659866c42b" />
<img width="1512" height="857" alt="image" src="https://github.com/user-attachments/assets/fb333c26-9560-4459-8c33-72474ea81e84" />

---

## Supported dishes

Recognizes 101 dish types across global cuisines:

🍕 Pizza · 🍜 Ramen · 🥘 Paella · 🍣 Sushi · 🌮 Tacos · 🍛 Chicken Curry · 🥗 Caesar Salad · 🍰 Tiramisu · 🧆 Falafel · 🥞 Pancakes · and many more

---

## Built with

| Layer                | Tech                                                                                              |
| -------------------- | ------------------------------------------------------------------------------------------------- |
| AI Vision (primary)  | [Gemini 2.0 Flash](https://deepmind.google/technologies/gemini/)                                  |
| AI Vision (fallback) | [CLIP](https://openai.com/research/clip) via [Hugging Face Spaces](https://huggingface.co/spaces) |
| Recipes & Nutrition  | [Spoonacular API](https://spoonacular.com/food-api)                                               |
| Backend              | [FastAPI](https://fastapi.tiangolo.com/)                                                          |
| Frontend             | [React](https://react.dev/) + [Vite](https://vitejs.dev/)                                         |
| Hosting              | GitHub Pages (frontend) · Hugging Face Spaces (backend)                                           |

---

## Run it locally

You'll need **Python 3.9+** and **Node.js 18+**.

```bash
# 1. Clone the repo
git clone https://github.com/anushaananad/dishlens.git
cd dishlens

# 2. Install everything
chmod +x setup.sh start.sh
./setup.sh

# 3. Add your API keys to backend/.env
#    SPOONACULAR_API_KEY is required
#    GEMINI_API_KEY is optional — app still works without it using CLIP

# 4. Start the app
./start.sh
```

Open **http://localhost:3000** in your browser.

> **First run:** the app downloads the CLIP model (~350 MB) once automatically. Wait for `[DishLens] CLIP ready ✓` in the terminal before uploading an image.

---

## API keys

| Key                   | Required    | Get it                                                        | Free tier                |
| --------------------- | ----------- | ------------------------------------------------------------- | ------------------------ |
| `SPOONACULAR_API_KEY` | ✅ Yes      | [spoonacular.com/food-api](https://spoonacular.com/food-api)  | 150 req/day              |
| `GEMINI_API_KEY`      | ⬜ Optional | [aistudio.google.com](https://aistudio.google.com/app/apikey) | Free with Google account |

Add both to `backend/.env`:

```
SPOONACULAR_API_KEY=your_key_here
GEMINI_API_KEY=your_key_here
```

---

## Architecture

```
GitHub Pages  (React frontend)
      │
      │  POST /identify
      ▼
Hugging Face Spaces  (FastAPI backend)
      │
      ├──► Gemini Vision  (primary classifier)
      │         │ low confidence / failure
      │         ▼
      └──► CLIP model     (fallback, runs in-process)
                │
                ▼
      Spoonacular API  (recipes + nutrition)
```

---

## Contributing

Issues and pull requests are welcome.

1. Fork the repo
2. Create a branch: `git checkout -b my-feature`
3. Commit: `git commit -m 'add my feature'`
4. Push and open a pull request

---

## License

MIT — free to use, modify, and distribute.
