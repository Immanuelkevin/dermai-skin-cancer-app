# 🔬 DermAI — Skin Cancer Detection Web App

> AI-powered skin lesion screening across all skin tones. Built with FastAPI + Gemini Vision AI.

---

## 📸 Features

| Feature | Details |
|---|---|
| 🔬 ML Classification | Detects 8 skin conditions with confidence scores |
| 🤖 AI Interpretation | Gemini Vision generates personalized clinical explanations |
| 🎨 All Skin Tones | Works across Fitzpatrick scale Types I–VI |
| 📊 Risk Levels | Low / Moderate / Higher risk classification |
| 🛡️ Prevention Tips | Personalized by skin tone, age & climate |
| ⚠️ Medical Compliance | Mandatory disclaimers, no diagnosis claims |
| 🖨️ Print Report | Printable PDF-like report |
| 📱 Responsive | Works on desktop, tablet and mobile |

## 🩺 Detectable Conditions

1. Melanoma
2. Basal Cell Carcinoma
3. Squamous Cell Carcinoma
4. Benign Nevus
5. Seborrheic Keratosis
6. Actinic Keratosis
7. Dermatofibroma
8. Vascular Lesion

---

## 🚀 Quick Start

### 1. Run the App (Windows)
```
double-click run.bat
```
or in PowerShell:
```powershell
.\run.bat
```

### 2. Open Browser
```
http://localhost:8000
```

---

## ⚙️ Setup (Manual)

```powershell
# 1. Create virtual environment
python -m venv venv

# 2. Install dependencies
.\venv\Scripts\pip install pillow --pre
.\venv\Scripts\pip install fastapi uvicorn python-multipart google-generativeai python-dotenv httpx

# 3. Start server
.\venv\Scripts\python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## 🤖 Gemini API Setup (Optional but Recommended)

Without a Gemini API key, the app runs in **Demo Mode** (built-in fallback analysis).

With a Gemini API key, you get **full AI-powered clinical interpretation**.

1. Get a free API key at: https://aistudio.google.com/app/apikey
2. Edit `.env` file:
   ```
   GEMINI_API_KEY=your_actual_api_key_here
   ```
3. Restart the server

---

## 📁 Project Structure

```
skin-cancer-app/
├── main.py              ← FastAPI backend (ML + Gemini integration)
├── requirements.txt     ← Python dependencies
├── .env                 ← API keys (don't commit!)
├── run.bat              ← Windows quick-start script
└── static/
    ├── index.html       ← Main UI
    ├── style.css        ← Premium dark-mode design
    └── app.js           ← Frontend logic
```

---

## 🔒 Safety & Compliance

- ✅ Never claims certainty ("you have cancer")
- ✅ Always includes medical disclaimer
- ✅ Encourages dermatologist consultation
- ✅ No treatment recommendations
- ✅ No personal data stored
- ✅ Image processed in-memory only

---

## ⚠️ Important Disclaimer

> **This application is a screening tool only. It does NOT provide medical diagnosis.  
> Always consult a certified dermatologist for professional evaluation.**
