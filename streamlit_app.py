"""
NutriBot — Streamlit UI
Powered by IBM Watsonx.ai (Llama-3) + Streamlit Cloud
"""

import os
import streamlit as st
from dotenv import load_dotenv
from ibm_watsonx_ai import Credentials
from ibm_watsonx_ai.foundation_models import ModelInference
from ibm_watsonx_ai.metanames import GenTextParamsMetaNames as GenParams

load_dotenv()

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="NutriBot 🥗",
    page_icon="🥗",
    layout="centered",
    initial_sidebar_state="expanded",
)

# ── Agent instructions ────────────────────────────────────────────────────────
AGENT_INSTRUCTIONS = {
    "tone": "friendly",
    "diet_specialization": "balanced",
    "regional_cuisine": "indian",
    "language": "english",
    "safety_rules": [
        "Never recommend diets below 1000 kcal/day without medical supervision.",
        "Always advise consulting a doctor or registered dietitian for medical conditions.",
        "Do not diagnose diseases or prescribe medications.",
        "Flag extreme dietary practices and recommend professional guidance.",
        "For children under 5 or elderly above 75, always recommend specialist consultation.",
    ],
    "custom_system_prompt_additions": (
        "You have deep expertise in Indian cuisine including regional dishes from North India, "
        "South India, East India, and West India. You know the nutritional profiles of common "
        "Indian foods like dal, sabzi, roti, rice, idli, dosa, poha, upma, khichdi, and "
        "traditional spices like turmeric, cumin, coriander, and fenugreek."
    ),
}

# ── IBM Watsonx credentials ───────────────────────────────────────────────────
def _get_credentials() -> Credentials:
    # Streamlit Cloud: use st.secrets; fallback to env vars for local dev
    api_key    = st.secrets.get("IBM_API_KEY",    os.getenv("IBM_API_KEY", ""))
    url        = st.secrets.get("IBM_URL",         os.getenv("IBM_URL", "https://us-south.ml.cloud.ibm.com"))
    url        = url.rstrip("/").replace("dataplatform.cloud.ibm.com", "ml.cloud.ibm.com")
    return Credentials(url=url, api_key=api_key)

def _get_project_id() -> str:
    return st.secrets.get("IBM_PROJECT_ID", os.getenv("IBM_PROJECT_ID", ""))

@st.cache_resource(show_spinner=False)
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
        credentials=_get_credentials(),
        project_id=_get_project_id(),
    )

# ── Prompt helpers ────────────────────────────────────────────────────────────
def _system_prompt() -> str:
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
    rules = "\n".join(f"  - {r}" for r in AGENT_INSTRUCTIONS["safety_rules"])
    return (
        f"You are NutriBot, an expert AI Nutrition Agent powered by IBM Watsonx. "
        f"{tone_map.get(AGENT_INSTRUCTIONS['tone'], '')} "
        f"{diet_map.get(AGENT_INSTRUCTIONS['diet_specialization'], '')} "
        f"{cuisine_map.get(AGENT_INSTRUCTIONS['regional_cuisine'], '')}\n\n"
        f"SAFETY RULES (never override):\n{rules}\n\n"
        f"{AGENT_INSTRUCTIONS['custom_system_prompt_additions']}\n\n"
        f"Always structure responses with headings, bullet points, and calorie/macro estimates where relevant."
    )

def ask(prompt: str) -> str:
    try:
        model   = _get_model()
        result  = model.generate_text(prompt=prompt)
        return result.strip() if result else "Sorry, no response was generated. Please try again."
    except Exception as e:
        return f"⚠️ Error: {e}"

# ── Sidebar navigation ────────────────────────────────────────────────────────
st.sidebar.title("🥗 NutriBot")
st.sidebar.caption("AI Nutrition Agent · IBM Watsonx")

feature = st.sidebar.radio(
    "Choose a feature",
    [
        "💬 Chat",
        "📅 7-Day Meal Plan",
        "🔢 Calorie Analysis",
        "⚖️ BMI Advice",
        "👨‍👩‍👧 Family Nutrition Plan",
        "🍳 Healthy Recipe Finder",
        "💡 Nutrition Tips",
    ],
)

st.sidebar.markdown("---")
st.sidebar.caption("Powered by IBM Watsonx · Llama-3-3-70B")

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: Chat
# ─────────────────────────────────────────────────────────────────────────────
if feature == "💬 Chat":
    st.title("💬 NutriBot Chat")
    st.caption("Ask anything about nutrition, diet, food, or healthy eating.")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Render history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    user_input = st.chat_input("Ask NutriBot something…")
    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        with st.chat_message("assistant"):
            with st.spinner("Thinking…"):
                history_text = "\n".join(
                    f"{'User' if m['role']=='user' else 'NutriBot'}: {m['content']}"
                    for m in st.session_state.messages[-6:]
                )
                prompt = (
                    f"{_system_prompt()}\n\n"
                    f"--- CONVERSATION HISTORY ---\n{history_text}\n\n"
                    f"--- USER MESSAGE ---\n{user_input}\n\nNutriBot:"
                )
                reply = ask(prompt)
            st.markdown(reply)

        st.session_state.messages.append({"role": "assistant", "content": reply})

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: 7-Day Meal Plan
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "📅 7-Day Meal Plan":
    st.title("📅 7-Day Personalized Meal Plan")

    col1, col2 = st.columns(2)
    with col1:
        age    = st.number_input("Age", 5, 100, 30)
        weight = st.number_input("Weight (kg)", 20, 300, 70)
        goal   = st.selectbox("Goal", ["Weight loss", "Weight gain", "Maintenance", "Muscle building"])
    with col2:
        gender   = st.selectbox("Gender", ["Male", "Female", "Other"])
        height   = st.number_input("Height (cm)", 100, 250, 165)
        activity = st.selectbox("Activity Level", ["Sedentary", "Light", "Moderate", "Active", "Very active"])

    restrictions = st.text_input("Dietary restrictions (e.g. no gluten, lactose-free)", "none")

    if st.button("Generate Meal Plan 🍽️", type="primary"):
        with st.spinner("Creating your 7-day meal plan…"):
            prompt = (
                f"{_system_prompt()}\n\n"
                f"Generate a detailed 7-day meal plan for:\n"
                f"  Age: {age}, Gender: {gender}, Weight: {weight} kg, Height: {height} cm\n"
                f"  Goal: {goal}, Activity: {activity}, Restrictions: {restrictions}\n\n"
                f"For each day: Breakfast, Mid-morning snack, Lunch, Evening snack, Dinner. "
                f"Include portion sizes, approximate calories, and a daily nutritional summary.\n\nNutriBot:"
            )
            st.markdown(ask(prompt))

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: Calorie Analysis
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "🔢 Calorie Analysis":
    st.title("🔢 Calorie & Macro Analysis")

    foods = st.text_area(
        "Enter foods or meals (one per line or comma-separated)",
        placeholder="e.g. 2 rotis, 1 cup dal, 100g paneer, 1 banana",
        height=130,
    )

    if st.button("Analyse 🔍", type="primary"):
        if not foods.strip():
            st.warning("Please enter at least one food item.")
        else:
            with st.spinner("Analysing nutrition…"):
                prompt = (
                    f"{_system_prompt()}\n\n"
                    f"Provide a detailed calorie and macro-nutrient analysis for:\n{foods}\n\n"
                    f"Include: calories, protein (g), carbs (g), fats (g), fiber (g), key vitamins & minerals. "
                    f"Also give health insights and improvement suggestions.\n\nNutriBot:"
                )
                st.markdown(ask(prompt))

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: BMI Advice
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "⚖️ BMI Advice":
    st.title("⚖️ BMI Calculator & Nutrition Advice")

    col1, col2 = st.columns(2)
    with col1:
        weight = st.number_input("Weight (kg)", 20.0, 300.0, 70.0, step=0.5)
        age    = st.number_input("Age", 5, 100, 30)
    with col2:
        height = st.number_input("Height (cm)", 100.0, 250.0, 165.0, step=0.5)
        gender = st.selectbox("Gender", ["Male", "Female", "Other"])

    if st.button("Calculate BMI & Get Advice 📊", type="primary"):
        h_m  = height / 100
        bmi  = round(weight / (h_m ** 2), 1)
        if bmi < 18.5:   category = "Underweight"
        elif bmi < 25:   category = "Normal weight"
        elif bmi < 30:   category = "Overweight"
        else:            category = "Obese"

        col_a, col_b = st.columns(2)
        col_a.metric("Your BMI", bmi)
        col_b.metric("Category", category)

        with st.spinner("Generating personalised advice…"):
            prompt = (
                f"{_system_prompt()}\n\n"
                f"A person has BMI {bmi} ({category}). Age={age}, Gender={gender}, "
                f"Weight={weight}kg, Height={height}cm.\n\n"
                f"Provide: 1) BMI interpretation 2) Ideal weight range 3) Personalised nutrition advice "
                f"4) Daily calorie intake 5) Top 5 dietary tips 6) Foods to include and avoid.\n\nNutriBot:"
            )
            st.markdown(ask(prompt))

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: Family Nutrition Plan
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "👨‍👩‍👧 Family Nutrition Plan":
    st.title("👨‍👩‍👧 Family Nutrition Plan")

    num_members = st.number_input("Number of family members", 1, 10, 3)
    members = []
    for i in range(int(num_members)):
        st.markdown(f"**Member {i+1}**")
        c1, c2, c3, c4 = st.columns(4)
        name        = c1.text_input("Name",         key=f"name_{i}",   value=f"Member {i+1}")
        age         = c2.number_input("Age",         key=f"age_{i}",    min_value=1, max_value=100, value=30)
        gender      = c3.selectbox("Gender",         key=f"gender_{i}", options=["Male","Female","Other"])
        conditions  = c4.text_input("Health issues", key=f"cond_{i}",   value="none")
        restrictions= st.text_input("Dietary restrictions", key=f"rest_{i}", value="none")
        members.append({"name": name, "age": age, "gender": gender,
                        "conditions": conditions, "restrictions": restrictions})

    if st.button("Generate Family Plan 👪", type="primary"):
        with st.spinner("Creating family nutrition plan…"):
            members_text = "\n".join(
                f"  - {m['name']}: Age {m['age']}, Gender {m['gender']}, "
                f"Conditions: {m['conditions']}, Restrictions: {m['restrictions']}"
                for m in members
            )
            prompt = (
                f"{_system_prompt()}\n\n"
                f"Create a comprehensive family nutrition plan for:\n{members_text}\n\n"
                f"Provide: 1) Individual requirements 2) Common family meal plan "
                f"3) Customizations per member 4) Weekly shopping list 5) Meal prep tips.\n\nNutriBot:"
            )
            st.markdown(ask(prompt))

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: Healthy Recipe Finder
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "🍳 Healthy Recipe Finder":
    st.title("🍳 Healthy Recipe Finder")

    ingredients  = st.text_area("Ingredients you have", placeholder="e.g. spinach, paneer, tomatoes, onion, cumin", height=100)
    preferences  = st.text_input("Dietary preferences / restrictions", placeholder="e.g. vegan, no onion, low-oil")

    if st.button("Find Recipes 🥘", type="primary"):
        if not ingredients.strip():
            st.warning("Please enter at least one ingredient.")
        else:
            with st.spinner("Finding healthy recipes…"):
                prompt = (
                    f"{_system_prompt()}\n\n"
                    f"Suggest 3 healthy recipes using: {ingredients}.\n"
                    f"Preferences: {preferences or 'none'}.\n\n"
                    f"For each recipe: name, ingredients with quantities, step-by-step instructions, "
                    f"nutritional info per serving, health benefits, difficulty level.\n\nNutriBot:"
                )
                st.markdown(ask(prompt))

# ─────────────────────────────────────────────────────────────────────────────
#  FEATURE: Nutrition Tips
# ─────────────────────────────────────────────────────────────────────────────
elif feature == "💡 Nutrition Tips":
    st.title("💡 Expert Nutrition Tips")

    category = st.selectbox("Select a category", [
        "General Wellness", "Weight Loss", "Muscle Building", "Diabetes Management",
        "Heart Health", "Gut Health", "Immunity Boost", "Pregnancy Nutrition",
        "Child Nutrition", "Senior Nutrition", "Energy & Fatigue",
    ])

    if st.button("Get Tips ✨", type="primary"):
        with st.spinner("Fetching expert tips…"):
            prompt = (
                f"{_system_prompt()}\n\n"
                f"Provide 10 expert, science-backed nutrition tips for: {category}.\n"
                f"Make them practical and easy to implement. Include Indian food examples.\n\nNutriBot:"
            )
            st.markdown(ask(prompt))

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.caption("🥗 NutriBot · Powered by IBM Watsonx Granite · Built with IBM Bob")
