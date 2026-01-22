# BugExplain
# 🐞 BugExplain — AI Bug Report Analyzer & Summarizer

BugExplain is an AI-powered tool that analyzes bug reports and generates **engineering-grade structured summaries**.  
It also retrieves similar historical bugs using embeddings + a vector database, and provides **severity**, **confidence**, and **explainable confidence reasoning**.

✅ Built for academic/demo use: transparent, defensive parsing, and reproducible UI behavior.

---

## ✨ Features

### ✅ Core AI Analysis
- Accepts bug reports via **manual entry** or **TXT/PDF upload**
- Retrieves similar bugs using **embeddings + ChromaDB**
- Uses **OpenAI GPT-4.1-mini** to generate a structured response:
  - Problem Summary
  - Observed Behavior
  - Likely Root Cause
  - Suggested Fix
  - Severity Level (Low / Medium / High / Critical)
  - Confidence Score (0–100%)
  - References Used

### ✅ Explainable AI / Transparency
- Confidence score is parsed from model output
- Confidence explanation is **deterministic** (no hallucinated extra AI call)
- Expanded confidence breakdown shows:
  - description clarity score
  - severity weighting
  - knowledge-base match support

### ✅ Frontend UX
- Clean Streamlit UI
- Color-coded severity badge
- Confidence progress bar + colored label
- Copy-to-clipboard button for summaries
- PDF export of analysis (ReportLab)
- Clear/New analysis button to reset input state safely

### ✅ History System
- Secure login + register
- Password hashing with **bcrypt**
- Stores analysis history per user using SQLite:
  - title, body, summary, severity, confidence
  - references JSON + breakdown JSON
- History tools:
  - search + filters
  - replay full analysis
  - re-run analysis
  - export filtered history (CSV / JSON)
  - delete entries / clear all

---

## 🧱 Tech Stack

**Backend**
- FastAPI (Python)
- OpenAI GPT-4.1-mini
- ChromaDB (vector DB)
- Sentence-Transformers embeddings
- Reportlab (PDF)

**Frontend**
- Streamlit
- PyPDF2 (PDF text extraction)
- SQLite (login + history)

---

## 📁 Project Structure

bugexplain/
├── backend/
│ ├── app/
│ │ ├── main.py
│ │ ├── models/
│ │ ├── services/
│ │ ├── db/
│ │ └── utils/
│ ├── tests/
│ │ └── test_api.py
│ └── requirements.txt
│
├── frontend/
│ ├── streamlit_app.py
│ ├── database.py
│ ├── auth.py
│ ├── history.py
│
├── scripts/
│ └── ingest.py
│
├── data/
│ ├── raw/
│ └── processed/
│
├── .env
└── README.md

## 2) Install dependencies
Backend:
pip install -r backend\requirements.txt

Frontend:
pip install streamlit PyPDF2 reportlab bcrypt

## 3) Add environment variables
OPENAI_API_KEY=your_api_key_here

## Activate your virtual environment

From project root (bugexplain/):
Windows (PowerShell)
.\.venv\Scripts\Activate

You should see:
(.venv)

## Start the BACKEND (FastAPI)
Make sure you are in the project root:
cd C:\Users\jorge\bugexplain

Run backend:
uvicorn app.main:app --reload --app-dir backend

Expected output:
Uvicorn running on http://127.0.0.1:8000

## Start the FRONTEND (Streamlit)
Open a new terminal window (keep backend running)

Activate venv again:
.\.venv\Scripts\Activate

Run frontend:
streamlit run frontend/streamlit_app.py

Expected output:
Local URL: http://localhost:8501

## Correct order (IMPORTANT)

1️⃣ Backend first
2️⃣ Frontend second

The frontend depends on the backend API.

## Manual Test Cases (Demo Checklist)


Register/Login user

Run analysis with detailed bug → high confidence

Run analysis with vague bug → low confidence

Upload TXT/PDF → extract + analyze

Clear/New analysis resets form

History persistence after refresh

Search/filter history

Replay details + Re-run analysis

Export history CSV/JSON

PDF export

## Security Notes

Passwords are stored as bcrypt hashes, not plaintext.

Authentication and history are stored locally using SQLite.

No sensitive secrets should be committed to GitHub (use .env).

## Limitations

Confidence score is heuristic-based (deterministic logic + AI output), not statistically calibrated.

LLM responses can vary slightly across runs.

Retrieval quality depends on the size and quality of the historical bug dataset.
RAG-based bug-report summarizer.
