import csv
import requests
import os
import sys

# absolute path to project root
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# add project root to Python path (so imports work)
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

# importing our database helper functions
from database_sql import insert_user, init_db
from database_mongodb import upsert_image

TIMEOUT = 5  # don’t let requests hang forever


def fetch_image(url):
    # try to download the image from the given URL
    try:
        response = requests.get(url, timeout=TIMEOUT)

        if response.status_code == 200:
            return response.content  # raw image bytes

        # server responded but image not found (like 404)
        print(f"[WARN] {response.status_code} for {url}")
        return None

    except requests.exceptions.Timeout:
        # request took too long
        print(f"[ERROR] Timeout for {url}")
        return None

    except requests.exceptions.RequestException as e:
        # some other network issue
        print(f"[ERROR] Request failed for {url}: {e}")
        return None


def find_profile_image(base_url):
    # list of common places where profile pics might exist
    possible_paths = [
        "/images/pfp.jpg",
        "/images/pfp.png",
        "/images/pfp.jpeg",
        "/pfp.jpg",
        "/pfp.png",
        "/pfp.jpeg",
    ]

    for path in possible_paths:
        image_url = base_url + path
        print(f"Trying {image_url}")

        image_data = fetch_image(image_url)

        if image_data:
            print(f"[FOUND] Image at {image_url}")
            return image_data

    # nothing worked
    return None


def process_student(uid, name, base_url):
    # prepend https if missing
    if not base_url.startswith("http://") and not base_url.startswith("https://"):
        base_url = "https://" + base_url

    print(f"\nProcessing {uid}...")

    # try multiple possible locations
    image_data = find_profile_image(base_url)

    # always insert user metadata into MySQL
    insert_user(uid, name)

    # only store image if we actually got one
    if image_data:
        upsert_image(uid, image_data)
    else:
        print(f"[INFO] No profile image found for {uid}")


def run_pipeline():
    init_db()

    # CSV path
    csv_path = os.path.join(ROOT_DIR, "batch_data.csv")

    with open(csv_path, newline='', encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                process_student(
                    row["uid"],
                    row["name"],
                    row["website_url"]
                )
            except Exception as e:
                # don’t crash entire pipeline if one row fails
                print(f"[CRITICAL] Skipping {row.get('uid', 'unknown')}: {e}")
                continue


if __name__ == "__main__":
    run_pipeline()