import chess
import pytest

from engine.minimax import MinimaxEngine
from engine.alpha_beta import AlphaBetaEngine

from engine.evaluation import Evaluator, MATE_SCORE
from engine.positional_evaluation import PositionalEvaluator


ENGINES = [
    MinimaxEngine,
    AlphaBetaEngine
]

EVALUATORS = [
    Evaluator,
    PositionalEvaluator
]


# Comprobar el evaluador por defecto
@pytest.mark.parametrize("engine_class", ENGINES)
def test_default_evaluator(engine_class):

    engine = engine_class()

    assert engine.evaluator is Evaluator


# Comprobar la inyección del evaluador
@pytest.mark.parametrize("engine_class", ENGINES)
def test_custom_evaluator(engine_class):

    engine = engine_class(
        evaluator=PositionalEvaluator
    )

    assert engine.evaluator is PositionalEvaluator


# Comprobar todas las combinaciones
@pytest.mark.parametrize("engine_class", ENGINES)
@pytest.mark.parametrize("evaluator", EVALUATORS)
def test_legal_move(engine_class, evaluator):

    board = chess.Board()

    engine = engine_class(
        evaluator=evaluator
    )

    result = engine.search(
        board,
        depth=2
    )

    assert result.move is not None

    assert result.move in board.legal_moves


# Comparar ambos motores con cada evaluador
@pytest.mark.parametrize("evaluator", EVALUATORS)
@pytest.mark.parametrize("depth", [1, 2, 3])
def test_same_score(evaluator, depth):

    board = chess.Board()

    minimax = MinimaxEngine(
        evaluator=evaluator
    )

    alpha_beta = AlphaBetaEngine(
        evaluator=evaluator
    )

    result_mm = minimax.search(
        board,
        depth=depth
    )

    result_ab = alpha_beta.search(
        board,
        depth=depth
    )

    assert result_mm.score == result_ab.score


# Comprobar la mejora en la posición inicial
@pytest.mark.parametrize("engine_class", ENGINES)
def test_positional_opening(engine_class):

    board = chess.Board()

    engine = engine_class(
        evaluator=PositionalEvaluator
    )

    result = engine.search(
        board,
        depth=1
    )

    preferred_moves = [
        chess.Move.from_uci("g1f3"),
        chess.Move.from_uci("b1c3")
    ]

    assert result.move in preferred_moves

    assert result.score == 50


# Comprobar que se conserva el tablero
@pytest.mark.parametrize("engine_class", ENGINES)
@pytest.mark.parametrize("evaluator", EVALUATORS)
def test_preserves_board(engine_class, evaluator):

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine = engine_class(
        evaluator=evaluator
    )

    engine.search(board, depth=2)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


# Comprobar mates con cualquier evaluador
@pytest.mark.parametrize("engine_class", ENGINES)
@pytest.mark.parametrize("evaluator", EVALUATORS)
def test_mate_in_one(engine_class, evaluator):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    engine = engine_class(
        evaluator=evaluator
    )

    result = engine.search(
        board,
        depth=1
    )

    assert result.move is not None

    board.push(result.move)

    assert board.is_checkmate()

    assert result.score == MATE_SCORE - 1


# Evaluador artificial para comprobar la inyección
class ConstantEvaluator:

    @staticmethod
    def evaluate(board):

        return 42


@pytest.mark.parametrize("engine_class", ENGINES)
def test_evaluator_is_used(engine_class):

    board = chess.Board()

    engine = engine_class(
        evaluator=ConstantEvaluator
    )

    result = engine.search(
        board,
        depth=2
    )

    assert result.score == 42
