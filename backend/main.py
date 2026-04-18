from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

# Database and Utilities for initial cache
from database_mongodb import get_all_profile_images
from utils.facial_recognition_module import build_encodings_cache

# Build initial encodings cache ONCE at startup
db_images = get_all_profile_images()
ENCODINGS_CACHE = build_encodings_cache(db_images)

from backend.auth import router as auth_router
from backend.game_ws import router as ws_router #p3

app = FastAPI(title="Biometric Authentication Gateway")
app.state.ENCODINGS_CACHE = ENCODINGS_CACHE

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

# Mount static frontend
# Note: Since the static dir is mounted at /, "index.html" is automatically served if present.
# In this case we have login.html in frontend. We'll map / -> login.html via redirect or default.

from fastapi.responses import RedirectResponse
#modified code for Path_4
from database_sql import getleaderboard
# from backend.game_state_res.disconnect import disconnect_case
# from backend.game_state_res.game_manager import conclude

@app.get("/")
def default_route():
    return RedirectResponse(url="/login.html")

#added
@app.get("/leaderboard")
def leaderboard():
    return getleaderboard()

app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")