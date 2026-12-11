import os

from engine.engine_manager import EngineManager
from engine.uci_adapter import UCIAdapter


def run_engine_session(
    engine_id,
    connection,
    cancel_event
):

    engine = None

    search_id = None

    try:

        # Independent process group on Linux.
        # Allows cleanup of external UCI processes.
        if os.name == "posix":

            os.setsid()

        engine = EngineManager.create_engine(
            engine_id
        )

        if isinstance(engine, UCIAdapter):

            engine.persistent = True

            engine.open()

        connection.send(
            ("ready", None, None)
        )

        while True:

            try:

                command, payload = connection.recv()

            except EOFError:

                break

            if command == "close":

                break

            if command != "search":

                continue

            (
                search_id,
                board,
                time_limit,
                max_depth
            ) = payload

            def on_iteration(result):

                connection.send(
                    (
                        "iteration",
                        search_id,
                        result
                    )
                )

            try:

                result = engine.search(
                    board,
                    time_limit=time_limit,
                    max_depth=max_depth,
                    cancel_event=cancel_event,
                    on_iteration=on_iteration
                )

                connection.send(
                    (
                        "result",
                        search_id,
                        result
                    )
                )

            except Exception as error:

                connection.send(
                    (
                        "error",
                        search_id,
                        f"{type(error).__name__}: {error}"
                    )
                )

                # Restart the session after a fatal
                # engine error instead of reusing it.
                break

            search_id = None

    except Exception as error:

        try:

            connection.send(
                (
                    "error",
                    search_id,
                    f"{type(error).__name__}: {error}"
                )
            )

        except (BrokenPipeError, OSError):

            pass

    finally:

        try:

            if isinstance(engine, UCIAdapter):

                engine.close()

        finally:

            connection.close()