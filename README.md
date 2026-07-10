# NutriBot — AI Nutrition Agent
## Powered by IBM Watsonx.ai (Granite) + Flask

---

## 📁 Project Structure

```
nutrition/
├── app.py                  ← Flask backend + AGENT_INSTRUCTIONS
├── requirements.txt        ← Python dependencies
├── .env.example            ← Environment variable template
├── .env                    ← Your secrets (never commit!)
├── templates/
│   └── index.html          ← Single-page frontend
└── static/
    ├── css/style.css       ← Styles (dark mode, responsive)
    └── js/app.js           ← Frontend logic
```

---

## ⚡ Quick Start (Local)

### 1. Clone / open the project
```bash
cd nutrition
```

### 2. Create a virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
copy .env.example .env      # Windows
cp .env.example .env        # macOS/Linux
```
Edit `.env` and fill in:
| Variable | Where to find it |
|---|---|
| `IBM_API_KEY` | https://cloud.ibm.com/iam/apikeys |
| `IBM_PROJECT_ID` | Your Watsonx project → Manage → General → Project ID |
| `IBM_URL` | Keep default or change region (eu-de, jp-tok, au-syd) |

### 5. Run the app
```bash
python app.py
```
Open **http://localhost:5000** in your browser.

---

## 🎨 Customizing the Agent

Open `app.py` and edit the `AGENT_INSTRUCTIONS` dictionary at the top:

```python
AGENT_INSTRUCTIONS = {
    "tone": "friendly",           # friendly | professional | motivational
    "diet_specialization": "balanced",  # balanced | vegetarian | vegan | keto | diabetic
    "regional_cuisine": "indian", # indian | global | mediterranean
    "language": "english",        # english | hinglish
    "safety_rules": [             # add/remove rules as needed
        "Never recommend diets below 1000 kcal/day...",
        ...
    ],
    "custom_system_prompt_additions": "Your extra instructions here...",
}
```

No other code changes needed — the system prompt is auto-built from these values.

---

## 🌐 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET  | `/` | Web application UI |
| POST | `/api/chat` | General nutrition chat |
| POST | `/api/meal-plan` | Generate 7-day meal plan |
| POST | `/api/calorie-analysis` | Analyze food calories & macros |
| POST | `/api/bmi-advice` | BMI calculation + AI advice |
| POST | `/api/family-plan` | Family nutrition planning |
| POST | `/api/healthy-recipe` | Recipe suggestions from ingredients |
| POST | `/api/nutrition-tips` | Category-specific nutrition tips |
| GET  | `/api/health-check` | Service health + agent config |

### Example API call
```bash
curl -X POST http://localhost:5000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What should I eat for breakfast to lose weight?", "context": {}}'
```

---

## 🚀 Production Deployment

### Option A — Gunicorn (Linux/Mac VPS)
```bash
gunicorn -w 2 -b 0.0.0.0:5000 app:app
```

### Option B — IBM Code Engine
```bash
# Install IBM Cloud CLI + Code Engine plugin
ibmcloud login --apikey $IBM_API_KEY
ibmcloud ce project create --name nutribot
ibmcloud ce app create \
  --name nutribot \
  --image icr.io/youraccount/nutribot:latest \
  --port 5000 \
  --env-from-secret nutribot-secrets
```

### Option C — Docker
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 5000
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]
```
```bash
docker build -t nutribot .
docker run -p 5000:5000 --env-file .env nutribot
```

### Option D — Heroku / Railway / Render
Add a `Procfile`:
```
web: gunicorn app:app
```
Set environment variables in the platform dashboard.

---

## 🔒 Security Notes

- Never commit `.env` to Git (it's in `.gitignore`)
- Use IBM IAM trusted profiles for production deployments
- Enable HTTPS/TLS in production (reverse proxy: nginx or Caddy)
- Rate-limit the `/api/chat` endpoint for public deployments

---

## 🧠 IBM Watsonx Model

Default model: **`ibm/granite-13b-chat-v2`**

To change the model, edit `app.py`:
```python
return ModelInference(
    model_id="ibm/granite-20b-multilingual",  # or any available model
    ...
)
```

Available Granite models on Watsonx:
- `ibm/granite-13b-chat-v2` (default, best for chat)
- `ibm/granite-13b-instruct-v2`
- `ibm/granite-20b-multilingual`
- `meta-llama/llama-3-70b-instruct` (if enabled on your instance)

---

## 📦 Dependencies

```
flask==3.0.3
python-dotenv==1.0.1
ibm-watsonx-ai==1.1.2
ibm-cloud-sdk-core==3.20.3
gunicorn==22.0.0
requests==2.32.3
Werkzeug==3.0.3
```

---

## 🙏 Credits

- AI Engine: IBM Watsonx Granite
- Backend: Python Flask
- Frontend: Bootstrap 5 + Bootstrap Icons
- Built with IBM Bob
