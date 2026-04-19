[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/rd3t__9M)
# Introduction to Software Systems S26 
## Course Project: Identity-Verified Multiplayer Arena

The assignment is available [here](https://cs6201.github.io/s26/assets/Project.pdf).

[This](https://hackmd.io/@iss-spring-2026/S1WBWzzoWe) is where you can ask questions about it, for which you will receive answers [here](https://hackmd.io/@iss-spring-2026/ryZ_WGzibx).

Good luck, have fun!

# README For the Project
The project demonstrates a full-stack real-time multiplayer web application with biometric authentication. It combines data harvesting and scraping, polygot database persistence, biometric facial recognition as login, real-time WebSocket gameplay along with an Elo-based ranking system.

## Database Schemas

### 1. MySQL: Relational Metadata

    a. users table:

    We have added a few more columns then the minimum requirement-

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


    b. match_history table:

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

    Initialisation:
    Tables are created automatically when the scraper is run via initdb(). These need not be run manually.


### 2. MongoDB:

    a. Database- game_assets
    b. Collection- profile_images
    c. Document format- { uid: <string>, image: <BSON Binary> }



### 3. Environment Variables:

    Create a .env file in the project root with the following-


        MYSQL_HOST=localhost
        MYSQL_USER=your_mysql_user
        MYSQL_PASSWORD=your_mysql_password
        MYSQL_DB=your_database_name
        MONGO_URI=mongodb://localhost:27017



## Setup Instruction:

1. Install dependencies:

        pip install fastapi uvicorn pymongo mysql-connector-python python-dotenv \
            websockets python-multipart requests Pillow numpy face-recognition

2. Configure environment by creating the .env file   similar to the above structure mentioned with MySQL and MongoDB credentials

3. Run the Scraper to populate both databases with student profiles before anyone else can log in-
    
        python scraper/scraper.py

    This will:

    -> Create the MySQL tables via initdb()

    -> Read batch_data.csv

    -> Scrape profile images from each student's website

    -> Insert metadata into MySQL and images into MongoDB


4. Start the web server-
    uvicorn main:app --reload --port 8000

5. Open the application-
http://127.0.0.1:8000/login.html


## Flow of the process:
1. Login-
The user position their face in front of the webcam and clicks "Scan Face". The system captures a frame, sends it to the backend, and runs facial recognition against stored profile images.

2. Game Lobby-
After login the user enters the live lobby showing all currently online players. The user can click any player card to send them a match challenge.

3. The Game-
If the challenged player accepts, both players enter a dedeicated Tic-Tac-Toe room. All the moves are validated server-side. The first to get 3 in a row wins.

4. Leaderboard-
The user can view all players sorted by Elo Rating.


## Assumptions:


1. Each student's profile image is accessible at <website_url>/images/pfp.jpg. The scraper also tries common fallback paths (.png, .jpeg) in case the primary path returns 404.

2. Students whose profile images cannot be fetched are not inserted into MySQL and therefore cannot log in. 

3. The facial recognition confidence threshold is 0.7 as specified. Values above this are rejected.

4. The Elo K-factor is 32 as specified.

5. Session tokens are stored in memory and reset on server restart. Users must log in again after a server restart.

6. The winner_uid field in match_history is NULL for drawn games, which is permitted by the schema.
match_history records player stats as they were at the start of the match (pre-match snapshot).
