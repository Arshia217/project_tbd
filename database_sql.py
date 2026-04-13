import mysql.connector
import os
from dotenv import load_dotenv

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH)

def getconnection():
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
    query = "UPDATE users SET is_online = TRUE, status = 'online', last_login = CURRENT_TIMESTAMP WHERE uid = %s"
    cursor.execute(query, (uid,))
    conn.commit()
    cursor.close()
    conn.close()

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

        last_login TIMESTAMP NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        status ENUM('offline', 'online', 'in_game') DEFAULT 'offline'
    );
    """

    cursor.execute(query)
    conn.commit()

    cursor.close()
    conn.close()