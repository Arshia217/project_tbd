from fastapi import APIRouter, HTTPException, Response, Request
from pydantic import BaseModel
import sys
import os
import base64  # frontend sends a Base64-encoded frame

# This repo is intentionally "flat" (e.g., `database_sql.py` is at repo root, not a package).
# Adding the repo root to `sys.path` keeps imports stable when modules are executed by Uvicorn.
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from database_sql import check_user_exists, set_user_online
from backend.session import create_session
from utils.facial_recognition_module import find_closest_match, build_encodings_cache
from database_mongodb import get_all_profile_images
import threading

_cache_lock = threading.Lock()

router = APIRouter()

class LoginRequest(BaseModel):
    image_data: str  # Base64 string from frontend


def login_user(image_data: str, encodings_cache: dict, response: Response) -> dict:
    # Accept either a raw Base64 string or a data-URL like:
    #   data:image/jpeg;base64,<...>
    logindata = image_data

    # remove "data:image/jpeg;base64,..." if present
    if "," in logindata:
        logindata = logindata.split(",", 1)[1]

    # The black-box matcher accepts bytes or Base64, but decoding here guarantees consistent input
    # (and avoids double-encoding issues if the frontend format changes).
    try:
        logindata = base64.b64decode(logindata)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image data")

    # Phase 2 requirement says "fetch all images and pass to the recognition module".
    # Building encodings for all users can be expensive, so we do it lazily:
    # - server starts fast
    # - first login pays the warm-up cost
    # A lock prevents multiple simultaneous logins from rebuilding the cache.
    if not encodings_cache:
        with _cache_lock:
            # Double-check after acquiring lock
            if not encodings_cache:
                db_images = get_all_profile_images()
                if not db_images:
                    raise HTTPException(
                        status_code=503,
                        detail="No profile images available. Check MongoDB connection and run scraper/pipeline.py.",
                    )
                encodings_cache.update(build_encodings_cache(db_images))
                if not encodings_cache:
                    raise HTTPException(
                        status_code=503,
                        detail="No valid face encodings could be built from MongoDB images.",
                    )

    # Step 4: run facial recognition
    matched_id = find_closest_match(logindata, encodings_cache)

    if not matched_id:
        raise HTTPException(status_code=401, detail="Authentication failed. No matching face found.")

    # Step 5: verify user exists in MySQL
    try:
        user_exists = check_user_exists(matched_id)
    except Exception as e:
        print(f"MySQL error during login user check: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable. Check MySQL connection and .env.")

    if not user_exists:
        raise HTTPException(status_code=401, detail="User verified but not found in MySQL database.")

    # Step 6: create session
    session_token = create_session(matched_id)

    # Step 7: update user status
    try:
        set_user_online(matched_id)
    except Exception as e:
        print(f"MySQL error setting user online: {e}")
        raise HTTPException(status_code=503, detail="Database unavailable while updating online status.")

    # Step 8: set secure cookie
    response.set_cookie(
        key="sessiontoken",
        value=session_token,
        httponly=True,
        max_age=86400,  # 1 day
        samesite="lax",
        secure=False  # set True later if using HTTPS
    )

    return {"message": "Login successful", "uid": matched_id}

# p3 - dashboard needs to know its own uid on page load so it can filter itself out of the lobby and track turns in the game
@router.get("/me")
def me(request: Request):
    from backend.session import get_session_uid
    # read the session cookie set during login
    token = request.cookies.get("sessiontoken")
    # look up uid from in-memory session store
    uid = get_session_uid(token) if token else None
    if not uid:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return {"uid": uid}


@router.post("/login")
def login(request: Request, payload: LoginRequest, response: Response):
    """
    Handles webcam login requests using cached encodings.
    """
    cache = request.app.state.ENCODINGS_CACHE
    return login_user(payload.image_data, cache, response)