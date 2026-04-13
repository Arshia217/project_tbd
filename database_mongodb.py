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

def upsertimage(uid, image_bytes):
    collection.update_one(
        {"uid": uid},
        {
            "$set": {
                "image": Binary(image_bytes)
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
    db_images_dict = {}
    for doc in cursor:
        uid = doc.get("uid")
        image_bin = doc.get("image")
        if uid and image_bin:
            db_images_dict[uid] = image_bin
    return db_images_dict