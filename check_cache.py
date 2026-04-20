# Run this standalone to check what's in the cache after building it
from database_mongodb import get_all_profile_images
from utils.facial_recognition_module import build_encodings_cache

images = get_all_profile_images()
print(f"Images in MongoDB: {len(images)}")
cache = build_encodings_cache(images)
print(f"Faces successfully encoded: {len(cache)}")
print(f"UIDs with valid encodings: {list(cache.keys())[:10]}")
