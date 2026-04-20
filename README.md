[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/rd3t__9M)
# Introduction to Software Systems S26 
## Course Project: Identity-Verified Multiplayer Arena

Hey there! Welcome to my course project for Introduction to Software Systems S26. This project is a full-stack, real-time multiplayer Tic-Tac-Toe arena with a cool twist: it uses biometric facial recognition to log in!

I really enjoyed building this. It brings together data scraping, polyglot database persistence (tying together MySQL and MongoDB), real-time game state management with WebSockets, and an Elo-based ranking system. Below is a deep dive into how I built it, the logic behind my structural choices, and how you can run it yourself.

---

## The Logic Behind My Choices

When building this, I faced a few architectural design decisions. Here's a bit of insight into my thought process and why I went the routes I did:

### Why I chose this specific stack / approach:
I needed an architecture that could juggle standard CRUD operations with live, high-frequency gameplay data. I opted for **WebSockets** because I wanted the Tic-Tac-Toe game and the live lobby to feel snappy and genuinely "real-time" — polling a REST API every second just wouldn't give that true multiplayer arena feel. 

### Why Polyglot Persistence (MySQL + MongoDB)?
I split the database duties because different data needs different environments:
*   **MySQL**: Perfect for structured data, tracking stats, updating the leaderboards, and mapping relationships (like a match history record pointing to two different user IDs).
*   **MongoDB**: An obvious choice for storing the scraped profile pictures as raw binary data. Relational databases get incredibly bogged down if you dump thousands of raw images into them in a simple grid, so Mongo handles that heavy lifting for the facial recognition pipeline effortlessly.

---

## Database Schemas & Logic

Here are the exact schemas I designed. 

### 1. MySQL: The Relational Backbone

**Why I added extra SQL columns:**
The original spec had a basic set of minimum requirements for the schemas, but I realized that to make a genuinely good arena platform, we need more in-depth stats! I went ahead and added extra columns like `games_played`, `games_won`, `games_lost`, `games_drawn`, `last_login`, and a `status` enum (`offline`, `online`, `in_game`). 

This extra data makes the live lobby and leaderboard way more dynamic. Players can see exactly who is available to play, who is currently stuck in a match, and can dive deeper into their own historical performance.

**`users` table schema:**
```sql
CREATE TABLE IF NOT EXISTS users (
    uid VARCHAR(50) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    elo_rating INT DEFAULT 1200,
    is_online BOOLEAN DEFAULT FALSE,
    games_played INT DEFAULT 0,
    games_won INT DEFAULT 0,
    games_lost INT DEFAULT 0,
    games_drawn INT DEFAULT 0,
    last_login TIMESTAMP NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    status ENUM('offline', 'online', 'in_game') DEFAULT 'offline'
);
```

**`match_history` table schema:**
```sql
CREATE TABLE IF NOT EXISTS match_history (
    id INT AUTO_INCREMENT PRIMARY KEY,
    player1_uid VARCHAR(50),
    player2_uid VARCHAR(50),
    winner_uid VARCHAR(50),
    result VARCHAR(20),
    player1_games_played INT DEFAULT 0,
    player1_games_won INT DEFAULT 0,
    player1_games_lost INT DEFAULT 0,
    player2_games_played INT DEFAULT 0,
    player2_games_won INT DEFAULT 0,
    player2_games_lost INT DEFAULT 0,
    played_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (player1_uid) REFERENCES users(uid),
    FOREIGN KEY (player2_uid) REFERENCES users(uid),
    FOREIGN KEY (winner_uid) REFERENCES users(uid)
);
```

### 2. MongoDB: The Asset Store

*   **Database:** `game_assets`
*   **Collection:** `profile_images`
*   **Document format:** `{ uid: <string>, image: <BSON Binary> }`

---

## Init Instructions

To get the databases properly initialized and populated, you don't need to manually run the SQL creations. I've automated it so the setup is seamless!

1.  **Configure Environment Details:** Create a `.env` file in the root directory. It should look like this:
    ```env
    MYSQL_HOST=localhost
    MYSQL_USER=your_mysql_user
    MYSQL_PASSWORD=your_mysql_password
    MYSQL_DB=your_database_name
    MONGO_URI=mongodb://localhost:27017
    ```

2.  **Run the Scraper/Initializer:** This script will create the MySQL tables automatically via `initdb()`, parse `batch_data.csv`, scrape all the images, and populate both MySQL and MongoDB in one go.
    ```bash
    # Exact command to initialize the schemas and databases:
    python scraper/scraper.py
    ```

*(I designed the initialization process this way so no one can try logging in before the initial student cohort is fully populated!)*

---

## Exact Commands to Start the Server

1.  **Install the dependencies:**
    ```bash
    pip install fastapi uvicorn pymongo mysql-connector-python python-dotenv websockets python-multipart requests Pillow numpy face-recognition
    ```

2.  **Start the web server:**
    ```bash
    uvicorn main:app --reload --port 8000
    ```

3.  **Boot up the frontend:**
    Just open the application in your browser: [http://127.0.0.1:8000/login.html](http://127.0.0.1:8000/login.html)

---

## Assumptions Made

While developing this, I had to make a few logical assumptions to keep the implementation clean and aligned with the requirements:

1.  **Profile Image Scraping:** I assumed each student's profile image is primarily accessible at `<website_url>/images/pfp.jpg`. If it throws a 404, my scraper tries common fallback paths (`.png`, `.jpeg`). 
2.  **Incomplete Profiles:** If a student's profile image cannot be fetched at all (meaning no valid biometric image), my logic skips inserting them into MySQL completely. If there's no face to authenticate against, they can't log in anyway!
3.  **Facial Recognition Tolerance:** The spec stated we need a confidence threshold of `0.7` for the facial recognition. I strictly reject any euclidian distance value above this.
4.  **Elo K-Factor:** I implemented the Elo calculations utilizing a K-factor of `32`, as specified. This effectively caps the maximal point changes per match.
5.  **Session Volatility:** Session tokens are stored in-memory (in the backend Python state) and disappear on a server restart. This means all active users are effectively logged out and must scan their faces again if the server resets.
6.  **Draw Games in SQL:** For the `match_history` table, I allowed the `winner_uid` field to be `NULL` specifically to represent a drawn game. The table also records a player stat *snapshot* as they were right at the start of the match for historical tracking.

---

## The App Flow (How it all works)

1.  **Login:** You sit in front of the webcam, align your face, and hit "Scan Face". The frame is sent to the backend, where `face-recognition` checks it against the BSON images stored in MongoDB. If it's a match, you're in!
2.  **The Lobby:** Once inside, you're taken to a live lobby showing exactly who is online and available. You can click on any player's card to shoot them a match challenge.
3.  **The Game:** If they accept, you're both dropped into a dedicated Tic-Tac-Toe session over WebSockets. (All move validation happens server-side, preventing any client-side cheating or tampering.)
4.  **Leaderboard:** Keep an eye on the side leaderboard to watch your Elo climb (or fall) after every match!
