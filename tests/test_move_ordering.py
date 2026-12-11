import chess
import pytest

from engine.move_ordering import MoveOrdering
from engine.alpha_beta import AlphaBetaEngine
from engine.minimax import MinimaxEngine
from engine.evaluation import Evaluator
from engine.positional_evaluation import PositionalEvaluator


# Comprobar que no se pierden movimientos legales
def test_all_legal_moves():

    board = chess.Board()

    ordered = MoveOrdering.order_moves(board)

    original = list(board.legal_moves)

    assert len(ordered) == len(original)
    assert set(ordered) == set(original)


# Comprobar que una captura tiene prioridad
def test_capture_priority():

    board = chess.Board(
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1"
    )

    moves = MoveOrdering.order_moves(board)

    assert moves[0] == chess.Move.from_uci(
        "e4d5"
    )


# Priorizar la captura de piezas mas valiosas
def test_most_valuable_victim():

    board = chess.Board(
        "4k3/8/8/3q1r2/4P3/8/8/4K3 w - - 0 1"
    )

    queen_capture = chess.Move.from_uci("e4d5")
    rook_capture = chess.Move.from_uci("e4f5")

    assert queen_capture in board.legal_moves
    assert rook_capture in board.legal_moves

    assert (
        MoveOrdering.score_move(board, queen_capture)
        > MoveOrdering.score_move(board, rook_capture)
    )


# Priorizar al atacante menos valioso
def test_least_valuable_attacker():

    board = chess.Board(
        "4k3/8/8/3q4/4P3/5N2/8/4K3 w - - 0 1"
    )

    pawn_capture = chess.Move.from_uci("e4d5")
    knight_capture = chess.Move.from_uci("f3d4")

    # Situar el caballo en f4 para capturar d5
    board.remove_piece_at(chess.F3)
    board.set_piece_at(
        chess.F4,
        chess.Piece(chess.KNIGHT, chess.WHITE)
    )

    knight_capture = chess.Move.from_uci("f4d5")

    assert pawn_capture in board.legal_moves
    assert knight_capture in board.legal_moves

    assert (
        MoveOrdering.score_move(board, pawn_capture)
        > MoveOrdering.score_move(board, knight_capture)
    )


# Comprobar la captura al paso
def test_en_passant():

    board = chess.Board()

    for move in [
        "e2e4",
        "a7a6",
        "e4e5",
        "d7d5"
    ]:

        board.push_uci(move)

    move = chess.Move.from_uci("e5d6")

    assert board.is_en_passant(move)

    assert (
        MoveOrdering.score_move(board, move)
        >= MoveOrdering.CAPTURE_BONUS
    )


# Priorizar promociones
def test_promotion_priority():

    board = chess.Board(
        "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    )

    moves = MoveOrdering.order_moves(board)

    assert moves[0] == chess.Move.from_uci(
        "a7a8q"
    )


# Priorizar movimientos que provocan jaque
def test_check_priority():

    board = chess.Board(
        "4k3/8/8/8/8/8/R7/4K3 w - - 0 1"
    )

    check_move = chess.Move.from_uci("a2a8")
    quiet_move = chess.Move.from_uci("a2a3")

    assert board.gives_check(check_move)
    assert not board.gives_check(quiet_move)

    assert (
        MoveOrdering.score_move(board, check_move)
        > MoveOrdering.score_move(board, quiet_move)
    )


# Comprobar que ordenar no modifica el tablero
def test_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    MoveOrdering.order_moves(board)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


# Comprobar la activacion de la ordenacion
def test_move_ordering_configuration():

    original = AlphaBetaEngine()

    optimized = AlphaBetaEngine(
        use_move_ordering=True
    )

    assert not original.use_move_ordering
    assert optimized.use_move_ordering


# Comparar las evaluaciones de ambos algoritmos
@pytest.mark.parametrize(
    "evaluator",
    [Evaluator, PositionalEvaluator]
)
@pytest.mark.parametrize(
    "fen",
    [
        chess.STARTING_FEN,
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1",
        "4k3/8/8/4p3/3Q4/8/8/4K3 b - - 0 1",
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    ]
)
def test_same_score(evaluator, fen):

    board = chess.Board(fen)

    original = MinimaxEngine(
        evaluator=evaluator
    )

    optimized = AlphaBetaEngine(
        evaluator=evaluator,
        use_move_ordering=True
    )

    result_original = original.search(
        board,
        depth=3
    )

    result_optimized = optimized.search(
        board,
        depth=3
    )

    assert (
        result_original.score
        == result_optimized.score
    )

    assert result_optimized.move in board.legal_moves


# Comprobar que la ordenacion no modifica la partida
def test_search_preserves_board():

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine = AlphaBetaEngine(
        evaluator=PositionalEvaluator,
        use_move_ordering=True
    )

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves
