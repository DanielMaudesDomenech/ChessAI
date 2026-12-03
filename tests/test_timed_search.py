import chess
import pytest

from threading import Event

from engine.timed_search import (
    TimedSearchEngine,
    TimedSearchResult
)

from engine.search_control import (
    SearchControl,
    SearchInterrupted
)

from engine.principal_variation import (
    PrincipalVariationEngine
)

from engine.evaluation import (
    Evaluator,
    MATE_SCORE
)


@pytest.fixture
def engine():

    return TimedSearchEngine()


def test_result_type(engine):

    result = engine.search(
        chess.Board(),
        max_depth=1
    )

    assert isinstance(
        result,
        TimedSearchResult
    )


def test_legal_move(engine):

    board = chess.Board()

    result = engine.search(
        board,
        time_limit=0.1
    )

    assert result.move in board.legal_moves


def test_max_depth(engine):

    result = engine.search(
        chess.Board(),
        max_depth=2
    )

    assert result.depth == 2

    assert result.stop_reason == "max_depth"

    assert result.completed


def test_same_score_as_previous_engine(engine):

    board = chess.Board()

    previous = PrincipalVariationEngine()

    first = previous.search(
        board,
        depth=3
    )

    second = engine.search(
        board,
        max_depth=3
    )

    assert first.score == second.score
    assert first.move == second.move


def test_timeout(engine):

    result = engine.search(
        chess.Board(),
        time_limit=0.1,
        max_depth=64
    )

    assert result.stop_reason == "timeout"

    # Margen para la planificacion del sistema
    assert result.elapsed_time < 1.0

    assert not result.completed


def test_cancel_before_search(engine):

    board = chess.Board()

    event = Event()
    event.set()

    result = engine.search(
        board,
        cancel_event=event
    )

    assert result.stop_reason == "cancelled"

    assert result.depth == 0

    assert result.move in board.legal_moves

    assert result.iterations == []


def test_cancel_after_iteration(engine):

    event = Event()

    def cancel(result):

        event.set()

    result = engine.search(
        chess.Board(),
        max_depth=10,
        cancel_event=event,
        on_iteration=cancel
    )

    assert result.stop_reason == "cancelled"

    assert result.depth == 1

    assert len(result.iterations) == 1


def test_iteration_callback(engine):

    depths = []

    def callback(result):

        depths.append(result.depth)

    engine.search(
        chess.Board(),
        max_depth=3,
        on_iteration=callback
    )

    assert depths == [1, 2, 3]


def test_last_completed_iteration(engine):

    event = Event()

    def callback(result):

        if result.depth == 2:

            event.set()

    result = engine.search(
        chess.Board(),
        max_depth=10,
        cancel_event=event,
        on_iteration=callback
    )

    final = result.iterations[-1]

    assert result.depth == 2

    assert result.move == final.move
    assert result.score == final.score

    assert result.pv[0] == result.move


def test_cancellation_inside_recursion():

    event = Event()

    class CancellingEvaluator:

        @staticmethod
        def evaluate(board):

            if board.move_stack:

                event.set()

            return Evaluator.evaluate(board)

    engine = TimedSearchEngine(
        evaluator=CancellingEvaluator
    )

    board = chess.Board()

    result = engine.search(
        board,
        max_depth=10,
        cancel_event=event
    )

    assert result.stop_reason == "cancelled"

    assert result.depth == 0

    assert board.fen() == chess.STARTING_FEN

    assert engine.engine.incremental_hash.stack == []


def test_preserves_board(engine):

    board = chess.Board()

    board.push_uci("e2e4")
    board.push_uci("e7e5")

    original_fen = board.fen()
    original_moves = list(board.move_stack)

    engine.search(
        board,
        time_limit=0.1
    )

    assert board.fen() == original_fen

    assert board.move_stack == original_moves


def test_legal_principal_variation(engine):

    board = chess.Board()

    result = engine.search(
        board,
        max_depth=3
    )

    temporary = board.copy()

    for move in result.pv:

        assert move in temporary.legal_moves

        temporary.push(move)


def test_statistics(engine):

    result = engine.search(
        chess.Board(),
        max_depth=3
    )

    assert result.nodes > 0

    assert result.nps > 0

    assert result.total_qnodes <= result.nodes

    assert result.nodes == sum(
        item.nodes
        for item in result.iterations
    )


def test_mate_in_one(engine):

    board = chess.Board(
        "7k/8/5KQ1/8/8/8/8/8 w - - 0 1"
    )

    result = engine.search(
        board,
        max_depth=10
    )

    assert result.stop_reason == "mate_found"

    assert result.depth == 1

    assert result.score == MATE_SCORE - 1

    board.push(result.move)

    assert board.is_checkmate()


def test_terminal_position(engine):

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(board)

    assert result.move is None

    assert result.score == MATE_SCORE

    assert result.stop_reason == "game_over"

    assert result.pv == []


def test_stalemate(engine):

    board = chess.Board(
        "7k/5Q2/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = engine.search(board)

    assert result.move is None
    assert result.score == 0

    assert result.stop_reason == "game_over"


def test_reuse_after_cancellation(engine):

    event = Event()
    event.set()

    first = engine.search(
        chess.Board(),
        cancel_event=event
    )

    second = engine.search(
        chess.Board(),
        max_depth=2
    )

    assert first.stop_reason == "cancelled"

    assert second.stop_reason == "max_depth"

    assert second.depth == 2


def test_search_control_cancel():

    control = SearchControl()

    control.cancel()

    with pytest.raises(SearchInterrupted):

        control.check()


def test_search_control_timeout():

    control = SearchControl(time_limit=1)

    control.deadline = 0

    with pytest.raises(SearchInterrupted):

        control.check()


@pytest.mark.parametrize(
    "time_limit",
    [0, -1, float("inf"), float("nan")]
)
def test_invalid_time_limit(engine, time_limit):

    with pytest.raises(ValueError):

        engine.search(
            chess.Board(),
            time_limit=time_limit
        )


@pytest.mark.parametrize(
    "depth",
    [0, -1, -5]
)
def test_invalid_depth(engine, depth):

    with pytest.raises(ValueError):

        engine.search(
            chess.Board(),
            max_depth=depth
        )
