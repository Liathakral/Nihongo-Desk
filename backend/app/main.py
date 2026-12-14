from app.core.logging_config import setup_logging

# Configure logging before importing application modules.
setup_logging()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.request_logging import RequestLoggingMiddleware
from app.models.users import Base
from app.routers.AI_tutor import router as AI_router
from app.routers.auth import router as auth_router
from app.routers.daily_target import router as Daily_target
from app.routers.insights import router as insights_router
from app.routers.next_action import router as next_action_router
from app.routers.performance import router as performance_router
from app.routers.plan_stream import router as stream_router
from app.routers.sessions import router as study_session_router
from app.routers.study_profile import router as study_profile
from app.routers.timeline import router as timeline_router

app = FastAPI(title="Nihongo Desk")

app.add_middleware(RequestLoggingMiddleware)

origins = [
    "http://127.0.0.1:5173",
    # "https://nihongo-desk.vercel.app",
    # "https://nihongo-desk-production.up.railway.app",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID"],
)

app.include_router(stream_router, tags=["stream"])
app.include_router(study_profile, prefix="/study-profile", tags=["study profile"])
app.include_router(Daily_target, prefix="/daily-plan", tags=["AI planner"])
app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(AI_router, prefix="/AI", tags=["AI Tutor"])
app.include_router(study_session_router, tags=["study_sessions"])
app.include_router(performance_router, tags=["performance"])
app.include_router(timeline_router, tags=["timeline"])
app.include_router(insights_router, tags=["insights"])
app.include_router(next_action_router, tags=["next_actions"])
