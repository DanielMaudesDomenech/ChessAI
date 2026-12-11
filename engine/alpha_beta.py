import chess

from time import perf_counter

from engine.evaluation import Evaluator, MATE_SCORE
from engine.minimax import SearchResult
from engine.move_ordering import MoveOrdering
from engine.quiescence import QuiescenceSearch
from engine.incremental_zobrist import IncrementalZobrist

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
        tt_size=100_000,
        use_incremental_hashing=False
    ):

        self.evaluator = evaluator

        self.use_move_ordering = use_move_ordering
        self.use_quiescence = use_quiescence
        self.use_transposition_table = use_transposition_table
        self.use_incremental_hashing = use_incremental_hashing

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

        self.incremental_hash = IncrementalZobrist(
            hasher=self.tt.hasher
        )

    @property
    def incremental_enabled(self):

        return (
            self.use_incremental_hashing
            and self.use_transposition_table
        )

    def push(self, board, move):

        if self.incremental_enabled:
            self.incremental_hash.push(board, move)
        else:
            board.push(move)

    def pop(self, board):

        if self.incremental_enabled:
            self.incremental_hash.pop(board)
        else:
            board.pop()

    def get_tt_key(self, board, ply=0):

        if self.incremental_enabled:

            return self.tt.get_key(
                board,
                ply,
                hash_value=self.incremental_hash.value
            )

        return self.tt.get_key(board, ply)

    def get_moves(
        self,
        board: chess.Board,
        tt_move: chess.Move | None = None
    ) -> list[chess.Move]:

        if self.use_move_ordering:
            moves = MoveOrdering.order_moves(board)
        else:
            moves = list(board.legal_moves)

        if tt_move is not None and tt_move in moves:

            moves.remove(tt_move)
            moves.insert(0, tt_move)

        return moves

    @staticmethod
    def terminal_score(outcome, ply):

        if outcome.winner == chess.WHITE:
            return MATE_SCORE - ply

        if outcome.winner == chess.BLACK:
            return -MATE_SCORE + ply

        return 0

    def evaluate_leaf(self, board, alpha, beta, ply):

        if not self.use_quiescence:

            return self.evaluator.evaluate(board)

        previous_nodes = self.quiescence.nodes
        previous_cutoffs = self.quiescence.cutoffs

        score = self.quiescence.search(
            board,
            alpha,
            beta,
            ply
        )

        visited = (
            self.quiescence.nodes - previous_nodes
        )

        self.qnodes += visited
        self.nodes += visited - 1

        self.cutoffs += (
            self.quiescence.cutoffs
            - previous_cutoffs
        )

        return score

    def alpha_beta(
        self,
        board: chess.Board,
        depth: int,
        alpha: float,
        beta: float,
        ply: int = 0
    ) -> int:

        if self.incremental_enabled and ply == 0:

            self.incremental_hash.initialize(board)

        self.nodes += 1

        outcome = board.outcome()

        if outcome is not None:

            return self.terminal_score(
                outcome, ply
            )

        if depth == 0:

            return self.evaluate_leaf(
                board,
                alpha,
                beta,
                ply
            )

        original_alpha = alpha
        original_beta = beta

        tt_key = None
        tt_move = None

        # Consultar la tabla de transposicion
        if self.use_transposition_table:

            tt_key = self.get_tt_key(board, ply)

            entry = self.tt.probe(tt_key)

            if entry is not None:

                # Reutilizar la jugada aunque la
                # profundidad no coincida
                tt_move = entry.best_move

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

        maximizing = board.turn == chess.WHITE

        best_score = (
            float("-inf")
            if maximizing
            else float("inf")
        )

        for move in legal_moves:

            # No actualizar el hash en las hojas
            if depth == 1:

                board.push(move)

            else:

                self.push(board, move)

            try:

                score = self.alpha_beta(
                    board,
                    depth - 1,
                    alpha,
                    beta,
                    ply + 1
                )

            finally:

                if depth == 1:

                    board.pop()

                else:

                    self.pop(board)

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

            if beta <= alpha:

                self.cutoffs += 1
                break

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

    def search(
        self,
        board: chess.Board,
        depth: int = 3,
        clear_tt: bool = True,
        preferred_move: chess.Move | None = None
    ) -> SearchResult:

        if depth < 1:

            raise ValueError(
                "Search depth must be at least 1."
            )

        self.nodes = 0
        self.cutoffs = 0
        self.qnodes = 0

        self.quiescence.reset()

        # Conservar la tabla entre iteraciones
        if clear_tt:

            self.tt.clear()

        start_time = perf_counter()

        search_board = board.copy()

        if self.incremental_enabled:

            self.incremental_hash.initialize(
                search_board
            )

        alpha = float("-inf")
        beta = float("inf")

        outcome = search_board.outcome()

        if outcome is not None:

            self.nodes = 1

            return SearchResult(
                move=None,
                score=self.terminal_score(outcome, 0),
                depth=depth,
                nodes=self.nodes,
                elapsed_time=perf_counter() - start_time
            )

        best_move = None

        maximizing = search_board.turn == chess.WHITE

        best_score = (
            float("-inf")
            if maximizing
            else float("inf")
        )

        self.nodes += 1

        # Recuperar el movimiento de la raiz
        if (
            preferred_move is None
            and self.use_transposition_table
            and not clear_tt
        ):

            entry = self.tt.probe(
                self.get_tt_key(search_board)
            )

            if entry is not None:

                preferred_move = entry.best_move

        # Priorizar el resultado anterior
        legal_moves = self.get_moves(
            search_board,
            preferred_move
        )

        for move in legal_moves:

            if depth == 1:

                search_board.push(move)

            else:

                self.push(search_board, move)

            try:

                score = self.alpha_beta(
                    search_board,
                    depth - 1,
                    alpha,
                    beta,
                    1
                )

            finally:

                if depth == 1:

                    search_board.pop()

                else:

                    self.pop(search_board)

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

        if self.use_transposition_table:

            self.tt.store(
                key=self.get_tt_key(search_board),
                depth=depth,
                score=best_score,
                flag=TTFlag.EXACT,
                best_move=best_move
            )

        return SearchResult(
            move=best_move,
            score=best_score,
            depth=depth,
            nodes=self.nodes,
            elapsed_time=perf_counter() - start_time
        )
