import mysql.connector
import os
from dotenv import load_dotenv

# Load env from repo root / current working directory.
load_dotenv()

def getconnection():
    # Centralized connector so all queries use the same .env configuration.
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DB")
    )

def insertuser(uid, name):
    conn = getconnection()
    cursor = conn.cursor()
    query = """
    INSERT INTO users (uid, name)
    VALUES (%s, %s)
    ON DUPLICATE KEY UPDATE name = VALUES(name);
    """

    cursor.execute(query, (uid, name))
    conn.commit()

    cursor.close()
    conn.close()

def check_user_exists(uid):
    conn = getconnection()
    cursor = conn.cursor()
    query = "SELECT 1 FROM users WHERE uid = %s"
    cursor.execute(query, (uid,))
    exists = cursor.fetchone() is not None
    cursor.close()
    conn.close()
    return exists

def set_user_online(uid):
    conn = getconnection()
    cursor = conn.cursor()

    query = """
    UPDATE users 
    SET is_online = TRUE, 
    status = 'online',
    last_login = CURRENT_TIMESTAMP
    WHERE uid = %s
    """

    cursor.execute(query, (uid,))
    conn.commit()
    cursor.close()
    conn.close()

#added code for Part4
def set_status(uid, status):
    conn= getconnection()
    cursor= conn.cursor()

    query= """
    UPDATE users
    SET status=%s
    WHERE uid=%s
    """

    cursor.execute(query, (status, uid))

    conn.commit()

    cursor.close()
    conn.close()

def set_user_offline(uid):
    conn= getconnection()
    cursor= conn.cursor()

    query= """
    UPDATE users
    SET is_online=FALSE, 
    status='offline'
    WHERE uid=%s
    """

    cursor.execute(query, (uid,))

    conn.commit()

    cursor.close()
    conn.close()

#check initdb() and create history table
def initdb():
    conn = getconnection()
    cursor = conn.cursor()

    query = """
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
    )
    """

    cursor.execute(query)
    conn.commit()
    
    # Add games_drawn column if it doesn't exist (for existing tables)
    alter_query = """
    ALTER TABLE users ADD COLUMN games_drawn INT DEFAULT 0;
    """
    try:
        cursor.execute(alter_query)
        conn.commit()
    except mysql.connector.Error as err:
        pass # ignore duplicate column error
    
    # Create match history table
    history_table()

    cursor.close()
    conn.close()

def history_table():
    conn = getconnection()
    cursor = conn.cursor()

    query = """
    CREATE TABLE IF NOT EXISTS match_history(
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
    )
    """
    
    cursor.execute(query)
    conn.commit()
    
    cursor.close()
    conn.close()
    
def get_user(uid):
    conn= getconnection()
    cursor= conn.cursor(dictionary=True)

    cursor.execute("SELECT * FROM users WHERE uid= %s", (uid,))
    
    user= cursor.fetchone()

    cursor.close()
    conn.close()

    return user
    
def update_user_stats(uid, elo, won=False, lost=False, draw=False):
    conn= getconnection()
    cursor= conn.cursor()

    cursor.execute("""
                   UPDATE users
                   SET
                        elo_rating= %s,
                        games_played= games_played+1,
                        games_won= games_won+ %s,
                        games_lost= games_lost+ %s,
                        games_drawn= games_drawn+ %s
                    WHERE uid=%s
                    """, (
                        elo,
                        1 if won else 0,
                        1 if lost else 0,
                        1 if draw else 0,
                        uid
                    ))
                   

    conn.commit()

    cursor.close()
    conn.close()

    
def record_match(
    player1_uid,
    player2_uid,
    winner_uid,
    result,
    player1_games_played=0,
    player1_games_won=0,
    player1_games_lost=0,
    player2_games_played=0,
    player2_games_won=0,
    player2_games_lost=0,
):
    conn = getconnection()
    cursor = conn.cursor()

    cursor.execute("""
                   INSERT INTO match_history (
                        player1_uid,
                        player2_uid,
                        winner_uid,
                        result,
                        player1_games_played,
                        player1_games_won,
                        player1_games_lost,
                        player2_games_played,
                        player2_games_won,
                        player2_games_lost
                   )
                   VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                   """, (
                        player1_uid,
                        player2_uid,
                        winner_uid,
                        result,
                        player1_games_played,
                        player1_games_won,
                        player1_games_lost,
                        player2_games_played,
                        player2_games_won,
                        player2_games_lost,
                   ))

    conn.commit()

    cursor.close()
    conn.close()

def getleaderboard():
    conn= getconnection()
    cursor= conn.cursor(dictionary=True)

    query= """
    SELECT
        uid,
        name,
        elo_rating,
        games_played,
        games_won,
        games_lost,
        games_drawn
        FROM users
        ORDER BY elo_rating DESC
        """
    cursor.execute(query)
    leaderboard= cursor.fetchall()

    cursor.close()
    conn.close()

    return leaderboard

