import chess
import pytest

from engine.minimax import MinimaxEngine
from engine.evaluation import MATE_SCORE


@pytest.fixture
def engine():

    return MinimaxEngine()


# Comprobar que devuelve un movimiento legal
def test_legal_move(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=1
    )

    assert result.move is not None
    assert result.move in board.legal_moves


# Comprobar la evaluación inicial
def test_initial_score(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=1
    )

    assert result.score == 0


# Encontrar una captura favorable para las blancas
def test_white_capture(engine):

    board = chess.Board(
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1"
    )

    result = engine.search(
        board,
        depth=1
    )

    assert result.move == chess.Move.from_uci(
        "e4d5"
    )

    assert result.score == 100


# Encontrar una captura favorable para las negras
def test_black_capture(engine):

    board = chess.Board(
        "4k3/8/8/4p3/3Q4/8/8/4K3 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=1
    )

    assert result.move == chess.Move.from_uci(
        "e5d4"
    )

    assert result.score == -100


# Encontrar un mate blanco en una jugada
def test_white_mate_in_one(engine):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    result = engine.search(
        board,
        depth=1
    )

    assert result.move is not None

    board.push(result.move)

    assert board.is_checkmate()

    assert result.score == MATE_SCORE - 1


# Encontrar un mate negro en una jugada
def test_black_mate_in_one(engine):

    board = chess.Board()

    board.push_uci("f2f3")
    board.push_uci("e7e5")
    board.push_uci("g2g4")

    result = engine.search(
        board,
        depth=1
    )

    assert result.move == chess.Move.from_uci(
        "d8h4"
    )

    assert result.score == -MATE_SCORE + 1


# Comprobar una posición de jaque mate
def test_terminal_position(engine):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=3
    )

    assert result.move is None
    assert result.score == MATE_SCORE


# Comprobar una posición de tablas
def test_stalemate(engine):

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=3
    )

    assert result.move is None
    assert result.score == 0


# Comprobar que la búsqueda no modifica la partida
def test_search_preserves_board(engine):

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()

    original_moves = list(
        board.move_stack
    )

    engine.search(
        board,
        depth=2
    )

    assert board.fen() == original_fen

    assert board.move_stack == original_moves


# Comprobar el número de nodos a profundidad 1
def test_nodes_depth_one(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=1
    )

    # Posición inicial + 20 movimientos
    assert result.nodes == 21


# Comprobar el número de nodos a profundidad 2
def test_nodes_depth_two(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=2
    )

    # 1 + 20 + 400 posiciones
    assert result.nodes == 421


# Comprobar la información de rendimiento
def test_search_statistics(engine):

    board = chess.Board()

    result = engine.search(
        board,
        depth=2
    )

    assert result.depth == 2
    assert result.nodes > 0
    assert result.elapsed_time >= 0


# Comprobar profundidades incorrectas
@pytest.mark.parametrize(
    "depth",
    [0, -1, -5]
)
def test_invalid_depth(engine, depth):

    board = chess.Board()

    with pytest.raises(ValueError):

        engine.search(
            board,
            depth=depth
        )


# Comprobar que el contador se reinicia
def test_node_counter_reset(engine):

    board = chess.Board()

    first = engine.search(
        board,
        depth=1
    )

    second = engine.search(
        board,
        depth=1
    )

    assert first.nodes == second.nodes
    assert second.nodes == 21
