import chess

from time import perf_counter
from dataclasses import dataclass

from engine.evaluation import Evaluator, MATE_SCORE


@dataclass
class SearchResult:

    move: chess.Move | None
    score: int
    depth: int
    nodes: int
    elapsed_time: float


class MinimaxEngine:

    def __init__(self):

        self.nodes = 0

    # Algoritmo recursivo Minimax
    def minimax(
        self,
        board: chess.Board,
        depth: int,
        ply: int = 0
    ) -> int:

        self.nodes += 1

        # Comprobar si la partida ha terminado
        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:
                return MATE_SCORE - ply

            if outcome.winner == chess.BLACK:
                return -MATE_SCORE + ply

            return 0

        # Caso base de la recursividad
        if depth == 0:

            return Evaluator.evaluate(board)

        # Obtener todos los movimientos legales
        legal_moves = list(board.legal_moves)

        # Turno de las blancas: maximizar
        if board.turn == chess.WHITE:

            best_score = float("-inf")

            for move in legal_moves:

                board.push(move)

                try:

                    score = self.minimax(
                        board,
                        depth - 1,
                        ply + 1
                    )

                finally:

                    board.pop()

                best_score = max(
                    best_score,
                    score
                )

            return best_score

        # Turno de las negras: minimizar
        else:

            best_score = float("inf")

            for move in legal_moves:

                board.push(move)

                try:

                    score = self.minimax(
                        board,
                        depth - 1,
                        ply + 1
                    )

                finally:

                    board.pop()

                best_score = min(
                    best_score,
                    score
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

        start_time = perf_counter()

        # Trabajar sobre una copia del tablero
        search_board = board.copy()

        if search_board.is_game_over():

            score = self.minimax(
                search_board,
                depth
            )

            return SearchResult(
                move=None,
                score=score,
                depth=depth,
                nodes=self.nodes,
                elapsed_time=perf_counter() - start_time
            )

        best_move = None

        maximizing = search_board.turn == chess.WHITE

        if maximizing:
            best_score = float("-inf")
        else:
            best_score = float("inf")

        # Contabilizar la posición raíz
        self.nodes += 1

        legal_moves = list(search_board.legal_moves)

        # Explorar todos los movimientos iniciales
        for move in legal_moves:

            search_board.push(move)

            try:

                score = self.minimax(
                    search_board,
                    depth - 1,
                    1
                )

            finally:

                search_board.pop()

            if maximizing:

                if score > best_score:

                    best_score = score
                    best_move = move

            else:

                if score < best_score:

                    best_score = score
                    best_move = move

        elapsed_time = perf_counter() - start_time

        return SearchResult(
            move=best_move,
            score=best_score,
            depth=depth,
            nodes=self.nodes,
            elapsed_time=elapsed_time
        )
