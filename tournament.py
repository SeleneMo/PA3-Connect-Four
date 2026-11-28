"""
round-robin tournament

python3 tournament.py [games_per_matchup] [large_simulation_count]

python3 tournament.py 100 10000
"""
import sys
import random
import time
from multiprocessing import Pool

from connect4 import Board, RED, YELLOW, NONE, select_move

def play_game(args):
    #Plays one full game. Returns the winner's name: 'A', 'B', or 'draw'.
    spec_a, spec_b, a_is_red, seed = args
    random.seed(seed)
    board = Board()
    #specs are (algorithm name, parameter)
    specs = {RED: spec_a if a_is_red else spec_b,
             YELLOW: spec_b if a_is_red else spec_a}
    player = RED #Red always moves first
    while True:
        algo, param = specs[player]
        col = select_move(algo, board, player, param, NONE)
        board.play(col, player)
        result = board.result_after_move(player)
        if result is not None:
            break
        player = 1 - player
    if result == 0:
        return "draw"
    red_won = result == -1
    return "A" if red_won == a_is_red else "B"

def main():
    games = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    big = int(sys.argv[2]) if len(sys.argv) > 2 else 10000
    
    players = [("UR", 0), ("PMCGS", 500), ("PMCGS", big), ("UCT", 500), ("UCT", big)]
    names = ["UR", "PMCGS (500)", "PMCGS (%d)" % big, "UCT (500)", "UCT (%d)" % big]
    n = len(players)
    
    win_pct = [[0.0] * n for _ in range(n)]
    draw_pct = [[0.0] * n for _ in range(n)]
    
    start = time.time()
    with Pool() as pool:
        for i in range(n):
            for j in range(n):
                #row player is Red in half games and Yellow in other half
                tasks = [(players[i], players[j], g % 2 == 0, 1000 * (i * n + j) + g) for g in range (games)]
                results = pool.map(play_game, tasks)
                wins = results.count("A")
                draws = results.count("draw")
                win_pct[i][j] = 100.0 * wins / games
                draw_pct[i][j] = 100.0 * draws / games
                print("%s vs %s: %d wins, %d draws, %d losses (%.0f s elapsed)"
                      % (names[i], names[j], wins, draws, games - wins - draws,
                         time.time() - start), flush=True)
    
    lines = []
    lines.append("Win percentage of the ROW algorithm against the COLUMN algorithm "
                 "(%d games per matchup)" % games)
    header = "%-16s" % "" + "".join("%-16s" % nm for nm in names)
    lines.append(header)
    for i in range(n):
        lines.append("%-16s" % names[i] + "".join("%-16s" % ("%.0f%%" % win_pct[i][j]) for j in range(n)))
    lines.append("")
    lines.append("Draw percentage")
    lines.append(header)
    for i in range(n):
        lines.append("%-16s" % names[i] + "".join("%-16s" % ("%.0f%%" % draw_pct[i][j]) for j in range(n)))
    
    text = "\n".join(lines)
    print()
    print(text)
    with open("tournament_results.txt", "w") as f:
        f.write(text + "\n")
    
if __name__ == "__main__":
    main()