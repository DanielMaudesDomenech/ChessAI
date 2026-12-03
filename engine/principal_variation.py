import chess

from dataclasses import dataclass
from time import perf_counter

from engine.transposition_table import (
    TranspositionTable,
    TTFlag
)

from engine.iterative_deepening import (
    IterativeDeepeningEngine,
    IterativeSearchResult
)


class PrincipalVariation:

    @staticmethod
    def extract(
        board: chess.Board,
        table: TranspositionTable,
        depth: int
    ) -> list[chess.Move]:

        if depth < 0:
            raise ValueError(
                "Depth cannot be negative."
            )

        temporary = board.copy()

        variation = []

        for ply in range(depth):

            if temporary.is_game_over():
                break

            key = table.get_key(
                temporary,
                ply=ply
            )

            # Consultar sin alterar las estadisticas
            entry = table.table.get(key)

            if entry is None:
                break

            if entry.flag != TTFlag.EXACT:
                break

            if entry.depth != depth - ply:
                break

            move = entry.best_move

            if move is None:
                break

            if move not in temporary.legal_moves:
                break

            variation.append(move)

            temporary.push(move)

        return variation

    @staticmethod
    def to_san(
        board: chess.Board,
        variation: list[chess.Move]
    ) -> str:

        temporary = board.copy()

        tokens = []

        for index, move in enumerate(variation):

            if move not in temporary.legal_moves:

                raise ValueError(
                    "Illegal move in principal variation."
                )

            if temporary.turn == chess.WHITE:

                tokens.append(
                    f"{temporary.fullmove_number}."
                )

            elif index == 0:

                tokens.append(
                    f"{temporary.fullmove_number}..."
                )

            tokens.append(
                temporary.san(move)
            )

            temporary.push(move)

        return " ".join(tokens)

    @staticmethod
    def to_uci(
        variation: list[chess.Move]
    ) -> str:

        return " ".join(
            move.uci()
            for move in variation
        )


@dataclass
class PrincipalVariationResult(IterativeSearchResult):

    pv: list[chess.Move]
    pv_san: str
    pv_uci: str


class PrincipalVariationEngine(
    IterativeDeepeningEngine
):

    def search(
        self,
        board: chess.Board,
        depth: int = 4
    ) -> PrincipalVariationResult:

        start_time = perf_counter()

        result = super().search(
            board,
            depth=depth
        )

        variation = PrincipalVariation.extract(
            board,
            self.engine.tt,
            result.depth
        )

        # Garantizar que la variante comienza
        # con la mejor jugada de la busqueda
        if result.move is None:

            variation = []

        elif (
            not variation
            or variation[0] != result.move
        ):

            variation = [result.move]

        return PrincipalVariationResult(
            move=result.move,
            score=result.score,
            depth=result.depth,
            nodes=result.nodes,
            elapsed_time=perf_counter() - start_time,
            iterations=result.iterations,
            total_qnodes=result.total_qnodes,
            total_cutoffs=result.total_cutoffs,
            tt_hits=result.tt_hits,
            tt_cutoffs=result.tt_cutoffs,
            pv=variation,
            pv_san=PrincipalVariation.to_san(
                board,
                variation
            ),
            pv_uci=PrincipalVariation.to_uci(
                variation
            )
        )
