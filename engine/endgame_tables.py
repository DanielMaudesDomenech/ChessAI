import chess

from engine.piece_square_tables import PIECE_SQUARE_TABLES


PAWN_ENDGAME_TABLE = [
      0,   0,   0,   0,   0,   0,   0,   0,
    100, 100, 100, 100, 100, 100, 100, 100,
     60,  60,  60,  70,  70,  60,  60,  60,
     30,  30,  40,  50,  50,  40,  30,  30,
     15,  15,  20,  30,  30,  20,  15,  15,
      5,   5,  10,  15,  15,  10,   5,   5,
      0,   0,   0,   0,   0,   0,   0,   0,
      0,   0,   0,   0,   0,   0,   0,   0
]


KING_ENDGAME_TABLE = [
    -50, -40, -30, -20, -20, -30, -40, -50,
    -30, -20, -10,   0,   0, -10, -20, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  30,  40,  40,  30, -10, -30,
    -30, -10,  20,  30,  30,  20, -10, -30,
    -30, -30,   0,   0,   0,   0, -30, -30,
    -50, -30, -30, -30, -30, -30, -30, -50
]


ENDGAME_TABLES = PIECE_SQUARE_TABLES.copy()

ENDGAME_TABLES[chess.PAWN] = PAWN_ENDGAME_TABLE
ENDGAME_TABLES[chess.KING] = KING_ENDGAME_TABLE
