import chess

from engine.evaluation import PIECE_VALUES, MATE_SCORE
from engine.piece_square_tables import PIECE_SQUARE_TABLES


class PositionalEvaluator:

    # Obtener el valor posicional de una pieza
    @staticmethod
    def piece_position_score(
        piece: chess.Piece,
        square: chess.Square
    ) -> int:

        table = PIECE_SQUARE_TABLES[piece.piece_type]

        if piece.color == chess.WHITE:

            index = chess.square_mirror(square)

        else:

            index = square

        return table[index]

    # Evaluar material y posicion
    @staticmethod
    def evaluate(board: chess.Board) -> int:

        # Comprobar posiciones terminales
        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:
                return MATE_SCORE

            if outcome.winner == chess.BLACK:
                return -MATE_SCORE

            return 0

        score = 0

        # Recorrer todas las piezas del tablero
        for square, piece in board.piece_map().items():

            material = PIECE_VALUES[piece.piece_type]

            position = PositionalEvaluator.piece_position_score(
                piece,
                square
            )

            piece_score = material + position

            if piece.color == chess.WHITE:

                score += piece_score

            else:

                score -= piece_score

        return score
