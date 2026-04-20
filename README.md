# Identity-Verified Multiplayer Arena

A full-stack Tic-Tac-Toe platform with biometric login using facial recognition.

---

## Tech Stack

Backend: FastAPI  
Realtime: WebSockets  
Databases:  
- MySQL → users, stats, match history  
- MongoDB → profile images (binary)  

Face Recognition: face-recognition library  

---

## Project Structure

project-root/
│
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── session.py
│   └── game_state_res/
│
├── scraper/
│   └── pipeline.py
│
├── utils/
│   └── facial_recognition_module.py
│
├── frontend/
│   ├── login.html
│   ├── leaderboard.html
│   ├── styles.css
│   └── js files
│
├── database_sql.py
├── database_mongodb.py
├── batch_data.csv
├── .env
└── requirements.txt

---

## Database Design

### MySQL → users

- uid (PK)
- name
- elo_rating
- is_online
- games_played / won / lost
- status (offline / online / in_game)

### MySQL → match_history

Stores past matches and stats snapshot.

### MongoDB

Database: game_assets  
Collection: profile_images  

Format:
{ uid: string, image: binary }

---

## Setup

### 1. Create `.env`

MYSQL_HOST=localhost  
MYSQL_USER=root  
MYSQL_PASSWORD=your_password  
MYSQL_DB=game_db  

MONGO_URI=mongodb://localhost:27017  

---

### 2. Install dependencies

pip:
pip install fastapi uvicorn pymongo mysql-connector-python python-dotenv requests pillow numpy face-recognition opencv-python

OR uv:
uv add fastapi uvicorn pymongo mysql-connector-python python-dotenv requests pillow numpy face-recognition opencv-python

---

### 3. Initialize database + scrape data

python scraper/pipeline.py

This will:
- create MySQL tables
- insert users
- fetch images
- store images in MongoDB

---

## Run the Server

uvicorn backend.main:app --reload

---

## Open App

http://127.0.0.1:8000/login.html

---

## How Login Works

1. Webcam captures face
2. Sent to backend
3. Compared with MongoDB images
4. If match:
   - session created
   - MySQL updated

---

## Assumptions

- Profile images exist on student websites
- Face match threshold ≤ 0.7
- Sessions stored in memory
- Users without images cannot log in

---

## Common Issues

- MySQL access denied → wrong credentials
- MongoDB error → install dnspython
- Login always fails → empty encoding cache
- No users → scraper didn’t run
