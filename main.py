from fastapi import FastAPI
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
import uuid
import os

from openai import OpenAI

# -------- OpenAI Client --------
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

app = FastAPI(
    title="AI Travel Planner",
    version="5.0 (LLM Powered)"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
PDF_DIR = BASE_DIR / "pdfs"
PDF_DIR.mkdir(exist_ok=True)

# ---------------- FRONTEND ----------------
@app.get("/", response_class=HTMLResponse)
def home():
    return (TEMPLATES_DIR / "index.html").read_text(encoding="utf-8")

# ---------------- AI GENERATOR ----------------
def ai_travel_text(city, days, budget):
    prompt = f"""
You are a friendly travel planner.

Create a short human-like travel plan for:
City: {city}
Days: {days}
Budget: ₹{budget}

Include:
- Friendly advice
- Budget realism
- Simple itinerary idea
Write in Bengali mixed with English.
"""

    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=250
        )
        return response.choices[0].message.content
    except Exception:
        return (
            f"{city} ভ্রমণের জন্য {days} দিন ভালো। "
            f"₹{budget} বাজেটে simple hotel, local food বেছে নিলে ট্রিপটা manageable হবে।"
        )

# ---------------- LOGIC ----------------
def generate_plan(city, days, budget):
    per_day = budget // days
    itinerary = []

    for d in range(1, days + 1):
        itinerary.append({
            "day": f"Day {d}",
            "activity": f"{city} sightseeing & local exploration",
            "budget": f"₹{per_day}"
        })

    ai_message = ai_travel_text(city, days, budget)
    warning = "⚠️ বাজেট কম" if per_day < 800 else "✅ বাজেট ঠিক আছে"

    return itinerary, ai_message, warning

# ---------------- API ----------------
@app.get("/plan")
def plan(city: str, days: int, budget: int):
    itinerary, ai_message, warning = generate_plan(city, days, budget)
    return {
        "city": city,
        "days": days,
        "budget": budget,
        "ai_message": ai_message,
        "warning": warning,
        "itinerary": itinerary
    }

# ---------------- PDF ----------------
@app.get("/download-pdf")
def download_pdf(city: str, days: int, budget: int):
    itinerary, ai_message, warning = generate_plan(city, days, budget)

    file_id = str(uuid.uuid4())
    file_path = PDF_DIR / f"{file_id}.pdf"

    c = canvas.Canvas(str(file_path), pagesize=A4)
    text = c.beginText(40, 800)

    text.setFont("Helvetica-Bold", 16)
    text.textLine("AI Travel Planner")
    text.textLine("")

    text.setFont("Helvetica", 12)
    text.textLine(f"City: {city}")
    text.textLine(f"Days: {days}")
    text.textLine(f"Budget: ₹{budget}")
    text.textLine("")
    text.textLine(ai_message)
    text.textLine(warning)
    text.textLine("")

    for item in itinerary:
        text.textLine(f"{item['day']}: {item['activity']} ({item['budget']})")

    c.drawText(text)
    c.save()

    return FileResponse(file_path, filename="travel_plan.pdf")
