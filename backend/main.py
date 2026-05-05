from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import base64
import io
import os
import re
import httpx

from dotenv import load_dotenv
load_dotenv()

# ── CLIP: lazy-loaded on first use ───────────────────────────────────────────
_clip_model      = None
_clip_preprocess = None
_clip_device     = None
_food_embeddings = None   # (labels, text_feature_tensor)

def _load_clip():
    global _clip_model, _clip_preprocess, _clip_device, _food_embeddings
    if _clip_model is not None:
        return

    import torch
    import clip

    if torch.backends.mps.is_available():
        device = "mps"
    elif torch.cuda.is_available():
        device = "cuda"
    else:
        device = "cpu"

    print(f"[DishLens] Loading CLIP ViT-B/32 on {device} …")
    model, preprocess = clip.load("ViT-B/32", device=device)
    model.eval()

    labels  = _food101_labels()
    prompts = [f"a photo of {l}, a type of food" for l in labels]

    import clip as _clip
    text_tokens = _clip.tokenize(prompts).to(device)
    with torch.no_grad():
        text_features = model.encode_text(text_tokens)
        text_features /= text_features.norm(dim=-1, keepdim=True)

    _clip_model      = model
    _clip_preprocess = preprocess
    _clip_device     = device
    _food_embeddings = (labels, text_features)
    print("[DishLens] CLIP ready ✓")


def _food101_labels():
    return [
        "apple pie", "baby back ribs", "baklava", "beef carpaccio", "beef tartare",
        "beet salad", "beignets", "bibimbap", "bread pudding", "breakfast burrito",
        "bruschetta", "caesar salad", "cannoli", "caprese salad", "carrot cake",
        "ceviche", "cheese plate", "cheesecake", "chicken curry", "chicken quesadilla",
        "chicken wings", "chocolate cake", "chocolate mousse", "churros", "clam chowder",
        "club sandwich", "crab cakes", "creme brulee", "croque madame", "cup cakes",
        "deviled eggs", "donuts", "dumplings", "edamame", "eggs benedict",
        "escargots", "falafel", "filet mignon", "fish and chips", "foie gras",
        "french fries", "french onion soup", "french toast", "fried calamari",
        "fried rice", "frozen yogurt", "garlic bread", "gnocchi", "greek salad",
        "grilled cheese sandwich", "grilled salmon", "guacamole", "gyoza", "hamburger",
        "hot and sour soup", "hot dog", "huevos rancheros", "hummus", "ice cream",
        "lasagna", "lobster bisque", "lobster roll sandwich", "macaroni and cheese",
        "macarons", "miso soup", "mussels", "nachos", "omelette", "onion rings",
        "oysters", "pad thai", "paella", "pancakes", "panna cotta", "peking duck",
        "pho", "pizza", "pork chop", "poutine", "prime rib", "pulled pork sandwich",
        "ramen", "ravioli", "red velvet cake", "risotto", "samosa", "sashimi",
        "scallops", "seaweed salad", "shrimp and grits", "spaghetti bolognese",
        "spaghetti carbonara", "spring rolls", "steak", "strawberry shortcake",
        "sushi", "tacos", "takoyaki", "tiramisu", "tuna tartare", "waffles",
    ]


_FOOD_META = {
    "apple pie":               ("American",       ["apples","flour","butter","sugar","cinnamon"],              "A classic baked pie with spiced apple filling in a flaky pastry crust."),
    "baby back ribs":          ("American",       ["pork ribs","BBQ sauce","garlic","paprika"],                "Tender pork ribs slow-cooked and glazed with smoky BBQ sauce."),
    "baklava":                 ("Middle Eastern", ["phyllo dough","walnuts","honey","butter","cinnamon"],      "Flaky layered pastry filled with chopped nuts and soaked in honey syrup."),
    "beef carpaccio":          ("Italian",        ["beef tenderloin","capers","parmesan","olive oil","lemon"], "Thinly sliced raw beef dressed with capers, parmesan, and lemon."),
    "beef tartare":            ("French",         ["raw beef","capers","onion","egg yolk","mustard"],          "Finely chopped raw beef seasoned with capers, egg yolk, and mustard."),
    "beet salad":              ("European",       ["beets","goat cheese","walnuts","arugula","vinaigrette"],   "Roasted beets served with creamy goat cheese and candied walnuts."),
    "beignets":                ("Creole",         ["flour","yeast","eggs","powdered sugar","oil"],             "Light, airy fried dough squares generously dusted with powdered sugar."),
    "bibimbap":                ("Korean",         ["rice","vegetables","egg","gochujang","sesame oil"],        "Korean rice bowl topped with sautéed vegetables, egg, and spicy chili paste."),
    "bread pudding":           ("American",       ["bread","eggs","milk","sugar","vanilla"],                   "Soft baked custard dessert made from day-old bread soaked in sweet egg mixture."),
    "breakfast burrito":       ("Tex-Mex",        ["eggs","flour tortilla","cheese","sausage","salsa"],        "A hearty flour tortilla filled with scrambled eggs, cheese, and sausage."),
    "bruschetta":              ("Italian",        ["bread","tomatoes","garlic","basil","olive oil"],           "Grilled bread rubbed with garlic and topped with fresh tomato and basil."),
    "caesar salad":            ("American",       ["romaine","parmesan","croutons","caesar dressing","anchovies"], "Crisp romaine tossed with creamy Caesar dressing and crunchy croutons."),
    "cannoli":                 ("Italian",        ["ricotta","pastry shells","chocolate chips","sugar"],        "Crispy pastry tubes filled with sweetened ricotta and chocolate chips."),
    "caprese salad":           ("Italian",        ["mozzarella","tomatoes","basil","olive oil","balsamic"],    "Fresh mozzarella and tomatoes layered with basil and a drizzle of olive oil."),
    "carrot cake":             ("American",       ["carrots","flour","cream cheese","walnuts","cinnamon"],     "Moist spiced cake made with grated carrots, topped with cream cheese frosting."),
    "ceviche":                 ("Peruvian",       ["raw fish","lime juice","red onion","cilantro","chili"],    "Fresh raw fish cured in citrus juice with red onion, chili, and cilantro."),
    "cheese plate":            ("European",       ["assorted cheeses","crackers","grapes","nuts","honey"],     "A curated selection of artisan cheeses served with crackers and accompaniments."),
    "cheesecake":              ("American",       ["cream cheese","sugar","eggs","graham cracker","vanilla"],  "Rich, creamy baked cheesecake on a buttery graham cracker crust."),
    "chicken curry":           ("Indian",         ["chicken","curry sauce","tomatoes","onion","spices"],       "Tender chicken simmered in a fragrant, spiced tomato-based curry sauce."),
    "chicken quesadilla":      ("Mexican",        ["chicken","flour tortilla","cheese","peppers","sour cream"],"Grilled tortilla filled with seasoned chicken and melted cheese."),
    "chicken wings":           ("American",       ["chicken wings","hot sauce","butter","garlic","celery"],    "Crispy fried or baked chicken wings tossed in spicy buffalo sauce."),
    "chocolate cake":          ("American",       ["flour","cocoa","sugar","eggs","butter"],                   "Rich, decadent layered cake with deep chocolate flavour and frosting."),
    "chocolate mousse":        ("French",         ["dark chocolate","eggs","cream","sugar","butter"],          "Light, airy French dessert made with whipped cream and rich dark chocolate."),
    "churros":                 ("Spanish",        ["flour","water","oil","sugar","cinnamon"],                  "Crispy fried dough sticks rolled in cinnamon sugar, served with chocolate sauce."),
    "clam chowder":            ("American",       ["clams","potatoes","cream","bacon","onion"],                "Creamy New England soup packed with tender clams, potatoes, and smoky bacon."),
    "club sandwich":           ("American",       ["turkey","bacon","lettuce","tomato","mayonnaise"],          "Triple-decker toasted sandwich layered with turkey, bacon, and fresh vegetables."),
    "crab cakes":              ("American",       ["crab meat","breadcrumbs","egg","mustard","Old Bay"],       "Pan-fried cakes packed with lump crab meat, seasoned with Old Bay spice."),
    "creme brulee":            ("French",         ["cream","egg yolks","sugar","vanilla"],                     "Silky baked custard topped with a layer of caramelised, crackly sugar."),
    "croque madame":           ("French",         ["ham","gruyere","bread","bechamel","egg"],                  "Classic French toasted ham and cheese sandwich topped with a fried egg."),
    "cup cakes":               ("American",       ["flour","sugar","butter","eggs","frosting"],                "Individual-sized cakes topped with swirls of buttercream frosting."),
    "deviled eggs":            ("American",       ["eggs","mayonnaise","mustard","paprika","vinegar"],         "Hard-boiled egg halves filled with a creamy, tangy yolk mixture."),
    "donuts":                  ("American",       ["flour","yeast","sugar","oil","glaze"],                     "Soft, deep-fried dough rings glazed with icing or dusted with sugar."),
    "dumplings":               ("Chinese",        ["flour","pork","cabbage","ginger","soy sauce"],             "Steamed or pan-fried dough parcels filled with seasoned meat and vegetables."),
    "edamame":                 ("Japanese",       ["soybeans","sea salt"],                                     "Young green soybeans steamed in their pods and lightly salted."),
    "eggs benedict":           ("American",       ["poached eggs","Canadian bacon","English muffin","hollandaise"], "Poached eggs on Canadian bacon and a toasted muffin, smothered in hollandaise."),
    "escargots":               ("French",         ["snails","garlic butter","parsley","white wine"],           "Tender snails baked in their shells with rich garlic and herb butter."),
    "falafel":                 ("Middle Eastern", ["chickpeas","herbs","cumin","onion","garlic"],              "Crispy deep-fried balls made from spiced ground chickpeas and herbs."),
    "filet mignon":            ("American",       ["beef tenderloin","butter","garlic","thyme","pepper"],      "Premium cut of beef tenderloin, pan-seared with butter, garlic, and herbs."),
    "fish and chips":          ("British",        ["white fish","potatoes","flour","beer","malt vinegar"],     "Golden battered fish served with thick-cut chips and malt vinegar."),
    "foie gras":               ("French",         ["duck liver","brioche","fig jam","truffle"],                "Rich, buttery duck liver pâté served on toasted brioche with fruit compote."),
    "french fries":            ("American",       ["potatoes","oil","salt","ketchup"],                         "Crispy golden potato strips fried until perfectly crunchy and seasoned with salt."),
    "french onion soup":       ("French",         ["onions","beef broth","gruyere","baguette","butter"],       "Slow-cooked caramelised onion soup topped with crusty bread and melted gruyere."),
    "french toast":            ("American",       ["bread","eggs","milk","sugar","maple syrup"],               "Thick slices of bread soaked in egg custard, fried golden and served with syrup."),
    "fried calamari":          ("Mediterranean",  ["squid","flour","lemon","marinara sauce","garlic"],         "Lightly battered and fried squid rings served with marinara dipping sauce."),
    "fried rice":              ("Chinese",        ["rice","eggs","soy sauce","vegetables","sesame oil"],       "Wok-tossed day-old rice with eggs, vegetables, and savory soy sauce."),
    "frozen yogurt":           ("American",       ["yogurt","sugar","fruit","milk"],                           "Tangy, creamy frozen dessert made from cultured yogurt with various toppings."),
    "garlic bread":            ("Italian",        ["baguette","garlic","butter","parsley"],                    "Toasted bread generously spread with garlic herb butter and broiled until golden."),
    "gnocchi":                 ("Italian",        ["potatoes","flour","egg","parmesan","sage butter"],         "Soft Italian potato dumplings served with butter, sage, and parmesan."),
    "greek salad":             ("Greek",          ["tomatoes","cucumber","olives","feta","red onion"],         "Fresh salad of tomatoes, cucumber, and olives topped with creamy feta cheese."),
    "grilled cheese sandwich": ("American",       ["bread","cheddar","butter"],                                "Simple comfort food of buttered bread grilled until golden with melted cheese."),
    "grilled salmon":          ("American",       ["salmon","lemon","dill","olive oil","garlic"],              "Salmon fillet grilled to perfection with lemon, dill, and a touch of olive oil."),
    "guacamole":               ("Mexican",        ["avocado","lime","cilantro","onion","tomato"],              "Creamy mashed avocado dip brightened with lime, cilantro, and fresh tomato."),
    "gyoza":                   ("Japanese",       ["pork","cabbage","ginger","garlic","wonton wrappers"],      "Pan-fried Japanese dumplings with a crispy bottom and juicy pork filling."),
    "hamburger":               ("American",       ["beef patty","bun","lettuce","tomato","cheese"],            "Juicy beef patty in a soft bun with fresh vegetables and condiments."),
    "hot and sour soup":       ("Chinese",        ["tofu","mushrooms","egg","vinegar","chili"],                "Boldly flavored Chinese soup balancing tangy vinegar heat with silken tofu."),
    "hot dog":                 ("American",       ["sausage","bun","mustard","ketchup","relish"],              "Grilled sausage in a soft bun topped with mustard, ketchup, and relish."),
    "huevos rancheros":        ("Mexican",        ["eggs","tortillas","salsa","black beans","cheese"],         "Fried eggs served on corn tortillas smothered in fresh tomato salsa."),
    "hummus":                  ("Middle Eastern", ["chickpeas","tahini","lemon","garlic","olive oil"],         "Smooth, creamy dip made from blended chickpeas, tahini, lemon, and garlic."),
    "ice cream":               ("American",       ["cream","sugar","eggs","vanilla","milk"],                   "Rich, frozen dairy dessert in endless flavours from vanilla to chocolate."),
    "lasagna":                 ("Italian",        ["pasta sheets","beef","ricotta","tomato sauce","mozzarella"],"Layered baked pasta with rich meat sauce, ricotta, and bubbling mozzarella."),
    "lobster bisque":          ("French",         ["lobster","cream","tomato","brandy","shallots"],            "Velvety, rich French soup made from lobster shells, cream, and a touch of brandy."),
    "lobster roll sandwich":   ("American",       ["lobster","mayo","celery","butter","brioche bun"],          "Generous chunks of lobster meat tossed in mayo and served in a toasted brioche."),
    "macaroni and cheese":     ("American",       ["macaroni","cheddar","milk","butter","breadcrumbs"],        "Creamy baked pasta loaded with sharp cheddar cheese sauce and a crunchy topping."),
    "macarons":                ("French",         ["almond flour","egg whites","sugar","buttercream"],         "Delicate French sandwich cookies with crisp shells and a creamy ganache filling."),
    "miso soup":               ("Japanese",       ["miso paste","tofu","seaweed","dashi","scallions"],         "Light Japanese broth made with fermented miso paste, silken tofu, and seaweed."),
    "mussels":                 ("European",       ["mussels","white wine","garlic","butter","parsley"],        "Steamed mussels in a fragrant white wine, garlic, and herb broth."),
    "nachos":                  ("Tex-Mex",        ["tortilla chips","cheese","jalapeños","salsa","sour cream"],"Crispy tortilla chips piled with melted cheese, jalapeños, and toppings."),
    "omelette":                ("French",         ["eggs","butter","herbs","cheese"],                          "Lightly folded French-style omelette filled with herbs and melted cheese."),
    "onion rings":             ("American",       ["onions","flour","beer","breadcrumbs","oil"],               "Thick-cut onion slices battered and deep-fried to a golden, crunchy ring."),
    "oysters":                 ("American",       ["oysters","lemon","mignonette","hot sauce"],                "Fresh raw oysters on the half shell served with lemon and mignonette sauce."),
    "pad thai":                ("Thai",           ["rice noodles","shrimp","tofu","egg","peanuts","tamarind"], "Stir-fried rice noodles with shrimp, egg, bean sprouts, and tamarind sauce."),
    "paella":                  ("Spanish",        ["saffron rice","seafood","chicken","chorizo","peppers"],    "Traditional Spanish rice dish cooked with saffron, seafood, and chorizo."),
    "pancakes":                ("American",       ["flour","eggs","milk","butter","maple syrup"],              "Fluffy stacked pancakes drizzled with maple syrup and a pat of butter."),
    "panna cotta":             ("Italian",        ["cream","gelatin","sugar","vanilla","berry coulis"],        "Silky Italian set cream dessert served with a vibrant berry sauce."),
    "peking duck":             ("Chinese",        ["duck","hoisin sauce","scallions","cucumber","pancakes"],   "Crispy-skinned roasted duck served with thin pancakes, hoisin, and scallions."),
    "pho":                     ("Vietnamese",     ["rice noodles","beef broth","herbs","bean sprouts","lime"], "Fragrant Vietnamese noodle soup with slow-cooked broth, herbs, and lime."),
    "pizza":                   ("Italian",        ["dough","tomato sauce","mozzarella","basil","olive oil"],   "Wood-fired or oven-baked flatbread topped with tomato sauce and melted cheese."),
    "pork chop":               ("American",       ["pork chop","garlic","rosemary","butter","apple sauce"],   "Pan-seared or grilled pork chop seasoned with herbs and served with apple sauce."),
    "poutine":                 ("Canadian",       ["fries","cheese curds","gravy"],                           "Canadian comfort food of crispy fries topped with cheese curds and rich gravy."),
    "prime rib":               ("American",       ["beef rib roast","horseradish","au jus","garlic","herbs"], "Slow-roasted standing rib roast served with horseradish and rich au jus."),
    "pulled pork sandwich":    ("American",       ["pork shoulder","BBQ sauce","coleslaw","bun"],             "Slow-smoked pulled pork piled high on a bun with tangy coleslaw and BBQ sauce."),
    "ramen":                   ("Japanese",       ["noodles","pork broth","chashu","soft egg","nori"],        "Rich Japanese noodle soup with tender pork, a jammy egg, and aromatic broth."),
    "ravioli":                 ("Italian",        ["pasta","ricotta","spinach","tomato sauce","parmesan"],    "Pillowy stuffed pasta parcels filled with ricotta and served in tomato sauce."),
    "red velvet cake":         ("American",       ["flour","cocoa","buttermilk","cream cheese frosting"],     "Striking red-hued layered cake with a hint of cocoa and cream cheese frosting."),
    "risotto":                 ("Italian",        ["arborio rice","parmesan","white wine","butter","shallots"],"Creamy Italian rice slowly cooked with wine, parmesan, and rich stock."),
    "samosa":                  ("Indian",         ["potatoes","peas","spices","pastry","cilantro chutney"],   "Crispy fried pastry triangles filled with spiced potatoes and peas."),
    "sashimi":                 ("Japanese",       ["raw fish","soy sauce","wasabi","pickled ginger"],         "Pristine slices of fresh raw fish served with soy sauce and wasabi."),
    "scallops":                ("American",       ["scallops","butter","lemon","capers","white wine"],        "Pan-seared scallops with a golden crust served in a lemon butter sauce."),
    "seaweed salad":           ("Japanese",       ["wakame","sesame oil","rice vinegar","soy sauce","sesame seeds"], "Tangy, sesame-dressed salad of tender green wakame seaweed."),
    "shrimp and grits":        ("American",       ["shrimp","stone ground grits","bacon","cheese","scallions"],"Southern classic of sautéed shrimp in a savory sauce over creamy cheese grits."),
    "spaghetti bolognese":     ("Italian",        ["spaghetti","beef","tomatoes","onion","parmesan"],         "Classic Italian pasta with a slow-cooked, rich minced beef tomato sauce."),
    "spaghetti carbonara":     ("Italian",        ["spaghetti","pancetta","egg yolks","pecorino","black pepper"], "Creamy pasta made with egg yolks, crispy pancetta, and sharp pecorino."),
    "spring rolls":            ("Asian",          ["rice paper","shrimp","vegetables","vermicelli","herbs"],  "Fresh or fried rolls stuffed with shrimp, vermicelli, and crisp vegetables."),
    "steak":                   ("American",       ["beef","garlic","butter","rosemary","black pepper"],       "Thick-cut beef steak seared to perfection with garlic butter and rosemary."),
    "strawberry shortcake":    ("American",       ["strawberries","sponge cake","whipped cream","sugar"],     "Light sponge cake layered with fresh strawberries and billowy whipped cream."),
    "sushi":                   ("Japanese",       ["sushi rice","raw fish","nori","wasabi","soy sauce"],      "Vinegared rice topped or rolled with fresh fish, nori, and vegetables."),
    "tacos":                   ("Mexican",        ["tortillas","beef","salsa","cheese","sour cream"],         "Soft or crispy tortillas filled with seasoned meat, salsa, and fresh toppings."),
    "takoyaki":                ("Japanese",       ["octopus","batter","bonito flakes","mayo","takoyaki sauce"],"Round Japanese street-food balls of batter filled with tender octopus pieces."),
    "tiramisu":                ("Italian",        ["mascarpone","espresso","ladyfingers","cocoa","eggs"],     "Classic Italian dessert of espresso-soaked ladyfingers and creamy mascarpone."),
    "tuna tartare":            ("French",         ["tuna","avocado","soy sauce","sesame oil","lime"],         "Finely diced fresh tuna seasoned with soy, sesame oil, and citrus zest."),
    "waffles":                 ("American",       ["flour","eggs","milk","butter","maple syrup"],             "Crispy golden waffles with deep pockets, served with syrup and fresh berries."),
}

_FALLBACK_META = ("International", [], "A delicious dish that couldn't be matched to a specific cuisine.")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
SPOONACULAR_API_KEY = os.getenv("SPOONACULAR_API_KEY")

CLIP_CONFIDENCE_THRESHOLD = 0.18

GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models"
    "/gemini-2.0-flash:generateContent"
)

GEMINI_PROMPT = """You are an expert food recognition AI with deep knowledge of global cuisines.

Carefully examine this image and identify the food or dish shown.

Rules:
- Focus ONLY on the food/dish — ignore plates, cutlery, table, background.
- If multiple dishes are visible, identify the most prominent one.
- Be specific: prefer "Chicken Tikka Masala" over "Indian curry".
- confidence: "high" if certain, "medium" if plausible, "low" if unclear.
- ingredients: list key visible or expected ingredients (max 10).
- description: one concise, appetising sentence.

Respond ONLY with valid JSON — no markdown, no extra text:
{"dish":"<name>","confidence":"high|medium|low","cuisine":"<type>","ingredients":["<item>",...],"description":"<sentence>"}"""


# ── App ───────────────────────────────────────────────────────────────────────

app = FastAPI(title="DishLens API", version="2.1.0")

# Allow GitHub Pages origin + localhost for dev.
# Set ALLOWED_ORIGIN env var in HF Spaces secrets to lock it down.
ALLOWED_ORIGIN = os.getenv("ALLOWED_ORIGIN", "*")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[ALLOWED_ORIGIN] if ALLOWED_ORIGIN != "*" else ["*"],
    allow_credentials=ALLOWED_ORIGIN != "*",
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request models ────────────────────────────────────────────────────────────

class IdentifyRequest(BaseModel):
    image_base64: str
    media_type: str = "image/jpeg"

class SearchRequest(BaseModel):
    dish: str
    number: int = 9


# ── Startup ───────────────────────────────────────────────────────────────────

@app.on_event("startup")
async def startup_event():
    try:
        _load_clip()
    except Exception as e:
        print(f"[DishLens] CLIP startup warning: {e}")


# ── Routes ────────────────────────────────────────────────────────────────────

@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "2.1.0",
        "modes": {
            "clip": {
                "available": True,
                "loaded": _clip_model is not None,
                "device": _clip_device or "not loaded yet",
            },
            "gemini": {
                "available": bool(GEMINI_API_KEY),
            },
        },
        "strategy": "gemini-first with CLIP fallback" if GEMINI_API_KEY else "CLIP only",
    }


@app.post("/identify")
async def identify_dish(req: IdentifyRequest):
    print(f"[DEBUG] /identify called, image length: {len(req.image_base64)}")
    print(f"[DEBUG] media_type: {req.media_type}")
    print(f"[DEBUG] GEMINI_API_KEY set: {bool(GEMINI_API_KEY)}")
    print(f"[DEBUG] CLIP loaded: {_clip_model is not None}")

    if GEMINI_API_KEY:
        try:
            print("[DEBUG] Trying Gemini...")
            result = await _identify_gemini(req)
            print(f"[DEBUG] Gemini result: {result}")
            if result.get("confidence") == "low":
                try:
                    clip_result = await _identify_clip(req)
                    confidence_rank = {"high": 3, "medium": 2, "low": 1}
                    if confidence_rank.get(clip_result.get("confidence"), 0) > \
                       confidence_rank.get(result.get("confidence"), 0):
                        clip_result["fallback_reason"] = "gemini_low_confidence"
                        return clip_result
                except Exception as clip_err:
                    print(f"[DEBUG] CLIP fallback failed: {clip_err}")
            return result
        except Exception as gemini_err:
            print(f"[DEBUG] Gemini failed: {gemini_err}")

    print("[DEBUG] Trying CLIP...")
    try:
        result = await _identify_clip(req)
        print(f"[DEBUG] CLIP result: {result}")
        return result
    except Exception as e:
        print(f"[DEBUG] CLIP failed: {e}")
        import traceback
        traceback.print_exc()
        raise


# ── CLIP identification ───────────────────────────────────────────────────────

async def _identify_clip(req: IdentifyRequest):
    try:
        _load_clip()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to load CLIP model: {e}")

    import torch
    from PIL import Image

    try:
        img_bytes = base64.b64decode(req.image_base64)
        image = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image — could not decode base64.")

    labels, text_features = _food_embeddings
    image_input = _clip_preprocess(image).unsqueeze(0).to(_clip_device)

    with torch.no_grad():
        image_features = _clip_model.encode_image(image_input)
        image_features /= image_features.norm(dim=-1, keepdim=True)
        probs = (image_features @ text_features.T).squeeze(0).softmax(dim=-1)

    top5 = probs.topk(5)
    top_score = top5.values[0].item()
    top_label = labels[top5.indices[0].item()]

    confidence = "high" if top_score >= 0.35 else "medium" if top_score >= 0.18 else "low"
    cuisine, ingredients, description = _FOOD_META.get(top_label, _FALLBACK_META)

    mode = "clip_fallback" if GEMINI_API_KEY else "clip"

    return {
        "dish":         top_label.title(),
        "confidence":   confidence,
        "score":        round(top_score, 4),
        "cuisine":      cuisine,
        "ingredients":  ingredients,
        "description":  description,
        "mode":         mode,
        "alternatives": [
            {"dish": labels[top5.indices[i].item()].title(), "score": round(top5.values[i].item(), 4)}
            for i in range(1, 5)
        ],
    }


# ── Gemini identification ─────────────────────────────────────────────────────

async def _identify_gemini(req: IdentifyRequest):
    if not GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not set")

    payload = {
        "contents": [{
            "parts": [
                {"inline_data": {"mime_type": req.media_type, "data": req.image_base64}},
                {"text": GEMINI_PROMPT},
            ]
        }],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 400,
            "responseMimeType": "application/json",
        },
    }

    async with httpx.AsyncClient(timeout=30) as client:
        res = await client.post(
            GEMINI_URL,
            params={"key": GEMINI_API_KEY},
            headers={"Content-Type": "application/json"},
            json=payload,
        )

    if res.status_code != 200:
        raise RuntimeError(f"Gemini HTTP {res.status_code}: {res.text}")

    try:
        import json, re as _re
        raw = res.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
        raw = _re.sub(r"^```(?:json)?|```$", "", raw, flags=_re.MULTILINE).strip()
        start, end = raw.find("{"), raw.rfind("}")
        result = json.loads(raw[start:end+1])
    except Exception as e:
        raise RuntimeError(f"Gemini returned an unreadable response: {e}")

    result["mode"] = "gemini"
    return result


# ── Recipe routes ─────────────────────────────────────────────────────────────

@app.post("/recipes/search")
async def search_recipes(req: SearchRequest):
    if not SPOONACULAR_API_KEY:
        raise HTTPException(status_code=500, detail="SPOONACULAR_API_KEY not configured")

    params = {
        "query": req.dish,
        "number": req.number,
        "addRecipeInformation": True,
        "fillIngredients": True,
        "addRecipeNutrition": True,
        "apiKey": SPOONACULAR_API_KEY,
    }

    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get("https://api.spoonacular.com/recipes/complexSearch", params=params)

    if res.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Spoonacular error: {res.text}")

    data = res.json()
    recipes = []
    for r in data.get("results", []):
        nutrition = {}
        if r.get("nutrition"):
            nutrients = {n["name"]: n for n in r["nutrition"].get("nutrients", [])}
            nutrition = {
                "calories":      round(nutrients.get("Calories",      {}).get("amount", 0)),
                "protein":       round(nutrients.get("Protein",       {}).get("amount", 0)),
                "carbohydrates": round(nutrients.get("Carbohydrates", {}).get("amount", 0)),
                "fat":           round(nutrients.get("Fat",           {}).get("amount", 0)),
                "fiber":         round(nutrients.get("Fiber",         {}).get("amount", 0)),
            }
        recipes.append({
            "id":             r.get("id"),
            "title":          r.get("title"),
            "image":          r.get("image"),
            "readyInMinutes": r.get("readyInMinutes"),
            "servings":       r.get("servings"),
            "sourceUrl":      r.get("sourceUrl"),
            "summary":        re.sub(r"<[^>]+>", "", r.get("summary", ""))[:300],
            "ingredients":    [i["name"] for i in r.get("extendedIngredients", [])[:14]],
            "nutrition":      nutrition,
            "dishTypes":      r.get("dishTypes", []),
            "diets":          r.get("diets", []),
        })

    return {"dish": req.dish, "count": len(recipes), "results": recipes}


@app.get("/recipes/{recipe_id}/nutrition")
async def get_nutrition(recipe_id: int):
    if not SPOONACULAR_API_KEY:
        raise HTTPException(status_code=500, detail="SPOONACULAR_API_KEY not configured")
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get(
            f"https://api.spoonacular.com/recipes/{recipe_id}/nutritionWidget.json",
            params={"apiKey": SPOONACULAR_API_KEY}
        )
    if res.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Spoonacular error: {res.text}")
    return res.json()


@app.get("/recipes/{recipe_id}/similar")
async def get_similar(recipe_id: int):
    if not SPOONACULAR_API_KEY:
        raise HTTPException(status_code=500, detail="SPOONACULAR_API_KEY not configured")
    async with httpx.AsyncClient(timeout=20) as client:
        res = await client.get(
            f"https://api.spoonacular.com/recipes/{recipe_id}/similar",
            params={"apiKey": SPOONACULAR_API_KEY, "number": 4}
        )
    if res.status_code != 200:
        raise HTTPException(status_code=502)
    return res.json()
