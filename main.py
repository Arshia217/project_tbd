from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from backend.auth import router as auth_router
from backend.game_ws import router as ws_router
from database_sql import getleaderboard, reset_all_users_offline, check_db_health
from database_mongodb import check_mongo_health

ROOT_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = ROOT_DIR / "frontend"

@asynccontextmanager
async def lifespan(app):
    # `ENCODINGS_CACHE` is shared application state.
    # We intentionally DON'T build encodings here because:
    # - it may require MongoDB connectivity
    # - it can take noticeable time (face encoding is CPU-heavy)
    # Instead, the first `/api/login` call warms the cache.
    app.state.ENCODINGS_CACHE = {}
    try:
        # Clear stale online flags from any previous server session/crash.
        reset_all_users_offline()
    except Exception as e:
        print(f"[WARNING] Could not reset online flags in MySQL on startup: {e}")
    yield

app = FastAPI(title="Biometric Authentication Gateway", lifespan=lifespan)

# Allow CORS if needed
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
app.include_router(auth_router, prefix="/api")
app.include_router(ws_router) #p3


@app.get("/")
def default_route():
    return RedirectResponse(url="/login.html")


@app.get("/api/health")
def health():
    try:
        mysql_ok, mysql_detail = check_db_health()
    except Exception as e:
        mysql_ok, mysql_detail = False, str(e)
    mongo_ok, mongo_detail = check_mongo_health()
    return {
        "status": "ok" if (mysql_ok and mongo_ok) else "degraded",
        "mysql": {"ok": mysql_ok, "detail": mysql_detail},
        "mongodb": {"ok": mongo_ok, "detail": mongo_detail},
        "encodings_cached": len(app.state.ENCODINGS_CACHE),
    }


@app.get("/leaderboard")
def leaderboard():
    try:
        return getleaderboard()
    except Exception as e:
        print(f"MySQL error in /leaderboard: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable. Check MySQL connection and .env.")


app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")