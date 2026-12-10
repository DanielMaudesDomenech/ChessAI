import chess
import pytest

from engine.evaluation import MATE_SCORE
from engine.positional_evaluation import PositionalEvaluator

from engine.tapered_evaluation import (
    TaperedEvaluator,
    MAX_PHASE
)

from engine.endgame_tables import ENDGAME_TABLES


def test_table_sizes():

    for table in ENDGAME_TABLES.values():
        assert len(table) == 64


def test_initial_phase():

    board = chess.Board()

    assert TaperedEvaluator.calculate_phase(
        board
    ) == MAX_PHASE


def test_endgame_phase():

    board = chess.Board(
        "4k3/4p3/8/8/8/8/4P3/4K3 w - - 0 1"
    )

    assert TaperedEvaluator.calculate_phase(
        board
    ) == 0


def test_queen_phase():

    board = chess.Board(
        "4k3/8/8/8/8/8/Q7/4K3 w - - 0 1"
    )

    assert TaperedEvaluator.calculate_phase(
        board
    ) == 4


def test_phase_decreases():

    board = chess.Board()

    original = TaperedEvaluator.calculate_phase(board)

    board.remove_piece_at(chess.D8)

    current = TaperedEvaluator.calculate_phase(board)

    assert current == original - 4


def test_phase_limit():

    board = chess.Board()

    board.set_piece_at(
        chess.E4,
        chess.Piece(chess.QUEEN, chess.WHITE)
    )

    assert TaperedEvaluator.calculate_phase(
        board
    ) == MAX_PHASE


@pytest.mark.parametrize(
    "phase, expected",
    [
        (24, 100),
        (18, 75),
        (12, 50),
        (6, 25),
        (0, 0)
    ]
)
def test_interpolation(phase, expected):

    score = TaperedEvaluator.interpolate(
        middlegame=100,
        endgame=0,
        phase=phase
    )

    assert score == expected


def test_interpolation_symmetry():

    positive = TaperedEvaluator.interpolate(
        53, 12, 10
    )

    negative = TaperedEvaluator.interpolate(
        -53, -12, 10
    )

    assert positive == -negative


def test_initial_evaluation():

    board = chess.Board()

    assert TaperedEvaluator.evaluate(board) == 0


def test_same_opening_evaluation():

    board = chess.Board()

    board.push_uci("g1f3")

    assert (
        TaperedEvaluator.evaluate(board)
        == PositionalEvaluator.evaluate(board)
    )


def test_king_safety_middlegame():

    king = chess.Piece(
        chess.KING,
        chess.WHITE
    )

    safe = TaperedEvaluator.piece_position_score(
        king,
        chess.G1,
        MAX_PHASE
    )

    center = TaperedEvaluator.piece_position_score(
        king,
        chess.D4,
        MAX_PHASE
    )

    assert safe > center


def test_king_activity_endgame():

    king = chess.Piece(
        chess.KING,
        chess.WHITE
    )

    safe = TaperedEvaluator.piece_position_score(
        king,
        chess.G1,
        0
    )

    center = TaperedEvaluator.piece_position_score(
        king,
        chess.D4,
        0
    )

    assert center > safe


def test_advanced_pawn_endgame():

    pawn = chess.Piece(
        chess.PAWN,
        chess.WHITE
    )

    advanced = TaperedEvaluator.piece_position_score(
        pawn,
        chess.E7,
        0
    )

    initial = TaperedEvaluator.piece_position_score(
        pawn,
        chess.E2,
        0
    )

    assert advanced > initial


@pytest.mark.parametrize("phase", [0, 6, 12, 18, 24])
@pytest.mark.parametrize(
    "piece_type",
    list(chess.PIECE_TYPES)
)
def test_color_symmetry(phase, piece_type):

    white = chess.Piece(
        piece_type,
        chess.WHITE
    )

    black = chess.Piece(
        piece_type,
        chess.BLACK
    )

    for square in chess.SQUARES:

        white_score = (
            TaperedEvaluator.piece_position_score(
                white,
                square,
                phase
            )
        )

        black_score = (
            TaperedEvaluator.piece_position_score(
                black,
                chess.square_mirror(square),
                phase
            )
        )

        assert white_score == black_score


def test_board_symmetry():

    board = chess.Board(
        "4k3/4p3/8/4K3/8/8/4P3/8 w - - 0 1"
    )

    mirrored = board.mirror()

    assert (
        TaperedEvaluator.evaluate(board)
        == -TaperedEvaluator.evaluate(mirrored)
    )


def test_white_checkmate():

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert TaperedEvaluator.evaluate(board) == MATE_SCORE


def test_black_checkmate():

    board = chess.Board()

    for move in [
        "f2f3",
        "e7e5",
        "g2g4",
        "d8h4"
    ]:

        board.push_uci(move)

    assert TaperedEvaluator.evaluate(board) == -MATE_SCORE


def test_stalemate():

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert TaperedEvaluator.evaluate(board) == 0


def test_insufficient_material():

    board = chess.Board(
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1"
    )

    assert TaperedEvaluator.evaluate(board) == 0


def test_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    TaperedEvaluator.evaluate(board)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
