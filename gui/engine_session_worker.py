import os
import signal
import multiprocessing as mp

from queue import Queue, Empty
from threading import Event, Lock
from time import monotonic

from PySide6.QtCore import QThread, Signal

from engine.engine_session import (
    run_engine_session
)


class EngineSessionWorker(QThread):

    ready = Signal(str)

    iteration_ready = Signal(int, object)
    result_ready = Signal(int, object)

    search_finished = Signal(int)

    error_occurred = Signal(object, str)

    def __init__(self, engine_id, parent=None):

        super().__init__(parent)

        self.engine_id = engine_id

        self.commands = Queue()

        self.close_event = Event()

        self.lock = Lock()

        self.process_cancel = None

        self.cancelled_ids = set()

        self.active_search_id = None

    def submit(
        self,
        search_id,
        board,
        time_limit,
        max_depth=64
    ):

        if self.close_event.is_set():

            return False

        self.commands.put(
            (
                search_id,
                board.copy(),
                time_limit,
                max_depth
            )
        )

        return True

    def cancel(self, search_id):

        with self.lock:

            self.cancelled_ids.add(search_id)

            if self.active_search_id == search_id:

                if self.process_cancel is not None:

                    self.process_cancel.set()

    def close_session(self):

        self.close_event.set()

        with self.lock:

            if self.process_cancel is not None:

                self.process_cancel.set()

    @staticmethod
    def terminate_process(process):

        if process.pid is None:
            return

        process.join(timeout=0.2)

        if not process.is_alive():
            return

        if os.name == "posix":

            try:

                if os.getpgid(process.pid) == process.pid:

                    os.killpg(
                        process.pid,
                        signal.SIGTERM
                    )

                else:

                    process.terminate()

            except ProcessLookupError:

                pass

        else:

            process.terminate()

        process.join(timeout=0.5)

        if process.is_alive():

            if os.name == "posix":

                try:

                    if os.getpgid(process.pid) == process.pid:

                        os.killpg(
                            process.pid,
                            signal.SIGKILL
                        )

                    else:

                        process.kill()

                except ProcessLookupError:

                    pass

            else:

                process.kill()

            process.join(timeout=0.5)

    def run(self):

        context = mp.get_context("spawn")

        process = None

        connection = None
        child_connection = None

        active = None

        error_reported = False

        close_started = None
        cancel_started = None

        initialized = False

        close_sent = False

        try:

            self.process_cancel = context.Event()

            connection, child_connection = (
                context.Pipe()
            )

            process = context.Process(
                target=run_engine_session,
                args=(
                    self.engine_id,
                    child_connection,
                    self.process_cancel
                ),
                daemon=True
            )

            process.start()

            child_connection.close()

            child_connection = None

            startup_time = monotonic()

            while True:

                now = monotonic()

                closing = (
                    self.close_event.is_set()
                )

                if closing:

                    if close_started is None:

                        close_started = now

                    self.process_cancel.set()

                    if (
                        initialized
                        and active is None
                        and not close_sent
                    ):

                        connection.send(
                            ("close", None)
                        )

                        close_sent = True

                    if now - close_started > 4.0:

                        break

                if (
                    not initialized
                    and now - startup_time > 20.0
                ):

                    raise TimeoutError(
                        "Engine initialization timed out"
                    )

                if (
                    initialized
                    and active is None
                    and not closing
                ):

                    try:

                        job = self.commands.get_nowait()

                    except Empty:

                        job = None

                    if job is not None:

                        search_id = job[0]

                        with self.lock:

                            cancelled = (
                                search_id
                                in self.cancelled_ids
                            )

                            if cancelled:

                                self.cancelled_ids.discard(
                                    search_id
                                )

                            else:

                                self.process_cancel.clear()

                                self.active_search_id = (
                                    search_id
                                )

                                active = search_id

                        if cancelled:

                            self.search_finished.emit(
                                search_id
                            )

                        else:

                            cancel_started = None

                            connection.send(
                                ("search", job)
                            )

                if active is not None:

                    if self.process_cancel.is_set():

                        if cancel_started is None:

                            cancel_started = now

                        elif now - cancel_started > 5.0:

                            raise TimeoutError(
                                "Engine cancellation timed out"
                            )

                if connection.poll(0.01):

                    try:

                        message, search_id, data = (
                            connection.recv()
                        )

                    except EOFError:

                        break

                    if message == "ready":

                        initialized = True

                        if not closing:

                            self.ready.emit(
                                self.engine_id
                            )

                    elif message == "iteration":

                        self.iteration_ready.emit(
                            search_id, data
                        )

                    elif message == "result":

                        self.result_ready.emit(
                            search_id, data
                        )

                        with self.lock:

                            self.cancelled_ids.discard(
                                search_id
                            )

                            self.active_search_id = None

                        active = None

                        self.search_finished.emit(
                            search_id
                        )

                    elif message == "error":

                        error_reported = True

                        self.error_occurred.emit(
                            search_id, data
                        )

                        break

                elif not process.is_alive():

                    break

            if (
                not self.close_event.is_set()
                and not error_reported
            ):

                self.error_occurred.emit(
                    active,
                    "Engine session exited"
                )

        except Exception as error:

            if not self.close_event.is_set():

                self.error_occurred.emit(
                    active,
                    f"{type(error).__name__}: {error}"
                )

        finally:

            if process is not None:

                self.terminate_process(process)

                if not process.is_alive():

                    process.close()

            if connection is not None:

                connection.close()

            if child_connection is not None:

                child_connection.close()