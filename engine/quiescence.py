import chess

from engine.evaluation import Evaluator, MATE_SCORE
from engine.move_ordering import MoveOrdering


class QuiescenceSearch:

    def __init__(
        self,
        evaluator=Evaluator,
        max_depth=8
    ):

        if max_depth < 1:
            raise ValueError(
                "Quiescence depth must be at least 1."
            )

        self.evaluator = evaluator
        self.max_depth = max_depth

        self.nodes = 0
        self.cutoffs = 0

    def reset(self):

        self.nodes = 0
        self.cutoffs = 0

    # Obtener movimientos tacticos
    def get_moves(
        self,
        board: chess.Board
    ) -> list[chess.Move]:

        moves = list(board.legal_moves)

        # Si estamos en jaque, considerar todas
        # las respuestas legales
        if not board.is_check():

            moves = [
                move
                for move in moves
                if board.is_capture(move)
                or move.promotion is not None
            ]

        return sorted(
            moves,
            key=lambda move: MoveOrdering.score_move(
                board,
                move
            ),
            reverse=True
        )

    # Busqueda recursiva de posiciones estables
    def search(
        self,
        board: chess.Board,
        alpha: float,
        beta: float,
        ply: int = 0,
        qdepth: int = 0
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

        # Limite de seguridad de la recursion
        if qdepth >= self.max_depth:

            return self.evaluator.evaluate(board)

        in_check = board.is_check()

        maximizing = board.turn == chess.WHITE

        # Turno de las blancas
        if maximizing:

            best_score = float("-inf")

            # Stand pat: conservar la evaluacion actual
            # cuando no estamos obligados a salir de jaque
            if not in_check:

                best_score = self.evaluator.evaluate(
                    board
                )

                if best_score >= beta:

                    self.cutoffs += 1
                    return best_score

                alpha = max(alpha, best_score)

            for move in self.get_moves(board):

                board.push(move)

                try:

                    score = self.search(
                        board,
                        alpha,
                        beta,
                        ply + 1,
                        qdepth + 1
                    )

                finally:

                    board.pop()

                best_score = max(
                    best_score,
                    score
                )

                alpha = max(alpha, best_score)

                if beta <= alpha:

                    self.cutoffs += 1
                    break

            return best_score

        # Turno de las negras
        else:

            best_score = float("inf")

            if not in_check:

                best_score = self.evaluator.evaluate(
                    board
                )

                if best_score <= alpha:

                    self.cutoffs += 1
                    return best_score

                beta = min(beta, best_score)

            for move in self.get_moves(board):

                board.push(move)

                try:

                    score = self.search(
                        board,
                        alpha,
                        beta,
                        ply + 1,
                        qdepth + 1
                    )

                finally:

                    board.pop()

                best_score = min(
                    best_score,
                    score
                )

                beta = min(beta, best_score)

                if beta <= alpha:

                    self.cutoffs += 1
                    break

            return best_score
