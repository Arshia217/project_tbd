#for concluding match, updating elos and stats
from backend.game_state_res.elo_cal import update_rating

from database_sql import (
    get_user,
    update_user_stats,
    record_match,
    set_status
)

#game conclusion
def conclude(p1_id, p2_id, result, reset_status=True):
    p1= get_user(p1_id)
    p2= get_user(p2_id)

    p1_rating= p1["elo_rating"]
    p2_rating= p2["elo_rating"]

    if result == "player1_win":
        S1= 1
        winner= p1_id

    elif result== "player2_win":
        S1= 0
        winner= p2_id

    else:
        S1= 0.5
        winner= None

    new_score1, new_score2= update_rating(
        p1_rating,
        p2_rating,
        S1
    )

#updating scores 
    # Record current stats before updating values for this match
    p1_played = p1["games_played"]
    p1_won = p1["games_won"]
    p1_lost = p1["games_lost"]
    p2_played = p2["games_played"]
    p2_won = p2["games_won"]
    p2_lost = p2["games_lost"]

    if result== "player1_win":
        update_user_stats(p1_id, new_score1, won= True)
        update_user_stats(p2_id, new_score2, lost=True)

    elif result== "player2_win":
        update_user_stats(p1_id, new_score1, lost=True)
        update_user_stats(p2_id, new_score2, won=True)
    
    else:
        update_user_stats(p1_id, new_score1, draw=True)
        update_user_stats(p2_id, new_score2, draw=True)

    record_match(
        p1_id,
        p2_id,
        winner,
        result,
        player1_games_played=p1_played,
        player1_games_won=p1_won,
        player1_games_lost=p1_lost,
        player2_games_played=p2_played,
        player2_games_won=p2_won,
        player2_games_lost=p2_lost
    )

    if reset_status:
        set_status(p1_id, "online")
        set_status(p2_id, "online")

    return {
        "winner": winner,
        "new_ratings": [new_score1, new_score2]
    }

    