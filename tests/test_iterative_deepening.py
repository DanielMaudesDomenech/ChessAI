import chess
import pytest

from engine.alpha_beta import AlphaBetaEngine
from engine.iterative_deepening import (
    IterativeDeepeningEngine,
    IterativeSearchResult
)
from engine.evaluation import Evaluator, MATE_SCORE
from engine.tapered_evaluation import TaperedEvaluator


@pytest.fixture
def engine():

    return IterativeDeepeningEngine()


def test_legal_move(engine):

    board = chess.Board()

    result = engine.search(board, depth=3)

    assert result.move in board.legal_moves


def test_result_type(engine):

    result = engine.search(
        chess.Board(),
        depth=1
    )

    assert isinstance(
        result,
        IterativeSearchResult
    )


def test_iterations(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    assert len(result.iterations) == 3

    assert [
        iteration.depth
        for iteration in result.iterations
    ] == [1, 2, 3]


def test_final_depth(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    assert result.depth == 3


def test_final_result(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    final = result.iterations[-1]

    assert result.move == final.move
    assert result.score == final.score
    assert result.depth == final.depth


def test_total_nodes(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    expected = sum(
        iteration.nodes
        for iteration in result.iterations
    )

    assert result.nodes == expected


def test_total_time(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    expected = sum(
        iteration.elapsed_time
        for iteration in result.iterations
    )

    assert result.elapsed_time >= expected


@pytest.mark.parametrize("depth", [1, 2, 3, 4])
def test_same_score_as_fixed_depth(depth):

    board = chess.Board()

    fixed = AlphaBetaEngine(
        evaluator=TaperedEvaluator,
        use_move_ordering=True,
        use_quiescence=True,
        use_transposition_table=True,
        use_incremental_hashing=True
    )

    iterative = IterativeDeepeningEngine()

    first = fixed.search(board, depth=depth)

    second = iterative.search(board, depth=depth)

    assert first.score == second.score

    assert second.move in board.legal_moves


def test_preferred_move():

    board = chess.Board()

    engine = AlphaBetaEngine(
        evaluator=Evaluator
    )

    preferred = chess.Move.from_uci("e2e4")

    result = engine.search(
        board,
        depth=1,
        preferred_move=preferred
    )

    assert result.move == preferred


def test_illegal_preferred_move():

    board = chess.Board()

    engine = AlphaBetaEngine()

    preferred = chess.Move.from_uci("e2e5")

    result = engine.search(
        board,
        depth=1,
        preferred_move=preferred
    )

    assert result.move in board.legal_moves


def test_table_is_preserved():

    board = chess.Board()

    engine = AlphaBetaEngine(
        use_transposition_table=True
    )

    engine.search(board, depth=1)

    previous_stores = engine.tt.stores

    engine.search(
        board,
        depth=2,
        clear_tt=False
    )

    assert engine.tt.stores > previous_stores
    assert engine.tt.hits > 0


def test_table_reuse(engine):

    result = engine.search(
        chess.Board(),
        depth=3
    )

    assert result.tt_hits > 0
    assert len(engine.engine.tt) > 0


def test_custom_engine():

    custom = AlphaBetaEngine(
        evaluator=Evaluator
    )

    engine = IterativeDeepeningEngine(custom)

    assert engine.engine is custom

    result = engine.search(
        chess.Board(),
        depth=2
    )

    assert result.score == 0


def test_mate_in_one(engine):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    result = engine.search(
        board,
        depth=3
    )

    assert result.score == MATE_SCORE - 1

    board.push(result.move)

    assert board.is_checkmate()


def test_terminal_position(engine):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=4
    )

    assert result.move is None
    assert result.score == MATE_SCORE
    assert len(result.iterations) == 1


def test_stalemate(engine):

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(
        board,
        depth=4
    )

    assert result.move is None
    assert result.score == 0


def test_preserves_board(engine):

    board = chess.Board()

    board.push_uci("e2e4")
    board.push_uci("e7e5")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine.search(board, depth=3)

    assert board.fen() == original_fen
    assert board.move_stack == original_moves


def test_repeated_search(engine):

    board = chess.Board()

    first = engine.search(board, depth=3)
    second = engine.search(board, depth=3)

    assert first.score == second.score
    assert first.move == second.move
    assert first.nodes == second.nodes
    assert first.tt_hits == second.tt_hits


@pytest.mark.parametrize("depth", [0, -1, -5])
def test_invalid_depth(engine, depth):

    with pytest.raises(ValueError):

        engine.search(
            chess.Board(),
            depth=depth
        )
