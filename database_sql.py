import os
from pathlib import Path
import mysql.connector
from dotenv import load_dotenv

# Always load `.env` from repo root regardless of current working directory.
ROOT_DIR = Path(__file__).resolve().parent
load_dotenv(ROOT_DIR / ".env")


def _get_mysql_config(include_db: bool = True) -> dict:
    host = os.getenv("MYSQL_HOST")
    user = os.getenv("MYSQL_USER")
    password = os.getenv("MYSQL_PASSWORD")
    database = os.getenv("MYSQL_DB")
    port_raw = os.getenv("MYSQL_PORT", "3306")

    missing = []
    if not host:
        missing.append("MYSQL_HOST")
    if not user:
        missing.append("MYSQL_USER")
    if password is None:
        missing.append("MYSQL_PASSWORD")
    if include_db and not database:
        missing.append("MYSQL_DB")

    if missing:
        raise RuntimeError(
            f"Missing MySQL environment variable(s): {', '.join(missing)}. "
            "Copy .env.example to .env and fill in your credentials."
        )

    config = {
        "host": host,
        "port": int(port_raw),
        "user": user,
        "password": password,
    }
    if include_db:
        config["database"] = database
    return config


def getconnection():
    # Centralized connector so all queries use the same .env configuration.
    return mysql.connector.connect(**_get_mysql_config(include_db=True))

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

def reset_all_users_offline():
    conn = getconnection()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET is_online = FALSE, status = 'offline'")
    conn.commit()
    cursor.close()
    conn.close()


def get_users_by_uids(uids):
    if not uids:
        return {}
    conn = getconnection()
    cursor = conn.cursor(dictionary=True)
    placeholders = ", ".join(["%s"] * len(uids))
    cursor.execute(
        f"SELECT uid, name, elo_rating, is_online, status FROM users WHERE uid IN ({placeholders})",
        tuple(uids),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return {row["uid"]: row for row in rows}


def check_db_health():
    conn = getconnection()
    try:
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        cursor.fetchone()
        cursor.close()
        return True, "ok"
    finally:
        conn.close()


#check initdb() and create history table
def initdb():
    db_name = os.getenv("MYSQL_DB")
    if not db_name:
        raise RuntimeError(
            "Missing MySQL environment variable: MYSQL_DB. "
            "Copy .env.example to .env and fill in your credentials."
        )
    # Create database first if it does not exist yet
    safe_db_name = db_name.replace("`", "``")
    admin_conn = mysql.connector.connect(**_get_mysql_config(include_db=False))
    admin_cursor = admin_conn.cursor()
    admin_cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{safe_db_name}`")
    admin_conn.commit()
    admin_cursor.close()
    admin_conn.close()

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
        # 1060 = Duplicate column name
        if err.errno != 1060:
            raise
    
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

