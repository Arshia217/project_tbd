#handles the case when one of the player disconnects
from backend.game_state_res.game_manager import conclude
from database_sql import set_user_offline, set_user_online

def disconnect_case(disconnected_id, room):
    if room["player1"]== disconnected_id:
        winner= room["player2"]

        conclude(
            room["player1"],
            room["player2"],
            "player2_win",
            reset_status=False
        )

    else:
        winner= room["player1"]

        conclude(
            room["player1"],
            room["player2"],
            "player1_win",
            reset_status=False
        )

    set_user_offline(disconnected_id)
    set_user_online(winner)

    return winner
