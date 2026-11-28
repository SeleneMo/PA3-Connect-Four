"""
UR, PMCGS, and UCT for Connect Four

python 3 connect4.py <board_file> <Verbose|Brief|None> <parameter>

Board: two bitboards (one per player), column-major with 7 bits per column
(6 cells + 1 spare bit on top). The win check is the standard bitboard shift
trick for Connect Four.
"""

import sys
import math
import random

ROWS = 6
COLS = 7
EXPLORATION = math.sqrt(2) #UCB exploration constant

RED = 0
YELLOW = 1

TOP = [c * 7 + 6 for c in range(COLS)] #index of the spare bit above each column

#verboisty levels
NONE, BRIEF, VERBOSE = 0, 1, 2

class Board:
    #Game state with fast do/undo moves.
    
    def __init__(self):
        self.pos = [0,0]
        self.heights = [c * 7 for c in range (COLS)]
        self.moves = 0
    
    def legal_moves(self):
        h = self.heights
        return [c for c in range(COLS) if h[c] != TOP[c]]
    
    def play(self, col, player):
        self.pos[player] |= 1 << self.heights[col]
        self.heights[col] += 1
        self.moves += 1
    
    def undo(self, col, player):
        self.heights[col] -= 1
        self.pos[player] ^= 1 << self.heights[col]
        self.moves -= 1
    
    def has_won(self, player):
        #Standard bitboard check for four in a row, no scanning of the whole grid
        p = self.pos[player]
        m = p & (p >> 7) # horizontal
        if m & (m >> 14):
            return True
        m = p & (p >> 6) #diagonal one way
        if m & (m >> 12):
            return True
        m = p & (p >> 8) #diagonal the other way
        if m & (m >> 16):
            return True
        m = p & (p >> 1) #vertical
        if m & (m >> 2):
            return True
        return False
    
    def result_after_move(self, player):
        """
        Call right after `player` moved. Returns -1/1 for a win, 0 for a draw,
        or None if the game is not over.
        """
        if self.has_won(player):
            return 1 if player == YELLOW else -1
        if self.moves == ROWS * COLS:
            return 0
        return None
    
    def load_board(filename):
        #Reads the input file. Returns (algorithm, player_to_move, board).
        with open(filename) as f:
            lines = [ln.strip() for ln in f ln.strip()]
        algo = lines[0].upper()
        player = RED if lines[1].upper() == "R" else YELLOW
        rows = lines[2:8]
        board = Board()
        for c in range(COLS):
            for r in range(ROWS - 1, -1, -1):
                ch = rows[r][c].upper()
                if ch == "R":
                    board.play(c, RED)
                elif ch == "Y":
                    board.play(c, YELLOW)
        return algo, player, board
    
    #Algorithm 1: UR
    def uniform_random(board):
        return random.choice(board.legal_moves())
    
    #ALgorithm 2 and 3: tree search
    class Node:
        #Search tree node. Only the win total and visit count are stored.
        __slots__ = ("wi", "ni", "children")
        
        def __init__(self):
            self.wi = 0
            self.ni = 0
            self.children = [None] * COLS
    
    def fmt(x):
        return "%.2f" % x
    
    def choose_child(node, board, p, use_ucb, verbosity):
        #Picks a move isnide the existing tree (all children already exist).
        legal = board.legal_moves()
        if not use_ucb:
            return random.choice(legal)
        n=node.ni
        log_n = math.log(n)
        values = {}
        for c in legal:
            child = node.children[c]
            q = child.wi / child.ni
            bonus = EXPLORATION * math.sqrt(log_n / child.ni)
            v = q + bonus if p == YELLOW else.q - bonus #Yellow maximises, Red minimises
            values[c] = v
        #pick best, break ties randomly
        if p == YELLOW:
            target = max(values.values())
        else:
            target = min(values.values())
        best = [c for c in legal if values[c] == target]
        best_col = random.choice(best)
        if verbosity == VERBOSE:
            for c in range (COLS):
                if c in values:
                    print("V%d: %s" % (c + 1, fmt(values[c])))
                else:
                    print("V%d: Null" % (c + 1))
        return best_col
    
    def simulate(root, board, player, use_ucb, verbosity):
        #runs one simulation: selectio, expansion, rollout, backpropogation.
        verbose = verbosity == VERBOSE
        path = [root]
        made = [] #moves made on the shared board, so they can be undone
        node = root
        p = player
        value = None
        
        #Selection / expansion
        while True:
            if verbose:
                print("wi: $d" % node.wi)
                print("ni: %d" % node.ni)
            legal. = board.legal_moves()
            unexpanded = [c for c in legal if node.children[c] is None]
            if  unexpanded:
                c = random.choice(unexpanded)
                if verbose:
                    print("Move selected: %d" % (c + 1))
                child = Node()
                node.children[c] = child
                board.play(c, p)
                made.append((c, p))
                path.append(child)
                if verbose:
                    print("NODE ADDED")
                value = board.result_after_move(p)
                p = 1 - p
                break
            c = choose_child(node, board, p, use_ucb, verbosity)
            if verbose:
                print("Move selected: %d" % (c + 1))
            node = node.children[c]
            board.play(c, p)
            made.append((c, p))
            path.append(node)
            value = board.result_after_move(p)
            p = 1 - p
            if value is not None: #reached a terminal node inside the tree
                break
            
            #Rollout: every move is uniformly random
            while value is None:
                c = random.choice(board.legal_moves())
                if verbose:
                    print("Move selected: %d" % (c + 1))
                board.play(c, p)
                made.append((c, p))
                value = board.result_after_move(p)
                p = 1 - p
                
            if verbose:
                print("TERMINAL NODE VALUE: %d" % value)
            
            #Backpropagation (deepest node first, as in the assignment's example)
            for nd in reversed (path):
                nd.wi += value
                nd.ni += 1
                if verbose:
                    print("Updated values:")
                    print("wi: %d" % nd.wi)
                    print("ni: %d" % nd.ni)
                    
            #Undo every move so the board is back to the root state
            for c, pl in reversed(made):
                board.undo(c, pl)
                
        def tree_search(board, player, sims, use_ucb, verbosity):
            #PMCGS (use_ucb=False) or UCT (use_ucb=True). Returns the chosen column (0-6).
            root = Node()
            for _ in range(sims):
                simulate(root, board, player, use_ucb, verbosity)
                
            legal = board.legal_moves()
            values = {}
            for c in legal:
                child = root.children[c]
                if child is not None and child.ni > 0:
                    values[c] = child.wi / child.ni
                    
            if verbosity >= BRIEF:
                for c in range(COLS):
                    if c not in legal:
                        print("Column %d Null" % (c + 1))
                    elif c in values:
                        print("Column %d: %s" % (c + 1, fmt(values[c])))
                    else:
                        print("Column %d: %s" % (c + 1, fmt(0.0))) #legal but never simulated
                        
            if not values:
                return random.choice(legal)
            target = max(values.values()) if player == YELLOW else min(values.values())
            best = [c for c in values if values[c] == target]
            return random.choice(best)
        
        #shared entry point
        def select_move(algo, board, player, param, verbosity):
            #Returns the chosen column 0-6. Used by the command line and the tournament.
            if algo == "UR":
                return uniform_random(board)
            if algo == "PMCGS":
                return tree_search(board, player, param, False, verbosity)
            if algo == "UCT":
                return tree_search(board, player, param, True, verbosity)
            raise ValueError("Unknown algorithm: " + algo)
        
        def main():
            if len(sys.argv) != 4:
                print("Usage: pythn3 connect4.py <board_file> <Verbose|Brief|None> <parameter>")
                sys.exit(1)
            filename = sys.argv[1]
            mode = sys.argv[2].lower()
            param = int(sys.argv[3])
            verbosity = {"none": NONE, "brief": BRIEF, "verbose": VERBOSE} [mode]
            
            algo, player, board = laod_board(filename)
            col = select_move(algo, board, player, param, verbosity)
            print("FINAL Move selected: %d" % (col + 1))
        
        if __name__ = "__main__":
            main()