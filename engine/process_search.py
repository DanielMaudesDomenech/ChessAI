from engine.engine_manager import EngineManager


def run_engine_search(
    board,
    time_limit,
    max_depth,
    cancel_event,
    connection,
    engine_id="alpha_beta"
):

    try:

        engine = EngineManager.create_engine(
            engine_id
        )

        def on_iteration(result):

            connection.send(
                ("iteration", result)
            )

        result = engine.search(
            board,
            time_limit=time_limit,
            max_depth=max_depth,
            cancel_event=cancel_event,
            on_iteration=on_iteration
        )

        connection.send(
            ("result", result)
        )

    except Exception as error:

        connection.send(
            (
                "error",
                f"{type(error).__name__}: {error}"
            )
        )

    finally:

        connection.close()