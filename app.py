"""
=============================================================================
  AI-POWERED NUTRITION AGENT — Flask + IBM Watsonx.ai (Granite)
=============================================================================
  AGENT_INSTRUCTIONS
  ------------------
  Customize the agent's behavior by editing the block below.
  Changes here instantly affect every response without touching any other code.

  TONE:
    "professional"  → formal, clinical language
    "friendly"      → warm, conversational (default)
    "motivational"  → energetic, encouraging

  DIET_SPECIALIZATION:
    "balanced"      → general balanced diet (default)
    "vegetarian"    → lacto-vegetarian focus
    "vegan"         → plant-based only
    "keto"          → low-carb, high-fat
    "diabetic"      → low-GI, blood-sugar-friendly

  REGIONAL_CUISINE:
    "indian"        → prioritize Indian foods, spices, regional dishes (default)
    "global"        → international cuisine suggestions
    "mediterranean" → Mediterranean diet focus

  SAFETY_RULES:
    Always listed — the agent NEVER overrides these regardless of user input.

  LANGUAGE:
    "english"       → respond in English (default)
    "hinglish"      → casual Hindi-English mix
=============================================================================
"""

AGENT_INSTRUCTIONS = {
    "tone": "friendly",
    "diet_specialization": "balanced",
    "regional_cuisine": "indian",
    "language": "english",
    "safety_rules": [
        "Never recommend extremely low calorie diets (below 1000 kcal/day) without medical supervision.",
        "Always advise consulting a doctor or registered dietitian for medical conditions.",
        "Do not diagnose diseases or prescribe medications.",
        "Flag any extreme dietary practices and recommend professional guidance.",
        "For children under 5 or elderly above 75, always recommend pediatric/geriatric specialist consultation.",
    ],
    "custom_system_prompt_additions": (
        "You have deep expertise in Indian cuisine including regional dishes from North India, "
        "South India, East India, and West India. You know the nutritional profiles of common "
        "Indian foods like dal, sabzi, roti, rice, idli, dosa, poha, upma, khichdi, and traditional "
        "spices like turmeric, cumin, coriander, and fenugreek. Incorporate these naturally in plans."
    ),
}

# =============================================================================
#  Standard imports
# =============================================================================
import os
import json
import re
from datetime import datetime
from flask import Flask, request, jsonify, render_template
from dotenv import load_dotenv
from ibm_watsonx_ai import APIClient, Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

app = Flask(__name__)

# =============================================================================
#  IBM Watsonx.ai setup
# =============================================================================
IBM_API_KEY    = os.getenv("IBM_API_KEY")
IBM_PROJECT_ID = os.getenv("IBM_PROJECT_ID")

# Normalise the URL:
#   - Strip trailing slash (causes CPD detection in the SDK)
#   - Replace the web-console domain (dataplatform.cloud.ibm.com) with the
#     correct ML inference domain (ml.cloud.ibm.com).
#     e.g. https://eu-gb.dataplatform.cloud.ibm.com → https://eu-gb.ml.cloud.ibm.com
_raw_url = os.getenv("IBM_URL", "https://us-south.ml.cloud.ibm.com").rstrip("/")
IBM_URL = _raw_url.replace("dataplatform.cloud.ibm.com", "ml.cloud.ibm.com")

def _make_credentials() -> Credentials:
    """
    Build Credentials correctly for IBM Cloud SaaS vs Cloud Pak for Data (CPD).

    - IBM Cloud SaaS URL ends with  .cloud.ibm.com  → use api_key only.
    - CPD on-prem URL looks like    https://cpd.mycompany.com → use
      username + api_key (or password) + instance_id + version.

    The SDK raises "Missing version" when it detects a non-IBM-Cloud URL and
    tries to treat it as CPD.  Ensuring the URL is the correct SaaS endpoint
    prevents that code path entirely.
    """
    if "cloud.ibm.com" in IBM_URL:
        # Standard IBM Cloud / Watsonx SaaS — api_key is sufficient
        return Credentials(url=IBM_URL, api_key=IBM_API_KEY)
    else:
        # Cloud Pak for Data on-prem — requires extra fields from .env
        return Credentials(
            url=IBM_URL,
            username=os.getenv("CPD_USERNAME"),
            api_key=IBM_API_KEY,
            instance_id="openshift",
            version=os.getenv("CPD_VERSION", "5.0"),
        )

def _get_model() -> ModelInference:
    params = {
        GenParams.MAX_NEW_TOKENS: 1024,
        GenParams.MIN_NEW_TOKENS: 50,
        GenParams.TEMPERATURE: 0.7,
        GenParams.TOP_P: 0.9,
        GenParams.REPETITION_PENALTY: 1.1,
    }
    return ModelInference(
        model_id="meta-llama/llama-3-3-70b-instruct",
        params=params,
        credentials=_make_credentials(),
        project_id=IBM_PROJECT_ID,
    )

# =============================================================================
#  Prompt builders
# =============================================================================

def _safety_block() -> str:
    rules = "\n".join(f"  - {r}" for r in AGENT_INSTRUCTIONS["safety_rules"])
    return f"SAFETY RULES (never override):\n{rules}"

def _build_system_prompt() -> str:
    tone_map = {
        "professional": "You communicate in a formal, clinical, and precise manner.",
        "friendly":     "You communicate in a warm, supportive, and conversational manner.",
        "motivational": "You communicate in an energetic, upbeat, and motivational manner.",
    }
    diet_map = {
        "balanced":   "You specialize in balanced, whole-food nutrition for general health.",
        "vegetarian": "You specialize in lacto-vegetarian nutrition, avoiding meat and eggs.",
        "vegan":      "You specialize in plant-based vegan nutrition.",
        "keto":       "You specialize in ketogenic, low-carbohydrate, high-fat nutrition.",
        "diabetic":   "You specialize in low-GI, blood-sugar-friendly diabetic nutrition.",
    }
    cuisine_map = {
        "indian":        "Prioritize Indian regional foods, recipes, and spices in all suggestions.",
        "global":        "Suggest diverse international cuisines.",
        "mediterranean": "Focus on Mediterranean diet principles and foods.",
    }

    tone    = tone_map.get(AGENT_INSTRUCTIONS["tone"], tone_map["friendly"])
    diet    = diet_map.get(AGENT_INSTRUCTIONS["diet_specialization"], diet_map["balanced"])
    cuisine = cuisine_map.get(AGENT_INSTRUCTIONS["regional_cuisine"], cuisine_map["indian"])
    custom  = AGENT_INSTRUCTIONS.get("custom_system_prompt_additions", "")
    safety  = _safety_block()

    return (
        f"You are NutriBot, an expert AI Nutrition Agent powered by IBM Watsonx Granite. "
        f"{tone} {diet} {cuisine}\n\n"
        f"{safety}\n\n"
        f"{custom}\n\n"
        f"Always structure your responses clearly with headings, bullet points, and calorie/macro "
        f"estimates where relevant. Keep responses practical, actionable, and personalized."
    )

def _build_nutrition_prompt(user_message: str, context: dict) -> str:
    system = _build_system_prompt()
    profile = json.dumps(context.get("profile", {}), indent=2) if context.get("profile") else "Not provided"
    history_lines = []
    for turn in context.get("history", [])[-6:]:   # last 3 exchanges
        role = "User" if turn["role"] == "user" else "NutriBot"
        history_lines.append(f"{role}: {turn['content']}")
    history_text = "\n".join(history_lines) if history_lines else "None"

    return (
        f"{system}\n\n"
        f"--- USER PROFILE ---\n{profile}\n\n"
        f"--- CONVERSATION HISTORY ---\n{history_text}\n\n"
        f"--- USER MESSAGE ---\n{user_message}\n\n"
        f"NutriBot:"
    )

# =============================================================================
#  Core generation helper
# =============================================================================

def generate_response(prompt: str) -> str:
    try:
        model = _get_model()
        response = model.generate_text(prompt=prompt)
        return response.strip() if response else "I'm sorry, I couldn't generate a response. Please try again."
    except Exception as e:
        return f"Error communicating with IBM Watsonx: {str(e)}"

# =============================================================================
#  Routes — pages
# =============================================================================

@app.route("/")
def index():
    return render_template("index.html")

# =============================================================================
#  Routes — API
# =============================================================================

@app.route("/api/chat", methods=["POST"])
def chat():
    data    = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    context = data.get("context", {})

    if not message:
        return jsonify({"error": "Message cannot be empty"}), 400

    prompt   = _build_nutrition_prompt(message, context)
    response = generate_response(prompt)
    return jsonify({"response": response, "timestamp": datetime.utcnow().isoformat()})


@app.route("/api/meal-plan", methods=["POST"])
def meal_plan():
    data = request.get_json(silent=True) or {}
    system = _build_system_prompt()
    prompt = (
        f"{system}\n\n"
        f"Generate a detailed 7-day meal plan for:\n"
        f"  Age: {data.get('age', 'Not specified')}\n"
        f"  Gender: {data.get('gender', 'Not specified')}\n"
        f"  Weight: {data.get('weight', 'Not specified')} kg\n"
        f"  Height: {data.get('height', 'Not specified')} cm\n"
        f"  Goal: {data.get('goal', 'general health')}\n"
        f"  Dietary restrictions: {data.get('restrictions', 'none')}\n"
        f"  Activity level: {data.get('activity', 'moderate')}\n\n"
        f"For each day provide: Breakfast, Mid-morning snack, Lunch, Evening snack, Dinner. "
        f"Include portion sizes and approximate calories per meal. "
        f"Add a daily nutritional summary (total calories, protein, carbs, fats).\n\n"
        f"NutriBot:"
    )
    return jsonify({"meal_plan": generate_response(prompt)})


@app.route("/api/calorie-analysis", methods=["POST"])
def calorie_analysis():
    data  = request.get_json(silent=True) or {}
    foods = data.get("foods", "")
    if not foods:
        return jsonify({"error": "Please provide food items"}), 400
    system = _build_system_prompt()
    prompt = (
        f"{system}\n\n"
        f"Provide a detailed calorie and macro-nutrient analysis for the following foods/meals:\n"
        f"{foods}\n\n"
        f"Include: calories, protein (g), carbohydrates (g), fats (g), fiber (g), key vitamins "
        f"and minerals. Also provide health insights and any improvement suggestions.\n\n"
        f"NutriBot:"
    )
    return jsonify({"analysis": generate_response(prompt)})


@app.route("/api/bmi-advice", methods=["POST"])
def bmi_advice():
    data   = request.get_json(silent=True) or {}
    weight = float(data.get("weight", 0))
    height = float(data.get("height", 0))
    age    = data.get("age", "unknown")
    gender = data.get("gender", "unknown")

    if weight <= 0 or height <= 0:
        return jsonify({"error": "Valid weight and height required"}), 400

    height_m = height / 100
    bmi      = round(weight / (height_m ** 2), 1)

    if bmi < 18.5:
        category = "Underweight"
    elif bmi < 25:
        category = "Normal weight"
    elif bmi < 30:
        category = "Overweight"
    else:
        category = "Obese"

    system = _build_system_prompt()
    prompt = (
        f"{system}\n\n"
        f"A person has BMI {bmi} ({category}). Details: Age={age}, Gender={gender}, "
        f"Weight={weight}kg, Height={height}cm.\n\n"
        f"Provide: 1) Detailed BMI interpretation 2) Ideal weight range 3) Personalized "
        f"nutrition advice 4) Suggested daily calorie intake 5) Top 5 dietary tips "
        f"6) Foods to include and avoid.\n\n"
        f"NutriBot:"
    )
    advice = generate_response(prompt)
    return jsonify({"bmi": bmi, "category": category, "advice": advice})


@app.route("/api/family-plan", methods=["POST"])
def family_plan():
    data    = request.get_json(silent=True) or {}
    members = data.get("members", [])
    if not members:
        return jsonify({"error": "Please provide family member details"}), 400
    system = _build_system_prompt()
    members_text = "\n".join(
        f"  - {m.get('name','Member')}: Age {m.get('age','?')}, "
        f"Gender {m.get('gender','?')}, "
        f"Health conditions: {m.get('conditions', 'none')}, "
        f"Dietary restrictions: {m.get('restrictions', 'none')}"
        for m in members
    )
    prompt = (
        f"{system}\n\n"
        f"Create a comprehensive family nutrition plan for the following members:\n"
        f"{members_text}\n\n"
        f"Provide: 1) Individual nutrition requirements for each member "
        f"2) A common family meal plan that suits all members "
        f"3) Separate customizations where individual needs differ "
        f"4) Shopping list for a week "
        f"5) Meal prep tips for the family.\n\n"
        f"NutriBot:"
    )
    return jsonify({"family_plan": generate_response(prompt)})


@app.route("/api/healthy-recipe", methods=["POST"])
def healthy_recipe():
    data        = request.get_json(silent=True) or {}
    ingredients = data.get("ingredients", "")
    preferences = data.get("preferences", "")
    if not ingredients:
        return jsonify({"error": "Please provide ingredients"}), 400
    system = _build_system_prompt()
    prompt = (
        f"{system}\n\n"
        f"Suggest 3 healthy recipes using these ingredients: {ingredients}.\n"
        f"Dietary preferences/restrictions: {preferences or 'none'}.\n\n"
        f"For each recipe provide: Recipe name, ingredients with quantities, step-by-step "
        f"instructions, nutritional info per serving, health benefits, and difficulty level.\n\n"
        f"NutriBot:"
    )
    return jsonify({"recipes": generate_response(prompt)})


@app.route("/api/nutrition-tips", methods=["POST"])
def nutrition_tips():
    data     = request.get_json(silent=True) or {}
    category = data.get("category", "general")
    system   = _build_system_prompt()
    prompt = (
        f"{system}\n\n"
        f"Provide 10 expert nutrition tips for category: {category}.\n"
        f"Make them practical, science-backed, and easy to implement in daily life. "
        f"Include specific Indian food examples where applicable.\n\n"
        f"NutriBot:"
    )
    return jsonify({"tips": generate_response(prompt)})


@app.route("/api/health-check")
def health_check():
    return jsonify({
        "status": "healthy",
        "service": "AI Nutrition Agent",
        "model": "meta-llama/llama-3-3-70b-instruct",
        "timestamp": datetime.utcnow().isoformat(),
        "agent_config": {
            "tone": AGENT_INSTRUCTIONS["tone"],
            "diet_specialization": AGENT_INSTRUCTIONS["diet_specialization"],
            "regional_cuisine": AGENT_INSTRUCTIONS["regional_cuisine"],
        },
    })


# =============================================================================
#  Entry point
# =============================================================================
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    print(f"🥗 NutriBot starting on http://localhost:{port}")
    print(f"   Tone: {AGENT_INSTRUCTIONS['tone']} | Diet: {AGENT_INSTRUCTIONS['diet_specialization']} | Cuisine: {AGENT_INSTRUCTIONS['regional_cuisine']}")
    app.run(host="0.0.0.0", port=port, debug=debug)
