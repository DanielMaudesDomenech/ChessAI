from engine.engine_interface import (
    EngineInterface,
    EngineInfo,
    EngineResult
)

from engine.timed_search import TimedSearchEngine


class AlphaBetaAdapter(EngineInterface):

    INFO = EngineInfo(
        engine_id="alpha_beta",
        name="ChessAI Alpha-Beta",
        algorithm="Alpha-Beta",
        color="#58D1FF"
    )

    def __init__(self):

        self.engine = TimedSearchEngine()

    @property
    def info(self):

        return self.INFO

    def search(
        self,
        board,
        time_limit=None,
        max_depth=64,
        cancel_event=None,
        on_iteration=None
    ):

        total_nodes = 0
        total_time = 0.0

        def handle_iteration(result):

            nonlocal total_nodes
            nonlocal total_time

            total_nodes += result.nodes
            total_time += result.elapsed_time

            if on_iteration is None:
                return

            on_iteration(
                EngineResult(
                    engine_id=self.info.engine_id,
                    move=result.move,
                    score=result.score,
                    elapsed_time=total_time,
                    depth=result.depth,
                    nodes=total_nodes,
                    stop_reason="searching",
                    time_limit=time_limit
                )
            )

        result = self.engine.search(
            board,
            time_limit=time_limit,
            max_depth=max_depth,
            cancel_event=cancel_event,
            on_iteration=handle_iteration
        )

        return EngineResult(
            engine_id=self.info.engine_id,
            move=result.move,
            score=result.score,
            elapsed_time=result.elapsed_time,
            depth=result.depth,
            nodes=result.nodes,
            pv=list(result.pv),
            pv_san=result.pv_san,
            pv_uci=result.pv_uci,
            stop_reason=result.stop_reason,
            time_limit=result.time_limit
        )