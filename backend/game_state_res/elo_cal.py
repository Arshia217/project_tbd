#elo calculation methods
import math

k= 32

#expected probability
def expected_prob(p1_rating, opp_rating):
    num= 1/ (1 + 10**((opp_rating-p1_rating)/ 400))
    return num

#updating both players rating
def update_rating(p1_rating, opp_rating, S1):
    #variable S1 defined for scores- 1, 0.5 , 0 (according to p1)
    S2= 1-S1

    prob1= expected_prob(p1_rating, opp_rating)
    prob2= expected_prob(opp_rating, p1_rating)

    new_score1= round(p1_rating + k *(S1-prob1))
    new_score2= round(opp_rating + k* (S2- prob2))

    return new_score1, new_score2
