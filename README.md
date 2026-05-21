# CricketIQ 🏏

**AI-Powered IPL 2026 Analytics Agent** — Built with Gemini 2.5 Flash + Google Cloud Vertex AI

## What it does

CricketIQ is an intelligent cricket analytics agent that uses **Gemini's function calling** to provide data-driven IPL insights. Ask it anything — player comparisons, team analysis, season records — and it autonomously fetches data, reasons over it, and delivers rich formatted analysis.

### Key Features

- 🤖 **Agentic AI** — Gemini autonomously decides which tools to call (7 function-calling tools)
- 📊 **Rich Analysis** — Goes beyond raw stats with context, trends, and verdicts
- ⚡ **Gemini 2.5 Flash** — Latest model via Vertex AI for fast, high-quality responses
- 🎨 **Premium UI** — Dark theme dashboard with live sidebar stats
- ☁️ **Cloud Run Ready** — One-command deployment to Google Cloud

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI | Google Gemini 2.5 Flash (Vertex AI) |
| Backend | Python, FastAPI |
| Frontend | Vite, Vanilla JS, marked.js |
| Auth | Application Default Credentials (ADC) |
| Deploy | Google Cloud Run, Docker |

## Quick Start

```bash
# Backend
cd backend && pip install -r requirements.txt && pip install google-genai
python main.py

# Frontend (separate terminal)
cd frontend && npm install && npm run dev
```

Open http://localhost:5173

## Deploy to Cloud Run

```bash
gcloud run deploy cricketiq \
  --source . \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars GOOGLE_CLOUD_PROJECT=smart-firmament-497016-u4
```

## Architecture

```
User → Vite Frontend → FastAPI → Gemini 2.5 Flash (Vertex AI)
                                      ↓
                              Function Calling
                                      ↓
                          7 Data Tools (IPL 2026 Stats)
```

Built for **Agentic Premier League — GDG Cloud Gandhinagar** 🏆
