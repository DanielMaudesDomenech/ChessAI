import multiprocessing as mp

from threading import Event

import chess
import pytest

from engine.engine_manager import EngineManager
from engine.engine_session import run_engine_session


class SessionHelper:

    def __init__(self, engine_id):

        context = mp.get_context("spawn")

        self.cancel_event = context.Event()

        self.connection, child = context.Pipe()

        self.process = context.Process(
            target=run_engine_session,
            args=(
                engine_id,
                child,
                self.cancel_event
            ),
            daemon=True
        )

        self.process.start()

        child.close()

    def receive(self, timeout=25):

        assert self.connection.poll(timeout)

        return self.connection.recv()

    def wait_ready(self):

        message, _, data = self.receive()

        assert message == "ready", data

    def search(
        self,
        search_id,
        board,
        max_depth=2,
        time_limit=None
    ):

        self.cancel_event.clear()

        self.connection.send(
            (
                "search",
                (
                    search_id,
                    board,
                    time_limit,
                    max_depth
                )
            )
        )

        while True:

            message, received_id, data = (
                self.receive()
            )

            assert received_id == search_id

            if message == "error":

                pytest.fail(data)

            if message == "result":

                return data

    def close(self):

        try:

            if self.process.is_alive():

                self.cancel_event.set()

                self.connection.send(
                    ("close", None)
                )

                self.process.join(timeout=5)

            if self.process.is_alive():

                self.process.terminate()

                self.process.join(timeout=2)

        finally:

            self.connection.close()


def test_native_session_reuse():

    session = SessionHelper("alpha_beta")

    try:

        session.wait_ready()

        pid = session.process.pid

        board = chess.Board()

        first = session.search(
            1, board
        )

        assert first.move in board.legal_moves

        board.push(first.move)

        second = session.search(
            2, board
        )

        assert second.move in board.legal_moves

        assert session.process.pid == pid

        assert session.process.is_alive()

    finally:

        session.close()


def test_native_session_cancel():

    session = SessionHelper("alpha_beta")

    try:

        session.wait_ready()

        board = chess.Board()

        session.cancel_event.set()

        session.connection.send(
            (
                "search",
                (
                    1,
                    board,
                    5.0,
                    64
                )
            )
        )

        while True:

            message, _, result = (
                session.receive()
            )

            if message == "error":

                pytest.fail(result)

            if message == "result":

                break

        assert result.stop_reason == "cancelled"

        second = session.search(
            2, board
        )

        assert second.move in board.legal_moves

        assert session.process.is_alive()

    finally:

        session.close()


def test_session_close():

    session = SessionHelper("alpha_beta")

    try:

        session.wait_ready()

    finally:

        session.close()

    assert not session.process.is_alive()


@pytest.mark.skipif(
    not EngineManager.is_available("stockfish"),
    reason="Stockfish not installed"
)
def test_stockfish_session_reuse():

    session = SessionHelper("stockfish")

    try:

        session.wait_ready()

        pid = session.process.pid

        board = chess.Board()

        first = session.search(
            1,
            board,
            max_depth=8
        )

        assert first.move in board.legal_moves

        board.push(first.move)

        second = session.search(
            2,
            board,
            max_depth=8
        )

        assert second.move in board.legal_moves

        assert session.process.pid == pid

        assert session.process.is_alive()

    finally:

        session.close()


@pytest.mark.skipif(
    not EngineManager.is_available("stockfish"),
    reason="Stockfish not installed"
)
def test_uci_process_reuse():

    engine = EngineManager.create_engine(
        "stockfish"
    )

    engine.persistent = True

    try:

        engine.open()

        original_process = engine.engine

        board = chess.Board()

        first = engine.search(
            board,
            max_depth=8
        )

        board.push(first.move)

        second = engine.search(
            board,
            max_depth=8
        )

        assert second.move in board.legal_moves

        assert engine.engine is original_process

        assert engine.is_open

    finally:

        engine.close()

    assert not engine.is_open