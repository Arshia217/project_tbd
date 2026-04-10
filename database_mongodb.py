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

def upsert_image(uid, image_bytes):
    collection.update_one(
        {"uid": uid},
        {
            "$set": {
                "image": Binary(image_bytes)
            }
        },
        upsert=True
    )
