import csv
import requests
import os
import sys

#absolute path to project
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

#add the proj root to python
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from database_sql import insertuser, initdb
from database_mongodb import upsertimage

TIMEOUT = 6.7 #move on after a certain time

def fetchimage(url):
    #try to download the image from the given URL
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    try:
        response = requests.get(url, headers=headers, timeout=TIMEOUT)

        if response.status_code == 200:
            content_type = response.headers.get('Content-Type', '')
            if content_type.startswith('image/'):
                return response.content  #image bytes!
            else:
                print(f"warning! expected image but got '{content_type}' for {url}")
                return None

        #the image just wasnt found lmao
        print(f"warning! {response.status_code} for {url}")
        return None

    except requests.exceptions.Timeout: #took too long
        print(f"times up for {url}")
        return "TIMEOUT"

    except requests.exceptions.ConnectionError as e:
        print(f"connection error for {url}")
        return "CONNECTION_ERROR"

    except requests.exceptions.RequestException as e: #network issues
        print(f"error, request failed for {url}: {e}")
        return None


def findimg(base_url):
    # list of common places where profile pics might exist
    possible_paths = [
        "/images/pfp.jpg",
        "/images/pfp.png",
        "/images/pfp.jpeg",
        "/image/pfp.jpg",
        "/image/pfp.png",
        "/image/pfp.jpeg",
        "/pfp.jpg",
        "/pfp.png",
        "/pfp.jpeg",
    ]

    for path in possible_paths:
        imageurl = base_url + path
        print(f"trying {imageurl}")

        imagedata = fetchimage(imageurl)

        if imagedata == "CONNECTION_ERROR":
            print(f"Host seems unreachable, skipping remaining paths for {base_url}")
            break

        if imagedata and imagedata != "TIMEOUT":
            print(f"woah found! {imageurl}")
            return imagedata

    # nothing worked
    return None


def process(uid, name, base_url):
    # strip trailing slashes so we don't produce double slashes like //images/pfp.jpg
    base_url = base_url.rstrip("/")
    #add https if missing
    if not base_url.startswith("http://") and not base_url.startswith("https://"):
        base_url = "https://" + base_url

    print(f"\nprocessing {uid}...") #probably will be for a very long time

    #try multiple possible locations
    imagedata = findimg(base_url)
    
    # only insert user metadata and store image on success
    if imagedata:
        insertuser(uid, name)
        upsertimage(uid, imagedata)
        print(f"[SUCCESS] User {uid} added with profile image")
    else:
        print(f"[INFO] No profile image found for {uid}, skipping user insertion")


def runpipe():
    initdb()

    # CSV path
    csv_path = os.path.join(ROOT_DIR, "batch_data.csv")

    with open(csv_path, newline='', encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                process(
                    row["uid"].strip(),
                    row["name"].strip(),
                    row["website_url"].strip()
                )
            except Exception as e:
                # don’t crash entire pipeline if one row fails
                print(f"[CRITICAL] Skipping {row.get('uid', 'unknown')}: {e}")
                continue


if __name__ == "__main__":
    runpipe()