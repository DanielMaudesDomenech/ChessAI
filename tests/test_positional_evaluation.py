import chess
import pytest

from engine.positional_evaluation import PositionalEvaluator
from engine.piece_square_tables import PIECE_SQUARE_TABLES
from engine.evaluation import MATE_SCORE


def test_table_sizes():

    for table in PIECE_SQUARE_TABLES.values():

        assert len(table) == 64


def test_initial_position():

    board = chess.Board()

    assert PositionalEvaluator.evaluate(board) == 0


def test_central_knight():

    knight = chess.Piece(
        chess.KNIGHT,
        chess.WHITE
    )

    center = PositionalEvaluator.piece_position_score(
        knight,
        chess.D4
    )

    corner = PositionalEvaluator.piece_position_score(
        knight,
        chess.A1
    )

    assert center > corner


def test_knight_development():

    knight = chess.Piece(
        chess.KNIGHT,
        chess.WHITE
    )

    f3 = PositionalEvaluator.piece_position_score(
        knight,
        chess.F3
    )

    h3 = PositionalEvaluator.piece_position_score(
        knight,
        chess.H3
    )

    assert f3 > h3


def test_central_pawn():

    pawn = chess.Piece(
        chess.PAWN,
        chess.WHITE
    )

    e4 = PositionalEvaluator.piece_position_score(
        pawn,
        chess.E4
    )

    e2 = PositionalEvaluator.piece_position_score(
        pawn,
        chess.E2
    )

    assert e4 > e2


@pytest.mark.parametrize(
    "piece_type",
    list(chess.PIECE_TYPES)
)
def test_color_symmetry(piece_type):

    white_piece = chess.Piece(
        piece_type,
        chess.WHITE
    )

    black_piece = chess.Piece(
        piece_type,
        chess.BLACK
    )

    for square in chess.SQUARES:

        white_score = (
            PositionalEvaluator.piece_position_score(
                white_piece,
                square
            )
        )

        black_score = (
            PositionalEvaluator.piece_position_score(
                black_piece,
                chess.square_mirror(square)
            )
        )

        assert white_score == black_score


def test_evaluation_symmetry():

    board = chess.Board()

    board.push_uci("e2e4")

    mirrored_board = board.mirror()

    assert (
        PositionalEvaluator.evaluate(board)
        == -PositionalEvaluator.evaluate(mirrored_board)
    )


def test_white_checkmate():

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert PositionalEvaluator.evaluate(board) == MATE_SCORE


def test_black_checkmate():

    board = chess.Board()

    for move in [
        "f2f3",
        "e7e5",
        "g2g4",
        "d8h4"
    ]:

        board.push_uci(move)

    assert PositionalEvaluator.evaluate(board) == -MATE_SCORE


def test_stalemate():

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert PositionalEvaluator.evaluate(board) == 0


def test_insufficient_material():

    board = chess.Board(
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1"
    )

    assert PositionalEvaluator.evaluate(board) == 0


def test_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    PositionalEvaluator.evaluate(board)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
