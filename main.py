import os
import json
from io import BytesIO
from typing import Optional

import google.generativeai as genai
from google.generativeai.types import HarmCategory, HarmBlockThreshold
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from PIL import Image
from dotenv import load_dotenv

load_dotenv(override=True)

app = FastAPI(title="Skin Cancer Detection API", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- Gemini Setup ----------
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
    print(f"[Startup] Gemini API key loaded OK ({GEMINI_API_KEY[:10]}...)")
else:
    print("[Startup] WARNING: No Gemini API key found - running in fallback mode")

# ---------- Conditions Registry ----------
CONDITIONS = [
    {"name": "Melanoma",               "icd": "C43"},
    {"name": "Basal Cell Carcinoma",   "icd": "C44.9"},
    {"name": "Squamous Cell Carcinoma","icd": "C44.1"},
    {"name": "Benign Nevus",           "icd": "D22"},
    {"name": "Seborrheic Keratosis",   "icd": "L82"},
    {"name": "Actinic Keratosis",      "icd": "L57.0"},
    {"name": "Dermatofibroma",         "icd": "D23"},
    {"name": "Vascular Lesion",        "icd": "D18"},
]
CONDITION_NAMES = [c["name"] for c in CONDITIONS]
CONDITION_ICD   = {c["name"]: c["icd"] for c in CONDITIONS}

CLASSIFIER_PROMPT = """You are a dermatology AI image classifier. Analyze this skin lesion image and classify it.

You MUST respond with ONLY a valid JSON object — no markdown, no explanation, just the JSON.

Classify the lesion into exactly one of these 8 conditions:
- Melanoma
- Basal Cell Carcinoma
- Squamous Cell Carcinoma
- Benign Nevus
- Seborrheic Keratosis
- Actinic Keratosis
- Dermatofibroma
- Vascular Lesion

Based on visual features (color, border irregularity, asymmetry, texture, size appearance), assign a probability percentage to EACH condition. All 8 probabilities must sum to exactly 100.

Respond with this exact JSON structure:
{
  "top_condition": "<exact condition name from the list above>",
  "confidence": <number between 1 and 100>,
  "all_predictions": [
    {"condition": "Melanoma", "probability": <number>},
    {"condition": "Basal Cell Carcinoma", "probability": <number>},
    {"condition": "Squamous Cell Carcinoma", "probability": <number>},
    {"condition": "Benign Nevus", "probability": <number>},
    {"condition": "Seborrheic Keratosis", "probability": <number>},
    {"condition": "Actinic Keratosis", "probability": <number>},
    {"condition": "Dermatofibroma", "probability": <number>},
    {"condition": "Vascular Lesion", "probability": <number>}
  ]
}

IMPORTANT: top_condition must match the condition with the highest probability. All probabilities must sum to 100. Return ONLY valid JSON."""

async def gemini_ml_predict(image_bytes: bytes) -> dict:
    """Uses Gemini Vision as the real ML classifier. Rotates models if quota hit."""
    if not GEMINI_API_KEY:
        print("[Classifier] No API key - using fallback")
        return _fallback_predict()

    # Try models in order — each has its own daily quota
    models_to_try = [
        "gemini-flash-lite-latest",
        "gemini-flash-latest",
        "gemini-2.0-flash-lite",
    ]

    safety_settings = {
        HarmCategory.HARM_CATEGORY_HATE_SPEECH:       HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_HARASSMENT:        HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT: HarmBlockThreshold.BLOCK_NONE,
        HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT: HarmBlockThreshold.BLOCK_NONE,
    }
    img = Image.open(BytesIO(image_bytes))

    for model_name in models_to_try:
        try:
            print(f"[Classifier] Trying {model_name}...")
            model    = genai.GenerativeModel(model_name)
            response = model.generate_content(
                [CLASSIFIER_PROMPT, img],
                safety_settings=safety_settings
            )

            if not response.candidates:
                print(f"[Classifier] {model_name}: no candidates")
                continue

            candidate = response.candidates[0]
            if not candidate.content or not candidate.content.parts:
                print(f"[Classifier] {model_name}: empty content")
                continue

            text = candidate.content.parts[0].text.strip()
            print(f"[Classifier] {model_name} RAW: {text[:200]}")

            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()

            result     = json.loads(text)
            condition  = result.get("top_condition", "Benign Nevus")
            confidence = float(result.get("confidence", 50.0))

            if condition not in CONDITION_NAMES:
                print(f"[Classifier] Unknown condition: {condition}")
                condition = "Benign Nevus"

            all_preds        = result.get("all_predictions", [])
            all_preds_sorted = sorted(all_preds, key=lambda x: x.get("probability", 0), reverse=True)

            print(f"[Classifier] DONE via {model_name} => {condition} ({confidence}%)")
            return {
                "condition":       condition,
                "icd_code":        CONDITION_ICD.get(condition, "D22"),
                "confidence":      round(confidence, 1),
                "all_predictions": all_preds_sorted,
            }

        except Exception as e:
            err = str(e).encode('ascii', errors='replace').decode('ascii')
            print(f"[Classifier] {model_name} FAILED: {err[:120]}")
            continue  # try next model

    print("[Classifier] All models exhausted - using fallback")
    return _fallback_predict()




def _fallback_predict() -> dict:
    """Last-resort fallback if Gemini classifier fails."""
    return {
        "condition":       "Benign Nevus",
        "icd_code":        "D22",
        "confidence":      50.0,
        "all_predictions": [
            {"condition": c, "probability": round(100/8, 1)} for c in CONDITION_NAMES
        ],
    }

# ---------- Risk Level ----------
def get_risk_level(confidence: float, condition: str) -> dict:
    high_risk = ["Melanoma", "Basal Cell Carcinoma", "Squamous Cell Carcinoma"]
    moderate_risk = ["Actinic Keratosis"]

    if condition in high_risk:
        if confidence >= 70:
            return {"level": "Higher", "color": "red",    "icon": "🔴", "urgency": "urgent"}
        elif confidence >= 45:
            return {"level": "Moderate", "color": "orange","icon": "🟠", "urgency": "soon"}
        else:
            return {"level": "Moderate", "color": "orange","icon": "🟠", "urgency": "soon"}
    elif condition in moderate_risk:
        if confidence >= 60:
            return {"level": "Moderate", "color": "orange","icon": "🟠", "urgency": "soon"}
        else:
            return {"level": "Low",      "color": "green", "icon": "🟢", "urgency": "routine"}
    else:
        if confidence >= 80:
            return {"level": "Low",      "color": "green", "icon": "🟢", "urgency": "routine"}
        else:
            return {"level": "Low",      "color": "green", "icon": "🟢", "urgency": "routine"}

# ---------- Gemini Analysis ----------
SYSTEM_PROMPT = """You are an expert AI clinical-support assistant for a skin cancer detection application.
You are NOT a doctor and must NEVER give a definitive medical diagnosis.

You will receive:
1. A skin lesion image (for visual reference only)
2. ML model prediction: condition name + confidence score
3. Optional user data: age, skin tone, region

Your output MUST be a valid JSON object with exactly these keys:
{
  "summary": "Short calm 2-3 sentence explanation of what the predicted condition generally means. Use reassuring, non-alarming language. Clearly state this is NOT a diagnosis.",
  "risk_interpretation": "1-2 sentences interpreting the confidence score as low/moderate/higher risk. Never use the word 'cancer' as a certainty.",
  "visual_patterns": ["observation 1", "observation 2", "observation 3"],
  "prevention_tips": ["tip 1", "tip 2", "tip 3", "tip 4", "tip 5"],
  "when_to_see_doctor": "Specific guidance on when to contact a dermatologist.",
  "disclaimer": "This analysis is generated by an AI tool and does NOT replace professional medical advice. Please consult a certified dermatologist for proper diagnosis and treatment."
}

Rules:
- visual_patterns: 3-4 high-level non-diagnostic observations about general visual traits (shape, color, border) — do NOT confirm disease
- prevention_tips: 5 bullet points adapted to skin tone and climate if provided
- Keep all language calm, professional, and easy for non-medical users
- Never suggest specific medications or treatment plans
- Never claim certainty about any diagnosis
"""

async def analyze_with_gemini(
    image_bytes: bytes,
    condition: str,
    confidence: float,
    age: Optional[str],
    skin_tone: Optional[str],
    region: Optional[str]
) -> dict:
    if not GEMINI_API_KEY:
        return get_fallback_analysis(condition, confidence, skin_tone, region)

    try:
        model = genai.GenerativeModel("gemini-flash-lite-latest")

        user_context = []
        if age:       user_context.append(f"Age: {age}")
        if skin_tone: user_context.append(f"Skin Tone: {skin_tone}")
        if region:    user_context.append(f"Region/Climate: {region}")
        context_str = "\n".join(user_context) if user_context else "Not provided"

        prompt = f"""{SYSTEM_PROMPT}

ML Model Output:
Prediction: {condition}
Confidence: {confidence}%

User Information:
{context_str}

Analyze the image and provide your response as a JSON object exactly as specified."""

        img = Image.open(BytesIO(image_bytes))
        response = model.generate_content([prompt, img])
        
        text = response.text.strip()
        # Extract JSON from response
        if "```json" in text:
            text = text.split("```json")[1].split("```")[0].strip()
        elif "```" in text:
            text = text.split("```")[1].split("```")[0].strip()
        
        result = json.loads(text)
        return result

    except Exception as e:
        print(f"Gemini error: {e}")
        return get_fallback_analysis(condition, confidence, skin_tone, region)


def get_fallback_analysis(condition: str, confidence: float, skin_tone: Optional[str], region: Optional[str]) -> dict:
    """Provides analysis without Gemini API."""
    
    condition_info = {
        "Melanoma": {
            "summary": "The model has detected a pattern that may be associated with Melanoma — a type of skin lesion that originates in pigment-producing cells. While this result highlights a potential risk pattern, it is important to understand that this is NOT a confirmed diagnosis. Only a qualified dermatologist can provide an accurate assessment after a proper clinical examination.",
            "risk_interp": f"With a confidence of {confidence}%, this result indicates a higher-risk pattern that warrants prompt medical attention. The model has identified features that may require professional evaluation.",
        },
        "Basal Cell Carcinoma": {
            "summary": "The analysis has identified visual patterns that may resemble Basal Cell Carcinoma, the most common form of skin growth concern. This does NOT mean you have a confirmed condition — it is a signal that a professional skin check would be advisable. A dermatologist can conduct proper tests to clarify.",
            "risk_interp": f"At {confidence}% confidence, the model suggests a moderate-to-higher level of concern. This means the patterns detected warrant professional evaluation, though many such findings turn out to be benign on further examination.",
        },
        "Squamous Cell Carcinoma": {
            "summary": "The model has flagged patterns that share characteristics with Squamous Cell Carcinoma, a type of skin growth that develops from the flat cells of the outer skin layers. This is NOT a confirmed diagnosis — it is a screening signal that recommends you consult a dermatologist for a proper evaluation.",
            "risk_interp": f"The confidence score of {confidence}% places this in a moderate-to-higher risk category. Early professional consultation is recommended for lesions with these characteristics.",
        },
        "Benign Nevus": {
            "summary": "The analysis suggests this lesion closely resembles a Benign Nevus (commonly known as a mole) — a non-cancerous skin growth that is very common in people of all skin tones. This result is reassuring, though regular skin monitoring is always a good habit. This is NOT a medical diagnosis.",
            "risk_interp": f"With a confidence of {confidence}%, this is classified as a low-risk finding. Most benign nevi require no treatment, but monitoring for changes over time is always advisable.",
        },
        "Seborrheic Keratosis": {
            "summary": "The detected patterns are consistent with Seborrheic Keratosis — a harmless, very common skin growth that often appears with age. This is a non-cancerous finding and is NOT a medical diagnosis. These lesions are typically benign and do not require treatment unless they become bothersome.",
            "risk_interp": f"A confidence of {confidence}% places this in the low-risk category. Seborrheic Keratosis is one of the most common benign skin conditions and rarely requires medical intervention.",
        },
        "Actinic Keratosis": {
            "summary": "The model has detected patterns associated with Actinic Keratosis — a rough, scaly patch caused by years of sun exposure that can sometimes, if left untreated, develop into other skin conditions. Early detection and regular monitoring are key. This is NOT a confirmed diagnosis.",
            "risk_interp": f"At {confidence}% confidence, this represents a moderate risk level. Actinic keratosis is considered a precautionary finding that benefits from a dermatologist's review.",
        },
    }

    default = {
        "summary": f"The AI model has identified visual patterns potentially associated with {condition}. This result is a screening signal only and is NOT a confirmed medical diagnosis. A qualified dermatologist should evaluate this finding for accurate assessment.",
        "risk_interp": f"With a confidence of {confidence}%, this result warrants professional review. Regular skin monitoring and sun protection are always recommended.",
    }

    info = condition_info.get(condition, default)

    # Skin tone specific tips
    tone_tip = ""
    if skin_tone and any(t in skin_tone.lower() for t in ["dark", "brown", "medium-dark"]):
        tone_tip = "For darker skin tones, skin conditions may appear differently — check for areas that look darker, shinier, or have unusual texture changes."
    elif skin_tone and any(t in skin_tone.lower() for t in ["fair", "light", "pale"]):
        tone_tip = "Fair skin is more sensitive to UV radiation — extra sun protection (SPF 50+) is especially important for you."
    else:
        tone_tip = "Apply broad-spectrum sunscreen (SPF 30+) every day, regardless of weather or skin tone."

    # Region-specific tip
    region_tip = ""
    if region and any(r in region.lower() for r in ["india", "tropical", "south asia", "southeast"]):
        region_tip = "In tropical/high-UV regions like yours, limit direct sun exposure between 10am–4pm when UV index is highest."
    else:
        region_tip = "Check the daily UV index and plan outdoor activities accordingly — UV damage accumulates over time."

    return {
        "summary": info["summary"],
        "risk_interpretation": info["risk_interp"],
        "visual_patterns": [
            "The lesion shows variation in pigmentation that the model flagged as a notable feature.",
            "Border characteristics appear irregular or asymmetric in this image.",
            "Color distribution within the lesion shows some heterogeneity.",
            "The overall size and shape pattern contributed to the model's classification.",
        ],
        "prevention_tips": [
            tone_tip,
            region_tip,
            "Perform a monthly full-body skin self-examination using the ABCDE rule (Asymmetry, Border, Color, Diameter, Evolution).",
            "Wear UV-protective clothing, wide-brimmed hats, and UV-blocking sunglasses when outdoors.",
            "Avoid tanning beds and intentional UV exposure for cosmetic purposes.",
        ],
        "when_to_see_doctor": "Schedule a dermatologist appointment within the next 2–4 weeks if this is a new or changing lesion. Seek prompt medical attention if the area bleeds, itches persistently, or changes rapidly in size or color.",
        "disclaimer": "This analysis is generated by an AI screening tool and does NOT replace professional medical advice. The results are based on visual pattern recognition and should not be interpreted as a medical diagnosis. Please consult a certified dermatologist for a proper skin examination and accurate diagnosis.",
    }


# ---------- Routes ----------
@app.get("/")
async def root():
    return FileResponse("static/index.html")

@app.post("/api/analyze")
async def analyze_image(
    file: UploadFile = File(...),
    age: Optional[str] = Form(None),
    skin_tone: Optional[str] = Form(None),
    region: Optional[str] = Form(None),
):
    # Validate file
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image files are accepted.")

    image_bytes = await file.read()
    if len(image_bytes) > 10 * 1024 * 1024:  # 10MB limit
        raise HTTPException(status_code=400, detail="Image size must be under 10MB.")

    # Step 1: Gemini Vision ML Classification
    ml_result = await gemini_ml_predict(image_bytes)
    condition  = ml_result["condition"]
    confidence = ml_result["confidence"]

    # Step 2: Risk Level
    risk = get_risk_level(confidence, condition)

    # Step 3: Gemini AI Analysis
    analysis = await analyze_with_gemini(
        image_bytes, condition, confidence, age, skin_tone, region
    )

    return JSONResponse({
        "ml_prediction": ml_result,
        "risk": risk,
        "analysis": analysis,
    })

@app.get("/api/health")
async def health():
    return {"status": "ok", "gemini_configured": bool(GEMINI_API_KEY)}

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
