import chess
import pytest

from engine.quiescence import QuiescenceSearch
from engine.alpha_beta import AlphaBetaEngine
from engine.evaluation import Evaluator, MATE_SCORE
from engine.positional_evaluation import PositionalEvaluator


@pytest.fixture
def quiescence():

    return QuiescenceSearch()


def test_initial_position(quiescence):

    board = chess.Board()

    score = quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert score == 0
    assert quiescence.nodes == 1


def test_only_tactical_moves(quiescence):

    board = chess.Board(
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1"
    )

    moves = quiescence.get_moves(board)

    assert moves == [
        chess.Move.from_uci("e4d5")
    ]


def test_white_capture(quiescence):

    board = chess.Board(
        "4k3/8/8/3q4/4P3/8/8/4K3 w - - 0 1"
    )

    score = quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert score == 100


def test_black_capture(quiescence):

    board = chess.Board(
        "4k3/8/8/4p3/3Q4/8/8/4K3 b - - 0 1"
    )

    score = quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert score == -100


# Detectar una recaptura mas alla del horizonte
def test_recapture(quiescence):

    board = chess.Board(
        "7k/8/4p3/3Q4/8/8/8/K7 b - - 0 1"
    )

    static_score = Evaluator.evaluate(board)

    tactical_score = quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert static_score == 800
    assert tactical_score == -100


# Considerar todas las respuestas cuando hay jaque
def test_check_evasions(quiescence):

    board = chess.Board(
        "4k3/8/8/8/8/8/4r3/4K3 w - - 0 1"
    )

    assert board.is_check()

    moves = quiescence.get_moves(board)

    assert set(moves) == set(board.legal_moves)


# Comprobar que se consideran promociones
def test_promotions(quiescence):

    board = chess.Board(
        "4k3/P7/8/8/8/8/8/4K3 w - - 0 1"
    )

    moves = quiescence.get_moves(board)

    assert len(moves) == 4

    assert all(
        move.promotion is not None
        for move in moves
    )


def test_stand_pat(quiescence):

    board = chess.Board()

    score = quiescence.search(
        board,
        float("-inf"),
        -100
    )

    assert score == 0
    assert quiescence.cutoffs == 1


def test_checkmate(quiescence):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    score = quiescence.search(
        board,
        float("-inf"),
        float("inf"),
        ply=3
    )

    assert score == MATE_SCORE - 3


def test_stalemate(quiescence):

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    score = quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert score == 0


def test_preserves_board(quiescence):

    board = chess.Board(
        "7k/8/4p3/3Q4/8/8/8/K7 b - - 0 1"
    )

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    quiescence.search(
        board,
        float("-inf"),
        float("inf")
    )

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


# Detectar una captura desfavorable
def test_horizon_effect():

    board = chess.Board(
        "7k/8/4p3/3r4/8/8/8/K2Q4 w - - 0 1"
    )

    original = AlphaBetaEngine(
        evaluator=Evaluator
    )

    improved = AlphaBetaEngine(
        evaluator=Evaluator,
        use_move_ordering=True,
        use_quiescence=True
    )

    original_result = original.search(
        board,
        depth=1
    )

    improved_result = improved.search(
        board,
        depth=1
    )

    bad_capture = chess.Move.from_uci("d1d5")

    assert original_result.move == bad_capture
    assert improved_result.move != bad_capture

    assert improved_result.score < original_result.score


@pytest.mark.parametrize(
    "enabled",
    [False, True]
)
def test_engine_integration(enabled):

    board = chess.Board()

    engine = AlphaBetaEngine(
        evaluator=PositionalEvaluator,
        use_move_ordering=True,
        use_quiescence=enabled
    )

    result = engine.search(
        board,
        depth=2
    )

    assert result.move in board.legal_moves
    assert result.nodes > 0

    if enabled:

        assert engine.qnodes > 0
        assert engine.qnodes <= result.nodes

    else:

        assert engine.qnodes == 0


def test_counter_reset():

    board = chess.Board()

    engine = AlphaBetaEngine(
        use_quiescence=True
    )

    first = engine.search(board, depth=2)

    first_qnodes = engine.qnodes

    second = engine.search(board, depth=2)

    assert first.nodes == second.nodes
    assert engine.qnodes == first_qnodes


@pytest.mark.parametrize("depth", [0, -1])
def test_invalid_quiescence_depth(depth):

    with pytest.raises(ValueError):

        QuiescenceSearch(
            max_depth=depth
        )
