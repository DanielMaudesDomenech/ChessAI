import chess
import pytest

from engine.minimax import MinimaxEngine
from engine.alpha_beta import AlphaBetaEngine
from engine.evaluation import MATE_SCORE


@pytest.fixture
def engine():

    return AlphaBetaEngine()


# Comprobar que devuelve un movimiento legal
def test_legal_move(engine):

    board = chess.Board()

    result = engine.search(board, depth=1)

    assert result.move is not None
    assert result.move in board.legal_moves


# Comparar las evaluaciones de ambos algoritmos
@pytest.mark.parametrize("depth", [1, 2, 3])
def test_same_score_as_minimax(engine, depth):

    board = chess.Board()

    minimax = MinimaxEngine()

    minimax_result = minimax.search(
        board,
        depth=depth
    )

    alpha_beta_result = engine.search(
        board,
        depth=depth
    )

    assert (
        alpha_beta_result.score
        == minimax_result.score
    )


# Comparar diferentes posiciones
@pytest.mark.parametrize(
    "fen",
    [
        chess.STARTING_FEN,
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1",
        "4k3/8/8/4p3/3Q4/8/8/4K3 b - - 0 1",
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    ]
)
def test_different_positions(engine, fen):

    board = chess.Board(fen)

    minimax = MinimaxEngine()

    minimax_result = minimax.search(
        board,
        depth=3
    )

    alpha_beta_result = engine.search(
        board,
        depth=3
    )

    assert (
        alpha_beta_result.score
        == minimax_result.score
    )


# Comprobar que explora menos nodos
def test_node_reduction(engine):

    board = chess.Board()

    minimax = MinimaxEngine()

    minimax_result = minimax.search(
        board,
        depth=3
    )

    alpha_beta_result = engine.search(
        board,
        depth=3
    )

    assert (
        alpha_beta_result.nodes
        < minimax_result.nodes
    )


# Comprobar que se realizan podas
def test_cutoffs(engine):

    board = chess.Board()

    engine.search(board, depth=3)

    assert engine.cutoffs > 0


# Encontrar una captura para las blancas
def test_white_capture(engine):

    board = chess.Board(
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1"
    )

    result = engine.search(board, depth=1)

    assert result.move == chess.Move.from_uci(
        "e4d5"
    )

    assert result.score == 100


# Encontrar una captura para las negras
def test_black_capture(engine):

    board = chess.Board(
        "4k3/8/8/4p3/3Q4/8/8/4K3 b - - 0 1"
    )

    result = engine.search(board, depth=1)

    assert result.move == chess.Move.from_uci(
        "e5d4"
    )

    assert result.score == -100


# Encontrar un mate blanco
def test_white_mate_in_one(engine):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    result = engine.search(board, depth=1)

    assert result.move is not None

    board.push(result.move)

    assert board.is_checkmate()
    assert result.score == MATE_SCORE - 1


# Encontrar un mate negro
def test_black_mate_in_one(engine):

    board = chess.Board()

    board.push_uci("f2f3")
    board.push_uci("e7e5")
    board.push_uci("g2g4")

    result = engine.search(board, depth=1)

    assert result.move == chess.Move.from_uci(
        "d8h4"
    )

    assert result.score == -MATE_SCORE + 1


# Comprobar posiciones terminales
def test_terminal_position(engine):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(board, depth=3)

    assert result.move is None
    assert result.score == MATE_SCORE


# Comprobar tablas
def test_stalemate(engine):

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(board, depth=3)

    assert result.move is None
    assert result.score == 0


# Comprobar que el tablero no se modifica
def test_preserves_board(engine):

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()

    original_moves = list(board.move_stack)

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


# Comprobar profundidades incorrectas
@pytest.mark.parametrize("depth", [0, -1, -5])
def test_invalid_depth(engine, depth):

    board = chess.Board()

    with pytest.raises(ValueError):

        engine.search(board, depth=depth)


# Comprobar el reinicio de los contadores
def test_counters_reset(engine):

    board = chess.Board()

    first = engine.search(board, depth=3)

    first_cutoffs = engine.cutoffs

    second = engine.search(board, depth=3)

    assert first.nodes == second.nodes
    assert first_cutoffs == engine.cutoffs
