import os
from pathlib import Path
from pymongo import MongoClient
from bson.binary import Binary
from dotenv import load_dotenv

# Always load `.env` from repo root regardless of current working directory.
ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")

MONGO_URI = os.getenv("MONGO_URI") or "mongodb://127.0.0.1:27017"
MONGO_DB = os.getenv("MONGO_DB") or "game_assets"

client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000, connectTimeoutMS=2000)
# Keep timeouts short so:
# - server startup isn't blocked if MongoDB is down
# - login attempts fail fast with an empty cache rather than hanging

db = client[MONGO_DB]
collection = db["profile_images"]


def check_mongo_health():
    try:
        client.admin.command("ping")
        count = collection.count_documents({})
        return True, f"ok ({count} images)"
    except Exception as e:
        return False, str(e)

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

# def get_all_profile_images():
#     """
#     Fetches all stored profile images from MongoDB into memory.
#     Returns a dictionary mapping {uid: image_bytes}.
#     """
#     try:
#         cursor = collection.find({}, {"uid": 1, "image": 1, "_id": 0})
#         dbimages = {}
#         for doc in cursor:
#             uid = doc.get("uid")
#             imagebin = doc.get("image")
#             if uid and imagebin:
#                 # dbimages[uid] = bytes(imagebin)
#                 if isinstance(imagebin, (bytes, bytearray)):
#                     img_bytes = bytes(imagebin)
#                 else:
#                     continue
#         return dbimages
#     except Exception as e:
#         print(f"MongoDB error in get_all_profile_images: {e}")
#         # Fail closed (empty image db) but allow the server to start.
#         return {}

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
            if uid and isinstance(imagebin, (bytes, bytearray, Binary)):
                dbimages[uid] = bytes(imagebin)
        return dbimages
    except Exception as e:
        print(f"MongoDB error in get_all_profile_images: {e}")
        # Fail closed (empty image db) but allow the server to start.
        return {}