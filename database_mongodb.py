from pymongo import MongoClient
from bson.binary import Binary
import os
from dotenv import load_dotenv

# Load env from repo root / current working directory.
# (Using a file-relative `.env` breaks when this module is imported from elsewhere.)
load_dotenv()

MONGO_URI = os.getenv("MONGO_URI")

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000, connectTimeoutMS=2000)
# Keep timeouts short so:
# - server startup isn't blocked if MongoDB is down
# - login attempts fail fast with an empty cache rather than hanging

db = client["game_assets"]
collection = db["profile_images"]

def upsertimage(uid, imagebytes):
    # Store as BSON Binary so MongoDB holds the asset and MySQL stays metadata-only (polyglot).
    collection.update_one(
        {"uid": uid},
        {
            "$set": {
                "image": Binary(imagebytes)
            }
        },
        upsert=True
    )

def get_all_profile_images():
    """
    Fetches all stored profile images from MongoDB into memory.
    Returns a dictionary mapping {uid: image_bytes}.
    """
    try:
        cursor = collection.find({}, {"uid": 1, "image": 1, "_id": 0})
        dbimages = {}
        for doc in cursor:
            uid = doc.get("uid")
            imagebin = doc.get("image")
            if uid and imagebin:
                dbimages[uid] = imagebin
        return dbimages
    except Exception as e:
        print(f"MongoDB error in get_all_profile_images: {e}")
        # Fail closed (empty image db) but allow the server to start.
        return {}