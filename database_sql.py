import mysql.connector
import os
from dotenv import load_dotenv

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH)

def get_connection():
    return mysql.connector.connect(
        host=os.getenv("MYSQL_HOST"),
        user=os.getenv("MYSQL_USER"),
        password=os.getenv("MYSQL_PASSWORD"),
        database=os.getenv("MYSQL_DB")
    )

def insert_user(uid, name):
    conn = get_connection()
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

def init_db():
    conn = get_connection()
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
