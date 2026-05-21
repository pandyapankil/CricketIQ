"""
CricketIQ — FastAPI backend.
Serves the API + static frontend in production.
"""
import os
import uuid
from pathlib import Path
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

# Load .env from project root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from gemini_agent import CricketIQAgent  # noqa: E402

# ── Lifespan ──────────────────────────────────────────────────────────
agent: CricketIQAgent | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global agent
    agent = CricketIQAgent()
    print("✅ CricketIQ agent initialized")
    yield
    print("🛑 Shutting down CricketIQ")


# ── App ───────────────────────────────────────────────────────────────
app = FastAPI(
    title="CricketIQ",
    description="AI-Powered IPL Analytics Agent",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Models ────────────────────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    response: str
    session_id: str


# ── API Routes ────────────────────────────────────────────────────────
@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "CricketIQ", "version": "1.0.0"}


@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    if not agent:
        raise HTTPException(status_code=503, detail="Agent not initialized")
    session_id = req.session_id or str(uuid.uuid4())
    try:
        response_text = await agent.query(session_id, req.message)
        return ChatResponse(response=response_text, session_id=session_id)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/chat/reset")
async def reset_chat(session_id: str | None = None):
    if agent and session_id:
        agent.clear_session(session_id)
    return {"status": "reset", "session_id": session_id}


@app.get("/api/data/standings")
async def standings():
    from gemini_agent import IPL_DATA
    return {"standings": IPL_DATA["standings"], "season": IPL_DATA["season"]}


@app.get("/api/data/season-stats")
async def season_stats():
    from gemini_agent import IPL_DATA
    return IPL_DATA["season_stats"]


# ── Serve frontend (production) ──────────────────────────────────────
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/assets", StaticFiles(directory=STATIC_DIR / "assets"), name="assets")

    @app.get("/{full_path:path}")
    async def serve_spa(full_path: str):
        file_path = STATIC_DIR / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(STATIC_DIR / "index.html")


# ── Run ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
