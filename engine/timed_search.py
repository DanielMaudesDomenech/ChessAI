import chess

from dataclasses import dataclass
from threading import Event

from engine.alpha_beta import AlphaBetaEngine
from engine.quiescence import QuiescenceSearch
from engine.tapered_evaluation import TaperedEvaluator
from engine.minimax import SearchResult
from engine.evaluation import MATE_SCORE

from engine.principal_variation import (
    PrincipalVariation,
    PrincipalVariationResult
)

from engine.search_control import (
    SearchControl,
    SearchInterrupted
)


# Quiescence Search con control de interrupciones
class ControlledQuiescenceSearch(QuiescenceSearch):

    def __init__(self, evaluator, max_depth=8):

        super().__init__(
            evaluator=evaluator,
            max_depth=max_depth
        )

        self.control = None

    def search(
        self,
        board,
        alpha,
        beta,
        ply=0,
        qdepth=0
    ):

        if self.control is not None:

            self.control.check()

        return super().search(
            board,
            alpha,
            beta,
            ply,
            qdepth
        )


# Alfa-beta con control de interrupciones
class ControlledAlphaBetaEngine(AlphaBetaEngine):

    def __init__(
        self,
        evaluator=TaperedEvaluator,
        quiescence_depth=8
    ):

        super().__init__(
            evaluator=evaluator,
            use_move_ordering=True,
            use_quiescence=True,
            quiescence_depth=quiescence_depth,
            use_transposition_table=True,
            use_incremental_hashing=True
        )

        self.control = None

        self.quiescence = ControlledQuiescenceSearch(
            evaluator=evaluator,
            max_depth=quiescence_depth
        )

    def set_control(self, control):

        self.control = control
        self.quiescence.control = control

    def alpha_beta(
        self,
        board,
        depth,
        alpha,
        beta,
        ply=0
    ):

        if self.control is not None:

            self.control.check()

        return super().alpha_beta(
            board,
            depth,
            alpha,
            beta,
            ply
        )

    # Contabilizar tambien los nodos de una
    # busqueda Quiescence interrumpida
    def evaluate_leaf(
        self,
        board,
        alpha,
        beta,
        ply
    ):

        if not self.use_quiescence:

            return self.evaluator.evaluate(board)

        previous_nodes = self.quiescence.nodes
        previous_cutoffs = self.quiescence.cutoffs

        try:

            return self.quiescence.search(
                board,
                alpha,
                beta,
                ply
            )

        finally:

            visited = (
                self.quiescence.nodes
                - previous_nodes
            )

            self.qnodes += visited

            self.nodes += max(0, visited - 1)

            self.cutoffs += (
                self.quiescence.cutoffs
                - previous_cutoffs
            )


@dataclass
class TimedSearchResult(PrincipalVariationResult):

    stop_reason: str
    time_limit: float | None

    @property
    def completed(self):

        return self.stop_reason in (
            "max_depth",
            "game_over",
            "mate_found"
        )

    @property
    def nps(self):

        if self.elapsed_time <= 0:

            return 0

        return int(
            self.nodes / self.elapsed_time
        )


class TimedSearchEngine:

    def __init__(
        self,
        evaluator=TaperedEvaluator,
        quiescence_depth=8
    ):

        self.engine = ControlledAlphaBetaEngine(
            evaluator=evaluator,
            quiescence_depth=quiescence_depth
        )

    def search(
        self,
        board: chess.Board,
        time_limit: float | None = None,
        max_depth: int = 64,
        cancel_event: Event | None = None,
        on_iteration=None
    ) -> TimedSearchResult:

        if max_depth < 1:

            raise ValueError(
                "Maximum depth must be at least 1."
            )

        control = SearchControl(
            time_limit=time_limit,
            cancel_event=cancel_event
        )

        self.engine.set_control(control)

        self.engine.tt.clear()

        search_board = board.copy()

        iterations = []

        total_nodes = 0
        total_qnodes = 0
        total_cutoffs = 0

        stop_reason = "max_depth"

        # Comprobar si la partida ha terminado
        outcome = search_board.outcome()

        if outcome is not None:

            best_move = None

            best_score = (
                self.engine.terminal_score(
                    outcome, 0
                )
            )

            stop_reason = "game_over"

        else:

            # Movimiento de emergencia si no podemos
            # completar ninguna iteracion
            best_move = next(
                iter(search_board.legal_moves)
            )

            best_score = (
                self.engine.evaluator.evaluate(
                    search_board
                )
            )

        completed_depth = 0

        best_pv = (
            [best_move]
            if best_move is not None
            else []
        )

        try:

            if outcome is None:

                for depth in range(
                    1,
                    max_depth + 1
                ):

                    # Comprobar antes de empezar
                    control.check()

                    try:

                        result = self.engine.search(
                            search_board,
                            depth=depth,
                            clear_tt=(depth == 1),
                            preferred_move=best_move
                            if completed_depth > 0
                            else None
                        )

                    except SearchInterrupted:

                        # Contabilizar el trabajo parcial
                        total_nodes += self.engine.nodes
                        total_qnodes += self.engine.qnodes
                        total_cutoffs += self.engine.cutoffs

                        raise

                    total_nodes += result.nodes

                    total_qnodes += self.engine.qnodes

                    total_cutoffs += self.engine.cutoffs

                    iterations.append(result)

                    completed_depth = result.depth
                    best_move = result.move
                    best_score = result.score

                    # Guardar la PV de la iteracion
                    # antes de comenzar la siguiente
                    best_pv = PrincipalVariation.extract(
                        search_board,
                        self.engine.tt,
                        completed_depth
                    )

                    if best_move is None:

                        best_pv = []

                    elif (
                        not best_pv
                        or best_pv[0] != best_move
                    ):

                        best_pv = [best_move]

                    # Comunicar resultados intermedios
                    if on_iteration is not None:

                        on_iteration(result)

                    if best_move is None:

                        stop_reason = "game_over"
                        break

                    # No necesitamos seguir buscando
                    # si encontramos un mate inmediato
                    if abs(best_score) == MATE_SCORE - 1:

                        stop_reason = "mate_found"
                        break

                    control.check()

        except SearchInterrupted as interruption:

            stop_reason = interruption.reason

        finally:

            self.engine.set_control(None)

        pv_san = PrincipalVariation.to_san(
            search_board,
            best_pv
        )

        pv_uci = PrincipalVariation.to_uci(
            best_pv
        )

        return TimedSearchResult(
            move=best_move,
            score=best_score,
            depth=completed_depth,
            nodes=total_nodes,
            elapsed_time=control.elapsed_time,
            iterations=iterations,
            total_qnodes=total_qnodes,
            total_cutoffs=total_cutoffs,
            tt_hits=self.engine.tt.hits,
            tt_cutoffs=self.engine.tt.cutoffs,
            pv=best_pv,
            pv_san=pv_san,
            pv_uci=pv_uci,
            stop_reason=stop_reason,
            time_limit=time_limit
        )
