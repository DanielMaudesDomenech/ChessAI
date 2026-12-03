from engine.timed_search import TimedSearchEngine


def run_engine_search(
    board,
    time_limit,
    max_depth,
    cancel_event,
    connection
):

    try:

        engine = TimedSearchEngine()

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
