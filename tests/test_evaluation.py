import chess
import pytest

from engine.evaluation import Evaluator
from engine.evaluation import PIECE_VALUES, MATE_SCORE


def test_initial_position():

    board = chess.Board()

    assert Evaluator.evaluate(board) == 0


@pytest.mark.parametrize(
    "piece_type",
    [
        chess.PAWN,
        chess.KNIGHT,
        chess.BISHOP,
        chess.ROOK,
        chess.QUEEN
    ]
)
def test_white_material_advantage(piece_type):

    board = chess.Board()

    square = next(
        iter(board.pieces(piece_type, chess.BLACK))
    )

    board.remove_piece_at(square)

    assert Evaluator.evaluate(board) == PIECE_VALUES[piece_type]


def test_black_material_advantage():

    board = chess.Board()

    board.remove_piece_at(chess.D1)

    assert Evaluator.evaluate(board) == -900


def test_white_checkmate():

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert board.is_checkmate()

    assert Evaluator.evaluate(board) == MATE_SCORE


def test_black_checkmate():

    board = chess.Board()

    moves = [
        "f2f3",
        "e7e5",
        "g2g4",
        "d8h4"
    ]

    for move in moves:
        board.push_uci(move)

    assert board.is_checkmate()

    assert Evaluator.evaluate(board) == -MATE_SCORE


def test_stalemate():

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    assert board.is_stalemate()

    assert Evaluator.evaluate(board) == 0


def test_insufficient_material():

    board = chess.Board(
        "4k3/8/8/8/8/8/8/4K3 w - - 0 1"
    )

    assert Evaluator.evaluate(board) == 0


def test_evaluation_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()

    original_moves = list(board.move_stack)

    Evaluator.evaluate(board)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
