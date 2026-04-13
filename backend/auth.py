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
    # Fetch all stored profile images from MongoDB
    db_images_dict = get_all_profile_images()
    
    # Process login attempts through the black-box
    login_image_data = request.image_data
    
    # Extract just the base64 part if it contains a data URI prefix
    if "," in login_image_data:
        login_image_data = login_image_data.split(",", 1)[1]
        
    matched_uid = find_closest_match(login_image_data, db_images_dict)
    
    if not matched_uid:
        raise HTTPException(status_code=401, detail="Authentication failed. No match found.")
        
    # Cross-reference with MySQL
    if not check_user_exists(matched_uid):
        # User might have image in Mongo but no entry in SQL
        raise HTTPException(status_code=401, detail="User verified but not found in relational database.")
        
    # Establish session
    token = create_session(matched_uid)
    
    # Mark online
    set_user_online(matched_uid)
    
    # Set the session token in an HTTP-only cookie
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        max_age=86400, # 1 day
        samesite="lax"
    )
    
    return {"message": "Login successful", "uid": matched_uid}
