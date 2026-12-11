import chess

from dataclasses import dataclass
from time import perf_counter

from engine.alpha_beta import AlphaBetaEngine
from engine.minimax import SearchResult
from engine.tapered_evaluation import TaperedEvaluator


@dataclass
class IterativeSearchResult(SearchResult):

    iterations: list[SearchResult]
    total_qnodes: int
    total_cutoffs: int
    tt_hits: int
    tt_cutoffs: int


class IterativeDeepeningEngine:

    def __init__(self, engine=None):

        if engine is None:

            engine = AlphaBetaEngine(
                evaluator=TaperedEvaluator,
                use_move_ordering=True,
                use_quiescence=True,
                use_transposition_table=True,
                use_incremental_hashing=True
            )

        self.engine = engine

    def search(
        self,
        board: chess.Board,
        depth: int = 4
    ) -> IterativeSearchResult:

        if depth < 1:

            raise ValueError(
                "Search depth must be at least 1."
            )

        start_time = perf_counter()

        iterations = []

        total_nodes = 0
        total_qnodes = 0
        total_cutoffs = 0

        preferred_move = None

        for current_depth in range(1, depth + 1):

            result = self.engine.search(
                board,
                depth=current_depth,
                clear_tt=(current_depth == 1),
                preferred_move=preferred_move
            )

            iterations.append(result)

            total_nodes += result.nodes
            total_qnodes += self.engine.qnodes
            total_cutoffs += self.engine.cutoffs

            # Utilizar la mejor jugada en la
            # siguiente iteracion
            preferred_move = result.move

            # No continuar si la partida ha terminado
            if result.move is None:

                break

        final_result = iterations[-1]

        return IterativeSearchResult(
            move=final_result.move,
            score=final_result.score,
            depth=final_result.depth,
            nodes=total_nodes,
            elapsed_time=perf_counter() - start_time,
            iterations=iterations,
            total_qnodes=total_qnodes,
            total_cutoffs=total_cutoffs,
            tt_hits=self.engine.tt.hits,
            tt_cutoffs=self.engine.tt.cutoffs
        )
