import chess

from time import perf_counter

from engine.evaluation import Evaluator, MATE_SCORE
from engine.minimax import SearchResult
from engine.move_ordering import MoveOrdering
from engine.quiescence import QuiescenceSearch

from engine.transposition_table import (
    TranspositionTable,
    TTFlag
)


class AlphaBetaEngine:

    def __init__(
        self,
        evaluator=Evaluator,
        use_move_ordering=False,
        use_quiescence=False,
        quiescence_depth=8,
        use_transposition_table=False,
        tt_size=100_000
    ):

        self.evaluator = evaluator

        self.use_move_ordering = use_move_ordering
        self.use_quiescence = use_quiescence
        self.use_transposition_table = (
            use_transposition_table
        )

        self.nodes = 0
        self.cutoffs = 0
        self.qnodes = 0

        self.quiescence = QuiescenceSearch(
            evaluator=evaluator,
            max_depth=quiescence_depth
        )

        self.tt = TranspositionTable(
            max_entries=tt_size
        )

    # Obtener movimientos legales
    def get_moves(
        self,
        board: chess.Board,
        tt_move: chess.Move | None = None
    ) -> list[chess.Move]:

        if self.use_move_ordering:

            moves = MoveOrdering.order_moves(board)

        else:

            moves = list(board.legal_moves)

        # Priorizar el mejor movimiento almacenado
        if tt_move is not None and tt_move in moves:

            moves.remove(tt_move)
            moves.insert(0, tt_move)

        return moves

    # Algoritmo recursivo alfa-beta
    def alpha_beta(
        self,
        board: chess.Board,
        depth: int,
        alpha: float,
        beta: float,
        ply: int = 0
    ) -> int:

        self.nodes += 1

        # Comprobar posiciones terminales
        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:
                return MATE_SCORE - ply

            if outcome.winner == chess.BLACK:
                return -MATE_SCORE + ply

            return 0

        # Alcanzar el horizonte de busqueda
        if depth == 0:

            if self.use_quiescence:

                previous_nodes = self.quiescence.nodes
                previous_cutoffs = (
                    self.quiescence.cutoffs
                )

                score = self.quiescence.search(
                    board,
                    alpha,
                    beta,
                    ply
                )

                visited = (
                    self.quiescence.nodes
                    - previous_nodes
                )

                self.qnodes += visited

                self.nodes += visited - 1

                self.cutoffs += (
                    self.quiescence.cutoffs
                    - previous_cutoffs
                )

                return score

            return self.evaluator.evaluate(board)

        original_alpha = alpha
        original_beta = beta

        tt_key = None
        tt_move = None

        # Consultar la tabla de transposicion
        if self.use_transposition_table:

            tt_key = self.tt.get_key(board, ply)

            entry = self.tt.probe(tt_key)

            if entry is not None:

                tt_move = entry.best_move

                # Igual profundidad para conservar
                # los resultados de busqueda fija
                if entry.depth == depth:

                    if entry.flag == TTFlag.EXACT:

                        self.tt.cutoffs += 1

                        return entry.score

                    if (
                        entry.flag == TTFlag.LOWER_BOUND
                        and entry.score >= beta
                    ):

                        self.tt.cutoffs += 1

                        return entry.score

                    if (
                        entry.flag == TTFlag.UPPER_BOUND
                        and entry.score <= alpha
                    ):

                        self.tt.cutoffs += 1

                        return entry.score

        legal_moves = self.get_moves(
            board,
            tt_move
        )

        best_move = None

        # Turno de las blancas
        if board.turn == chess.WHITE:

            best_score = float("-inf")

            for move in legal_moves:

                board.push(move)

                try:

                    score = self.alpha_beta(
                        board,
                        depth - 1,
                        alpha,
                        beta,
                        ply + 1
                    )

                finally:

                    board.pop()

                if score > best_score:

                    best_score = score
                    best_move = move

                alpha = max(alpha, best_score)

                if beta <= alpha:

                    self.cutoffs += 1
                    break

        # Turno de las negras
        else:

            best_score = float("inf")

            for move in legal_moves:

                board.push(move)

                try:

                    score = self.alpha_beta(
                        board,
                        depth - 1,
                        alpha,
                        beta,
                        ply + 1
                    )

                finally:

                    board.pop()

                if score < best_score:

                    best_score = score
                    best_move = move

                beta = min(beta, best_score)

                if beta <= alpha:

                    self.cutoffs += 1
                    break

        # Guardar el resultado de la busqueda
        if self.use_transposition_table:

            if best_score <= original_alpha:

                flag = TTFlag.UPPER_BOUND

            elif best_score >= original_beta:

                flag = TTFlag.LOWER_BOUND

            else:

                flag = TTFlag.EXACT

            self.tt.store(
                key=tt_key,
                depth=depth,
                score=best_score,
                flag=flag,
                best_move=best_move
            )

        return best_score

    # Buscar la mejor jugada
    def search(
        self,
        board: chess.Board,
        depth: int = 3
    ) -> SearchResult:

        if depth < 1:

            raise ValueError(
                "Search depth must be at least 1."
            )

        self.nodes = 0
        self.cutoffs = 0
        self.qnodes = 0

        self.quiescence.reset()

        # Cada busqueda comienza con la tabla vacia
        self.tt.clear()

        start_time = perf_counter()

        search_board = board.copy()

        alpha = float("-inf")
        beta = float("inf")

        # Comprobar posiciones terminales
        if search_board.is_game_over():

            score = self.alpha_beta(
                search_board,
                depth,
                alpha,
                beta
            )

            return SearchResult(
                move=None,
                score=score,
                depth=depth,
                nodes=self.nodes,
                elapsed_time=perf_counter() - start_time
            )

        best_move = None

        maximizing = (
            search_board.turn == chess.WHITE
        )

        if maximizing:

            best_score = float("-inf")

        else:

            best_score = float("inf")

        # Contabilizar la posicion raiz
        self.nodes += 1

        legal_moves = self.get_moves(search_board)

        for move in legal_moves:

            search_board.push(move)

            try:

                score = self.alpha_beta(
                    search_board,
                    depth - 1,
                    alpha,
                    beta,
                    1
                )

            finally:

                search_board.pop()

            if maximizing:

                if score > best_score:

                    best_score = score
                    best_move = move

                alpha = max(alpha, best_score)

            else:

                if score < best_score:

                    best_score = score
                    best_move = move

                beta = min(beta, best_score)

        # Almacenar tambien la posicion raiz
        if self.use_transposition_table:

            self.tt.store(
                key=self.tt.get_key(search_board),
                depth=depth,
                score=best_score,
                flag=TTFlag.EXACT,
                best_move=best_move
            )

        elapsed_time = perf_counter() - start_time

        return SearchResult(
            move=best_move,
            score=best_score,
            depth=depth,
            nodes=self.nodes,
            elapsed_time=elapsed_time
        )
