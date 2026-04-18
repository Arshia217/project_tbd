from pymongo import MongoClient
from bson.binary import Binary
import os
from dotenv import load_dotenv

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH)

MONGO_URI = os.getenv("MONGO_URI")

client = MongoClient(MONGO_URI)

db = client["game_assets"]
collection = db["profile_images"]

def upsertimage(uid, imagebytes):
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
    cursor = collection.find({}, {"uid": 1, "image": 1, "_id": 0})
    dbimages = {}
    for doc in cursor:
        uid = doc.get("uid")
        imagebin = doc.get("image")
        if uid and imagebin:
            dbimages[uid] = bytes(imagebin)
    return dbimages