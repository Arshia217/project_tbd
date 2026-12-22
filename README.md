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
├── main.py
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

### Prerequisites

- **Python**: Python 3.10–3.13 (Python 3.11 or 3.12 is easiest on Windows for `dlib`; this repo currently uses Python 3.13 with `uv`).
- **C++ build tools & CMake** (required to compile `dlib` when no prebuilt wheel exists):
  - **macOS**: `xcode-select --install` and `brew install cmake`
  - **Windows**: Visual Studio Build Tools ("Desktop development with C++") and `cmake` on `PATH`
- **uv**: install `uv` and ensure `uv --version` works in your terminal.
- **MySQL Server**: running locally (default port `3306`) and accessible with credentials in `.env`.
  - **macOS**: if installed via the official DMG, add `/usr/local/mysql/bin` to your `PATH` or start it from System Settings → MySQL. If using Homebrew: `brew services start mysql`.
  - **Windows**: start the MySQL service from Services (`services.msc`).
- **MongoDB Server**: running locally (default `mongodb://127.0.0.1:27017`) or a reachable MongoDB Atlas URI.
  - **macOS (Homebrew)**: `brew tap mongodb/brew && brew install mongodb-community && brew services start mongodb-community`
  - **Windows**: install MongoDB Community Server and ensure the MongoDB Windows service is running.
- **Webcam**: required for biometric login in the browser (use `http://localhost:8000` or `http://127.0.0.1:8000`, or HTTPS for remote hosts).

### 1. Create `.env`

Copy `.env.example` to `.env` and fill in your credentials:

- **macOS / Linux:**
  ```bash
  cp .env.example .env
  ```
- **Windows (PowerShell):**
  ```powershell
  Copy-Item .env.example .env
  ```

Variables in `.env`:

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DB=game_db

MONGO_URI=mongodb://127.0.0.1:27017
MONGO_DB=game_assets
```

---

### 2. Install dependencies

**Recommended (`uv` — single cross-platform environment):**

```bash
uv sync
```

Note: `pyproject.toml` and `requirements.txt` both pin `setuptools==70.3.0` because `face_recognition_models` depends on `pkg_resources`, which was removed in newer `setuptools` (`>=82`). Do **not** use a separate ad-hoc `fr_env` virtualenv.

**Alternative (`pip`):**

```bash
pip install -r requirements.txt
```

---

### 3. Initialize database + scrape data

From repo root:

```bash
uv run python scraper/pipeline.py
```

This will:
- create the MySQL database (if missing) and tables (`users`, `match_history`)
- insert users who have a discoverable profile image
- store profile images in MongoDB (`game_assets.profile_images`)

Optional check to verify MongoDB images can be face-encoded:

```bash
uv run python check_cache.py
```

---

## Run the Server

From repo root (works on **macOS, Linux, and Windows**):

```bash
uv run python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

If port `8000` is already in use:

- **macOS / Linux:**
  ```bash
  lsof -ti :8000 | xargs kill -9
  ```
- **Windows (PowerShell):**
  ```powershell
  Get-NetTCPConnection -LocalPort 8000 | Select-Object -ExpandProperty OwningProcess | Sort-Object -Unique | ForEach-Object { Stop-Process -Id $_ -Force }
  ```

Health check endpoint:

- `http://127.0.0.1:8000/api/health` (reports MySQL, MongoDB, and face encoding cache status)

---

## Open App

- `http://127.0.0.1:8000/login.html`
- `http://127.0.0.1:8000/dashboard.html`
- `http://127.0.0.1:8000/leaderboard.html`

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
- MongoDB connection errors → ensure MongoDB is running and `MONGO_URI` is correct
- Login always fails → empty encoding cache
- No users → scraper didn’t run
- `face_recognition_models` / `pkg_resources` errors → run `uv sync` (this repo pins `setuptools==70.3.0`)



FOR PERSONAL USE:
What the project “looks like” (what you should open)
You have these UI pages in frontend/:

Login: http://127.0.0.1:8000/login.html
Dashboard / Lobby + Game: http://127.0.0.1:8000/dashboard.html
Leaderboard: http://127.0.0.1:8000/leaderboard.html
How to check it yourself (quick manual test)
1) Start the server
From repo root:

uv sync
uv run python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
You should see “Uvicorn running on http://127.0.0.1:8000”.

2) Verify the server is serving the UI
Open in your browser:

http://127.0.0.1:8000/login.html (should load the webcam login UI)
3) Login flow (biometric)
Click whatever button starts webcam capture on login.html.
When you submit, it calls POST /api/login.
On first login attempt, the server builds the face encodings cache lazily (so the server starts fast). That first login may take a bit longer.
4) Lobby + WebSockets
After login, open:

http://127.0.0.1:8000/dashboard.html
What “working” looks like:

You should see a live list/grid of online users.
Opening dashboard in two different browsers (or normal + incognito) with two different users lets you test:
Challenge → accept/decline
Game starts in an isolated “room”
Tic-tac-toe moves only work on your turn (server rejects cheating)
Closing one browser mid-game triggers forfeit handling
5) Leaderboard
Open:

http://127.0.0.1:8000/leaderboard.html It should show users sorted by Elo, and update after matches.
Two very quick “is the backend alive?” checks (optional)
In PowerShell:

Invoke-WebRequest http://127.0.0.1:8000/login.html | Select-Object -ExpandProperty StatusCode
Should output 200.

If you tell me what happens when you open login.html (loads? webcam permission? any console error?), I’ll guide the next exact fix fast.



Quick reminder (so you don’t get stuck later)
Run: uv run python -m uvicorn main:app --reload
Pages: http://127.0.0.1:8000/login.html, /dashboard.html, /leaderboard.html
First login may take longer because the face encodings cache warms up on the first /api/login.
If anything looks off in the UI (webcam permissions, lobby not updating, etc.), paste the browser console error or server log line and I’ll pinpoint it fast.

## Prompts-
1. For overall reviewing and understanding- https://chatgpt.com/c/69e47f23-2974-83e8-b06b-378ac5a90436
2. For implementing Phase-4 of the Project- https://chatgpt.com/c/69de32c0-f1d8-83e8-af63-9dcd7d16ded9
3. General Debugging and Code Checking- https://claude.ai/chat/10251015-81b8-4743-bcb8-ffa87b8e49a4
4. Overall Checking, testing and implementing the code- https://claude.ai/chat/47ac313a-c2ba-4cb3-8fae-1d2673e702fa
5. https://chatgpt.com/share/69e68ca8-a358-8321-a660-0780498378ac
