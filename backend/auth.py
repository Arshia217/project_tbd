from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel
import sys
import os

# Add root project path to import utilities and DB configurations
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from database_mongodb import get_all_profile_images
from database_sql import check_user_exists, set_user_online
from backend.session import create_session
from utils.facial_recognition_module import find_closest_match

router = APIRouter()

class LoginRequest(BaseModel):
    image_data: str  # Base64 string

@router.post("/login")
def login(request: LoginRequest, response: Response):
    """
    Handles webcam login requests. Fetches profile images, compares the current feed, 
    and issues a secure session token on success.
    """
    dbimages = get_all_profile_images()
    
    # Process login attempts through the black-box
    logindata = request.image_data
    
    # Extract just the base64 part if it contains a data URI prefix
    if "," in logindata:
        logindata = logindata.split(",", 1)[1]
        
    matchedid = find_closest_match(logindata, dbimages)
    
    if not matchedid:
        raise HTTPException(status_code=401, detail="Authentication failed. No match found.")
        
    # Cross-reference with MySQL to confirm user exists and is active
    if not check_user_exists(matchedid):
        raise HTTPException(status_code=401, detail="User verified but not found in relational database.")
        
    # Establish local secure session
    sessiontoken = create_session(matchedid)
    
    # Update relational tracking stats
    set_user_online(matchedid)
    
    # Set the session token in an HTTP-only cookie to prevent XSS exfiltration
    response.set_cookie(
        key="sessiontoken",
        value=sessiontoken,
        httponly=True,
        max_age=86400, # 1 day duration
        samesite="lax"
    )
    
    return {"message": "Login successful", "uid": matchedid}
