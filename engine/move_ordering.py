import chess

from engine.evaluation import PIECE_VALUES


class MoveOrdering:

    PROMOTION_BONUS = 100_000
    CAPTURE_BONUS = 20_000
    CHECK_BONUS = 1_000

    # Calcular la prioridad de un movimiento
    @staticmethod
    def score_move(
        board: chess.Board,
        move: chess.Move
    ) -> int:

        score = 0

        # Priorizar las promociones
        if move.promotion is not None:

            score += (
                MoveOrdering.PROMOTION_BONUS
                + PIECE_VALUES[move.promotion]
            )

        # Priorizar las capturas mediante MVV-LVA
        if board.is_capture(move):

            attacker = board.piece_at(
                move.from_square
            )

            # Caso especial: captura al paso
            if board.is_en_passant(move):

                victim_value = PIECE_VALUES[chess.PAWN]

            else:

                victim = board.piece_at(
                    move.to_square
                )

                victim_value = PIECE_VALUES[
                    victim.piece_type
                ]

            # El rey no tiene valor material convencional
            if attacker.piece_type == chess.KING:

                attacker_value = 1_000

            else:

                attacker_value = PIECE_VALUES[
                    attacker.piece_type
                ]

            score += (
                MoveOrdering.CAPTURE_BONUS
                + 10 * victim_value
                - attacker_value
            )

        # Priorizar los jaques
        if board.gives_check(move):

            score += MoveOrdering.CHECK_BONUS

        return score

    # Ordenar los movimientos legales
    @staticmethod
    def order_moves(
        board: chess.Board
    ) -> list[chess.Move]:

        moves = list(board.legal_moves)

        return sorted(
            moves,
            key=lambda move: MoveOrdering.score_move(
                board,
                move
            ),
            reverse=True
        )
