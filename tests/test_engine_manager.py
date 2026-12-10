from threading import Event

import chess
import chess.engine
import pytest

from engine.engine_interface import (
    EngineInfo,
    EngineResult
)

from engine.engine_manager import EngineManager
from engine.alpha_beta_adapter import AlphaBetaAdapter
from engine.uci_adapter import UCIAdapter
from engine.timed_search import TimedSearchEngine
from engine.evaluation import MATE_SCORE


def test_native_engine_available():

    assert EngineManager.is_available(
        "alpha_beta"
    )


def test_create_native_engine():

    engine = EngineManager.create_engine(
        "alpha_beta"
    )

    assert isinstance(
        engine,
        AlphaBetaAdapter
    )


def test_engine_list():

    engines = EngineManager.get_engines()

    assert any(
        engine.engine_id == "alpha_beta"
        for engine in engines
    )


def test_unknown_engine():

    with pytest.raises(ValueError):

        EngineManager.create_engine(
            "unknown"
        )


def test_native_search():

    board = chess.Board()

    engine = EngineManager.create_engine(
        "alpha_beta"
    )

    result = engine.search(
        board,
        max_depth=2
    )

    assert isinstance(
        result,
        EngineResult
    )

    assert result.move in board.legal_moves

    assert result.depth == 2

    assert result.nodes > 0


def test_native_equivalence():

    board = chess.Board()

    original = TimedSearchEngine().search(
        board,
        max_depth=2
    )

    adapted = EngineManager.create_engine(
        "alpha_beta"
    ).search(
        board,
        max_depth=2
    )

    assert adapted.move == original.move

    assert adapted.score == original.score

    assert adapted.nodes == original.nodes


def test_board_preserved():

    board = chess.Board()

    original = board.fen()

    engine = EngineManager.create_engine(
        "alpha_beta"
    )

    engine.search(
        board,
        max_depth=2
    )

    assert board.fen() == original


def test_iterations():

    engine = EngineManager.create_engine(
        "alpha_beta"
    )

    results = []

    engine.search(
        chess.Board(),
        max_depth=2,
        on_iteration=results.append
    )

    assert len(results) == 2

    assert results[1].nodes > results[0].nodes


def test_cancel():

    event = Event()

    event.set()

    engine = EngineManager.create_engine(
        "alpha_beta"
    )

    result = engine.search(
        chess.Board(),
        cancel_event=event
    )

    assert result.stop_reason == "cancelled"


def create_uci_adapter():

    return UCIAdapter(
        info=EngineInfo(
            engine_id="test",
            name="Test",
            algorithm="UCI",
            color="#FFFFFF",
            external=True
        ),
        executable="unused"
    )


def test_white_centipawns():

    adapter = create_uci_adapter()

    score = chess.engine.PovScore(
        chess.engine.Cp(100),
        chess.WHITE
    )

    assert adapter.convert_score(score) == 100


def test_black_centipawns():

    adapter = create_uci_adapter()

    score = chess.engine.PovScore(
        chess.engine.Cp(100),
        chess.BLACK
    )

    assert adapter.convert_score(score) == -100


def test_mate_score():

    adapter = create_uci_adapter()

    score = chess.engine.PovScore(
        chess.engine.Mate(1),
        chess.WHITE
    )

    assert adapter.convert_score(
        score
    ) == MATE_SCORE - 1


def test_terminal_position():

    adapter = create_uci_adapter()

    board = chess.Board(
        "7k/6Q1/6K1/8/8/8/8/8 b - - 0 1"
    )

    result = adapter.search(board)

    assert result.move is None

    assert result.score == MATE_SCORE

    assert result.stop_reason == "game_over"


def test_optional_metrics():

    result = EngineResult(
        engine_id="test",
        move=None,
        score=None,
        elapsed_time=1.0
    )

    assert result.nps is None

    assert result.depth is None

    assert result.simulations is None


@pytest.mark.skipif(
    not EngineManager.is_available("stockfish"),
    reason="Stockfish not installed"
)
def test_stockfish_search():

    board = chess.Board()

    engine = EngineManager.create_engine(
        "stockfish"
    )

    result = engine.search(
        board,
        time_limit=0.5
    )

    assert result.engine_id == "stockfish"

    assert result.move in board.legal_moves

    assert result.score is not None

    assert result.nodes > 0