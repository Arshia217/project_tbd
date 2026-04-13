import secrets

# In-memory dictionary to store active sessions
# Format: { token: uid }
SESSIONS = {}

def create_session(uid: str) -> str:
    """
    Creates a secure session token for the given uid and stores it.
    Returns the generated token.
    """
    token = secrets.token_urlsafe(32)
    SESSIONS[token] = uid
    return token

def get_session_uid(token: str) -> str:
    """
    Retrieves the uid for a given token, or None if invalid.
    """
    return SESSIONS.get(token)

def destroy_session(token: str) -> bool:
    """
    Removes the session token if it exists. Returns True if removed.
    """
    if token in SESSIONS:
        del SESSIONS[token]
        return True
    return False
