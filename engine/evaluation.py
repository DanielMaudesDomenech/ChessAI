import chess


PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}

MATE_SCORE = 100_000


class Evaluator:

    @staticmethod
    def evaluate(board: chess.Board) -> int:

        # Comprobar si la partida ha terminado
        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:
                return MATE_SCORE

            if outcome.winner == chess.BLACK:
                return -MATE_SCORE

            return 0

        # Evaluar el material de ambos jugadores
        score = 0

        for piece_type, value in PIECE_VALUES.items():

            white_pieces = len(
                board.pieces(piece_type, chess.WHITE)
            )

            black_pieces = len(
                board.pieces(piece_type, chess.BLACK)
            )

            score += (
                white_pieces - black_pieces
            ) * value

        return score
