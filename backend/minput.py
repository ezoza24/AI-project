from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from ultralytics import YOLO
import os
import shutil

# =============================
# 1️⃣ App setup
# =============================
app = FastAPI(title="Vegetable Recipe Generator")

# CORS: allow frontend to connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # в продакшене лучше указать конкретный URL фронтенда
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# =============================
# 2️⃣ Load YOLO model
# =============================
YOLO_MODEL_PATH = "best.pt"
model = YOLO(YOLO_MODEL_PATH)
CLASS_NAMES = model.names

# =============================
# 3️⃣ Vegetable preparation rules
# =============================
VEG_ACTIONS = {
    "Tomato": ["Wash", "Chop", "Cook until soft"],
    "Potato": ["Wash", "Peel", "Dice", "Boil"],
    "Brinjal": ["Wash", "Slice", "Fry lightly"],
    "Carrot": ["Wash", "Peel", "Slice", "Boil"],
    "Onion": ["Peel", "Chop", "Saute"],
    "Cabbage": ["Wash", "Chop", "Boil"],
    "Cauliflower": ["Wash", "Cut into florets", "Boil"],
    "Capsicum": ["Wash", "Slice", "Stir-fry"],
    "Spinach": ["Wash", "Chop", "Blanch"],
    "Broccoli": ["Wash", "Cut into florets", "Steam"],
    "Peas": ["Wash", "Boil"],
    "Corn": ["Wash", "Boil"],
    "Beans": ["Wash", "Cut", "Boil"],
    "Pumpkin": ["Wash", "Peel", "Cube", "Boil"],
    "Zucchini": ["Wash", "Slice", "Saute"]
}

# =============================
# 4️⃣ Helper functions
# =============================
def choose_recipe_type(ingredients: List[str]) -> str:
    if len(ingredients) >= 4:
        return "Vegetable Soup"
    elif len(ingredients) == 3:
        return "Mixed Vegetable Curry"
    else:
        return "Simple Vegetable Stir-Fry"

def soup_final_steps() -> List[str]:
    return [
        "Add enough water to cover all vegetables.",
        "Cook on medium heat until vegetables are soft.",
        "Blend slightly if a thicker soup texture is desired.",
        "Simmer for 5 minutes and serve hot."
    ]

def detect_vegetables_from_images(files: List[UploadFile]) -> set:
    detected = set()
    for file in files:
        file_path = os.path.join(UPLOAD_DIR, file.filename)
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        results = model(file_path)
        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                cls_id = int(box.cls.item())
                detected.add(CLASS_NAMES[cls_id])

        os.remove(file_path)
    return detected

def generate_steps(ingredients: List[str], recipe_type: str) -> List[str]:
    steps = []
    step_no = 1
    for veg in ingredients:
        actions = VEG_ACTIONS.get(veg, ["Prepare"])
        for action in actions:
            steps.append(f"{step_no}. {action} the {veg.lower()}.")
            step_no += 1
    if recipe_type == "Vegetable Soup":
        for s in soup_final_steps():
            steps.append(f"{step_no}. {s}")
            step_no += 1
    else:
        steps.append(f"{step_no}. Combine all vegetables and cook until tender.")
    return steps

def generate_recipe(ingredients: List[str]) -> str:
    if not ingredients:
        return "❌ No vegetables detected or selected."

    recipe_type = choose_recipe_type(ingredients)
    title = f"{recipe_type} with " + ", ".join(ingredients)

    recipe = [f"Title: {title}\n", "Ingredients:"]
    recipe.extend([f"- {veg}" for veg in ingredients])
    recipe.append("\nInstructions:")
    recipe.extend(generate_steps(ingredients, recipe_type))

    return "\n".join(recipe)

# =============================
# 5️⃣ API endpoint
# =============================
@app.post("/generate-recipe")
async def generate_recipe_api(
    files: Optional[List[UploadFile]] = File(None),
    selected_ingredients: Optional[str] = Form(None)
):
    all_ingredients = set()

    # Detect vegetables from images
    if files:
        detected_from_images = detect_vegetables_from_images(files)
        all_ingredients.update(detected_from_images)

    # Add user-selected ingredients (comma-separated)
    if selected_ingredients:
        user_ingredients = [i.strip() for i in selected_ingredients.split(",") if i.strip()]
        all_ingredients.update(user_ingredients[:15])  # max 15 ingredients

    ingredients = sorted(list(all_ingredients))
    recipe = generate_recipe(ingredients)

    return {
        "ingredients": ingredients,
        "recipe": recipe
    }
