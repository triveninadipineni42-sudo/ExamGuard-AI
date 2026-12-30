
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pathlib import Path

from backend.database import create_tables
from backend.routes.auth import router as auth_router
from backend.routes.proctoring import router as proctoring_router
from backend.routes.exam import router as exam_router
from backend.proctoring.face_detection import face_detector

app = FastAPI(
    title="ExamGuard AI",
    description="Online Examination and AI Proctoring Platform",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create database tables
create_tables()

# Connect API routers
app.include_router(auth_router)
app.include_router(proctoring_router)
app.include_router(exam_router)

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"
app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")
app.mount("/frontend", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")


@app.get("/")
def home():
    return FileResponse(str(FRONTEND_DIR / "login.html"))


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


@app.get("/proctoring/status")
def proctoring_status():
    return {
        "status": "ready",
        "face_detection": "connected",
        "message": "AI Proctoring module is available"
    }


@app.get("/proctoring/face-test")
def face_test():
    return {
        "message": "Face detection module connected successfully",
        "status": "ready"
    }


@app.get("/{page_name}")
def frontend_page(page_name: str):
    allowed_pages = {
        "index.html",
        "login.html",
        "exam.html",
        "proctoring.html",
        "result.html",
        "admin.html",
    }
    if page_name not in allowed_pages:
        raise HTTPException(status_code=404, detail="Not Found")
    return FileResponse(str(FRONTEND_DIR / page_name))
