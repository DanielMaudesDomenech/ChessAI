import chess
import multiprocessing as mp

from threading import Event
from time import monotonic

from PySide6.QtCore import QThread, Signal

from engine.process_search import run_engine_search


class EngineWorker(QThread):

    iteration_ready = Signal(int, object)
    result_ready = Signal(int, object)
    error_occurred = Signal(int, str)

    def __init__(
        self,
        board: chess.Board,
        search_id: int = 0,
        time_limit: float = 3.0,
        max_depth: int = 64,
        parent=None
    ):

        super().__init__(parent)

        self.board = board.copy()

        self.search_id = search_id
        self.time_limit = time_limit
        self.max_depth = max_depth

        self.cancel_event = Event()

    def cancel(self):

        self.cancel_event.set()

    def run(self):

        context = mp.get_context("spawn")

        process = None
        receiver = None
        sender = None
        received_result = False

        try:

            process_cancel = context.Event()

            receiver, sender = context.Pipe(
                duplex=False
            )

            process = context.Process(
                target=run_engine_search,
                args=(
                    self.board,
                    self.time_limit,
                    self.max_depth,
                    process_cancel,
                    sender
                ),
                daemon=True
            )

            # Respetar cancelaciones anteriores
            # al inicio del proceso
            if self.cancel_event.is_set():

                process_cancel.set()

            process.start()

            sender.close()
            sender = None

            cancellation_time = None

            while True:

                # Comunicar la cancelacion al proceso
                if self.cancel_event.is_set():

                    process_cancel.set()

                    if cancellation_time is None:

                        cancellation_time = monotonic()

                # Recibir resultados sin ocupar la CPU
                if receiver.poll(0.01):

                    try:

                        message, data = receiver.recv()

                    except EOFError:

                        break

                    if message == "iteration":

                        self.iteration_ready.emit(
                            self.search_id,
                            data
                        )

                    elif message == "result":

                        received_result = True

                        self.result_ready.emit(
                            self.search_id,
                            data
                        )

                        break

                    elif message == "error":

                        received_result = True

                        self.error_occurred.emit(
                            self.search_id,
                            data
                        )

                        break

                elif not process.is_alive():

                    break

                # Limite de seguridad al cancelar
                if cancellation_time is not None:

                    if monotonic() - cancellation_time > 2:

                        break

            if (
                not received_result
                and not self.cancel_event.is_set()
            ):

                self.error_occurred.emit(
                    self.search_id,
                    "Engine process exited without a result."
                )

        except Exception as error:

            self.error_occurred.emit(
                self.search_id,
                f"{type(error).__name__}: {error}"
            )

        finally:

            # Garantizar que no quedan procesos activos
            if process is not None:

                if process.pid is not None:

                    process.join(timeout=0.2)

                    if process.is_alive():

                        process.terminate()
                        process.join(timeout=0.2)

                    if process.is_alive():

                        process.kill()
                        process.join()

                process.close()

            if receiver is not None:

                receiver.close()

            if sender is not None:

                sender.close()
