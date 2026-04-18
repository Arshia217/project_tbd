from fastapi import APIRouter, HTTPException, Response, Request
from pydantic import BaseModel
import sys
import os
import base64  # needed to decode image

# Add root project path to import utilities and DB configurations
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from database_sql import check_user_exists, set_user_online
from backend.session import create_session
from utils.facial_recognition_module import find_closest_match

router = APIRouter()

class LoginRequest(BaseModel):
    image_data: str  # Base64 string from frontend


def login_user(image_data: str, encodings_cache: dict, response: Response) -> dict:
    # Step 1: clean incoming base64
    logindata = image_data

    # remove "data:image/jpeg;base64,..." if present
    if "," in logindata:
        logindata = logindata.split(",", 1)[1]

    # Step 2: decode base64 → raw bytes (CRITICAL FIX)
    try:
        logindata = base64.b64decode(logindata)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image data")

    # Step 3: run facial recognition
    matched_id = find_closest_match(logindata, encodings_cache)

    if not matched_id:
        raise HTTPException(status_code=401, detail="Authentication failed. No match found.")

    # Step 4: verify user exists in MySQL
    if not check_user_exists(matched_id):
        raise HTTPException(status_code=401, detail="User verified but not found in database.")

    # Step 5: create session
    session_token = create_session(matched_id)

    # Step 6: update user status
    set_user_online(matched_id)

    # Step 7: set secure cookie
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