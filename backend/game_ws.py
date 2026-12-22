import json
import uuid
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Cookie
from typing import Optional

import sys, os
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from backend.session import SESSIONS
from database_sql import set_status, set_user_offline, get_user, get_users_by_uids
from backend.game_state_res.game_manager import conclude
from backend.game_state_res.disconnect import disconnect_case

router = APIRouter()

# in-memory state for Phase 3 - resets on server restart
active_connections: dict[str, WebSocket] = {}   # uid -> ws
rooms: dict[str, dict] = {}                      # room_id -> room dict
uid_to_room: dict[str, str] = {}                 # uid -> room_id
pending_challenges: dict[str, str] = {}          # challenger_uid -> target_uid


def check_winner(board):
    # all 8 possible winning lines on a 3x3 board
    wins = [(0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6)]
    for a,b,c in wins:
        if board[a] and board[a] == board[b] == board[c]:
            return board[a]  # returns "X" or "O"
    return None


def _clear_challenges_for(uids: set[str]):
    for k in list(pending_challenges.keys()):
        if k in uids or pending_challenges[k] in uids:
            del pending_challenges[k]


def _safe_user_name(uid: str) -> str:
    try:
        user = get_user(uid)
        return user["name"] if user else uid
    except Exception as e:
        print(f"MySQL error fetching user {uid}: {e}")
        return uid


async def broadcast_lobby():
    # build list of online users who are NOT currently in a game
    lobby_uids = [uid for uid in list(active_connections.keys()) if uid not in uid_to_room]
    online = []
    if lobby_uids:
        try:
            users_map = get_users_by_uids(lobby_uids)
        except Exception as e:
            print(f"MySQL error in broadcast_lobby: {e}")
            users_map = {}
        for uid in lobby_uids:
            user = users_map.get(uid)
            if user:
                online.append({"uid": uid, "name": user["name"], "elo_rating": user["elo_rating"]})
    msg = json.dumps({"type": "lobby_update", "users": online})
    # push updated list to every connected client
    for ws in list(active_connections.values()):
        try:
            await ws.send_text(msg)
        except Exception:
            pass


async def send(uid: str, data: dict):
    # helper to send a message to a specific user by uid without crashing on severed sockets
    ws = active_connections.get(uid)
    if ws:
        try:
            await ws.send_text(json.dumps(data))
        except Exception:
            pass


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket, sessiontoken: Optional[str] = Cookie(default=None)):
    # authenticate via session cookie before accepting connection
    uid = SESSIONS.get(sessiontoken) if sessiontoken else None
    if not uid:
        await websocket.close(code=4001)
        return

    await websocket.accept()
    active_connections[uid] = websocket
    try:
        if uid not in uid_to_room:
            set_status(uid, "online")
    except Exception as e:
        print(f"MySQL error setting user {uid} online in ws: {e}")
    # notify all clients that a new user is online
    await broadcast_lobby()

    try:
        while True:
            raw = await websocket.receive_text()
            msg = json.loads(raw)
            t = msg.get("type")

            if t == "challenge":
                target = msg.get("target")
                if not target or target == uid:
                    await send(uid, {"type": "error", "detail": "You cannot challenge yourself"})
                    continue
                if uid in uid_to_room:
                    await send(uid, {"type": "error", "detail": "You are already in a game"})
                    continue
                # validate target is online and not already in a game
                if target not in active_connections:
                    await send(uid, {"type": "error", "detail": "User not available"})
                    continue
                if target in uid_to_room:
                    await send(uid, {"type": "error", "detail": "User is in a game"})
                    continue
                # store challenge and forward alert to target
                pending_challenges[uid] = target
                await send(target, {
                    "type": "challenge_received",
                    "challenger": uid,
                    "challenger_name": _safe_user_name(uid),
                })

            elif t == "accept":
                challenger = msg.get("challenger")
                # verify this accept corresponds to a real pending challenge
                if pending_challenges.get(challenger) != uid:
                    continue
                if challenger not in active_connections:
                    del pending_challenges[challenger]
                    await send(uid, {"type": "error", "detail": "Challenger is no longer online"})
                    continue
                if uid in uid_to_room or challenger in uid_to_room:
                    del pending_challenges[challenger]
                    await send(uid, {"type": "error", "detail": "One of the players is already in a game"})
                    continue
                _clear_challenges_for({uid, challenger})
                # create isolated room for these two players
                room_id = str(uuid.uuid4())
                rooms[room_id] = {
                    "player1": challenger,  # challenger is always X
                    "player2": uid,         # acceptor is always O
                    "board": [None]*9,
                    "turn": challenger,     # challenger goes first
                    "status": "active"
                }
                uid_to_room[challenger] = room_id
                uid_to_room[uid] = room_id
                try:
                    set_status(challenger, "in_game")
                    set_status(uid, "in_game")
                except Exception as e:
                    print(f"MySQL error setting in_game status: {e}")
                # send game_start to both players with their respective symbols
                state = {"type": "game_start", "room_id": room_id,
                         "your_symbol": "X", "opponent": uid,
                         "opponent_name": _safe_user_name(uid),
                         "board": rooms[room_id]["board"], "turn": challenger}
                await send(challenger, state)
                state2 = {**state, "your_symbol": "O", "opponent": challenger,
                          "opponent_name": _safe_user_name(challenger)}
                await send(uid, state2)
                # remove both from lobby
                await broadcast_lobby()

            elif t == "decline":
                challenger = msg.get("challenger")
                if pending_challenges.get(challenger) != uid:
                    continue
                del pending_challenges[challenger]
                await send(challenger, {"type": "challenge_declined", "by": uid, "by_name": _safe_user_name(uid)})

            elif t == "move":
                room_id = uid_to_room.get(uid)
                if not room_id:
                    continue
                room = rooms.get(room_id)
                if not room or room["status"] != "active":
                    continue
                # server-side turn validation - anti-cheat requirement from spec
                if room["turn"] != uid:
                    await send(uid, {"type": "error", "detail": "Not your turn"})
                    continue
                cell = msg.get("cell")
                # server-side move validation - cell must be an int 0..8 (not bool) and empty
                if isinstance(cell, bool) or not isinstance(cell, int) or cell < 0 or cell > 8 or room["board"][cell]:
                    await send(uid, {"type": "error", "detail": "Invalid move"})
                    continue

                p1 = room["player1"]
                p2 = room["player2"]
                symbol = "X" if uid == p1 else "O"
                room["board"][cell] = symbol
                # flip turn to the other player
                room["turn"] = p2 if uid == p1 else p1

                winner_symbol = check_winner(room["board"])
                draw = not winner_symbol and all(room["board"])

                board_msg = {"type": "board_update", "board": room["board"], "turn": room["turn"]}

                if winner_symbol:
                    winner_uid = p1 if winner_symbol == "X" else p2
                    result = "player1_win" if winner_uid == p1 else "player2_win"
                    # update elo and record match in MySQL via Phase 4 conclude()
                    res = conclude(p1, p2, result)
                    board_msg.update({
                        "status": "finished",
                        "winner": winner_uid,
                        "new_ratings": res["new_ratings"],
                        "rating_updates": {p1: res["new_ratings"][0], p2: res["new_ratings"][1]},
                    })
                    await send(p1, board_msg)
                    await send(p2, board_msg)
                    cleanup_room(room_id)
                elif draw:
                    res = conclude(p1, p2, "draw")
                    board_msg.update({
                        "status": "draw",
                        "winner": None,
                        "new_ratings": res["new_ratings"],
                        "rating_updates": {p1: res["new_ratings"][0], p2: res["new_ratings"][1]},
                    })
                    await send(p1, board_msg)
                    await send(p2, board_msg)
                    cleanup_room(room_id)
                else:
                    # game still ongoing, just broadcast updated board
                    await send(p1, board_msg)
                    await send(p2, board_msg)

                if winner_symbol or draw:
                    # return both players to lobby view
                    await broadcast_lobby()

    except WebSocketDisconnect:
        # Ignore stale disconnects from a tab that was replaced by a newer connection.
        if active_connections.get(uid) is not websocket:
            return
        del active_connections[uid]
        room_id = uid_to_room.get(uid)
        if room_id and room_id in rooms:
            room = rooms[room_id]
            if room["status"] == "active":
                # mid-game disconnect - award forfeit win via Phase 4 disconnect_case()
                other = room["player2"] if uid == room["player1"] else room["player1"]
                try:
                    winner = disconnect_case(uid, room)
                except Exception as e:
                    print(f"Error handling disconnect_case for {uid}: {e}")
                    winner = other
                await send(other, {"type": "opponent_disconnected", "winner": winner})
            cleanup_room(room_id)
        else:
            try:
                set_user_offline(uid)
            except Exception as e:
                print(f"MySQL error setting user {uid} offline: {e}")
        # clean up any pending challenges involving this uid
        _clear_challenges_for({uid})
        await broadcast_lobby()


def cleanup_room(room_id: str):
    # remove room and unmap both players so they return to lobby
    room = rooms.get(room_id)
    if not room:
        return
    rooms[room_id]["status"] = "finished"
    for u in [room["player1"], room["player2"]]:
        uid_to_room.pop(u, None)
    del rooms[room_id]