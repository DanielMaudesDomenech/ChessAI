import chess
import pytest

from PySide6.QtCore import (
    QCoreApplication,
    QEventLoop,
    QTimer
)

from gui.engine_worker import EngineWorker


@pytest.fixture(scope="module")
def qt_app():

    app = QCoreApplication.instance()

    if app is None:

        app = QCoreApplication([])

    return app


def execute_worker(worker):

    results = []
    errors = []
    iterations = []

    loop = QEventLoop()

    timer = QTimer()
    timer.setSingleShot(True)

    worker.result_ready.connect(
        lambda search_id, result:
        results.append((search_id, result))
    )

    worker.iteration_ready.connect(
        lambda search_id, result:
        iterations.append((search_id, result))
    )

    worker.error_occurred.connect(
        lambda search_id, message:
        errors.append((search_id, message))
    )

    worker.finished.connect(
        loop.quit
    )

    timer.timeout.connect(
        loop.quit
    )

    timer.start(5000)

    worker.start()

    loop.exec()

    timer.stop()

    # Garantizar la finalizacion del hilo
    if worker.isRunning():

        worker.cancel()

    assert worker.wait(3000)

    QCoreApplication.processEvents()

    return results, errors, iterations


def test_worker_result(qt_app):

    board = chess.Board()

    worker = EngineWorker(
        board,
        search_id=1,
        time_limit=1,
        max_depth=1
    )

    results, errors, iterations = (
        execute_worker(worker)
    )

    assert errors == []

    assert len(results) == 1

    search_id, result = results[0]

    assert search_id == 1

    assert result.depth == 1

    assert result.move in board.legal_moves


def test_worker_iterations(qt_app):

    worker = EngineWorker(
        chess.Board(),
        search_id=2,
        time_limit=None,
        max_depth=2
    )

    results, errors, iterations = (
        execute_worker(worker)
    )

    assert errors == []

    assert len(results) == 1

    assert [
        result.depth
        for _, result in iterations
    ] == [1, 2]


def test_worker_cancellation(qt_app):

    worker = EngineWorker(
        chess.Board(),
        search_id=3,
        time_limit=10
    )

    worker.cancel()

    results, errors, iterations = (
        execute_worker(worker)
    )

    assert errors == []

    assert len(results) == 1

    _, result = results[0]

    assert result.stop_reason == "cancelled"

    assert result.depth == 0

    assert iterations == []


def test_worker_board_copy(qt_app):

    board = chess.Board()

    worker = EngineWorker(
        board,
        search_id=4,
        time_limit=1,
        max_depth=1
    )

    board.push_uci("e2e4")

    assert (
        worker.board.fen()
        == chess.STARTING_FEN
    )


def test_worker_preserves_board(qt_app):

    board = chess.Board()

    board.push_uci("e2e4")

    original_fen = board.fen()

    original_moves = list(
        board.move_stack
    )

    worker = EngineWorker(
        board,
        time_limit=None,
        max_depth=2
    )

    results, errors, iterations = (
        execute_worker(worker)
    )

    assert errors == []

    assert len(results) == 1

    assert board.fen() == original_fen

    assert board.move_stack == original_moves


def test_worker_error_signal(qt_app):

    worker = EngineWorker(
        chess.Board(),
        search_id=5,
        time_limit=-1
    )

    results, errors, iterations = (
        execute_worker(worker)
    )

    assert results == []

    assert len(errors) == 1

    search_id, message = errors[0]

    assert search_id == 5

    assert "ValueError" in message
