import chess

from engine.evaluation import PIECE_VALUES, MATE_SCORE
from engine.piece_square_tables import PIECE_SQUARE_TABLES
from engine.endgame_tables import ENDGAME_TABLES


PHASE_WEIGHTS = {
    chess.PAWN: 0,
    chess.KNIGHT: 1,
    chess.BISHOP: 1,
    chess.ROOK: 2,
    chess.QUEEN: 4,
    chess.KING: 0
}

MAX_PHASE = 24


class TaperedEvaluator:

    # Calcular la fase de la partida
    @staticmethod
    def calculate_phase(board: chess.Board) -> int:

        phase = 0

        for piece_type, weight in PHASE_WEIGHTS.items():

            white_count = len(
                board.pieces(piece_type, chess.WHITE)
            )

            black_count = len(
                board.pieces(piece_type, chess.BLACK)
            )

            phase += (
                white_count + black_count
            ) * weight

        return min(phase, MAX_PHASE)

    # Interpolar entre medio juego y final
    @staticmethod
    def interpolate(
        middlegame: int,
        endgame: int,
        phase: int
    ) -> int:

        phase = max(0, min(phase, MAX_PHASE))

        total = (
            middlegame * phase
            + endgame * (MAX_PHASE - phase)
        )

        # Truncar hacia cero manteniendo la simetria
        if total < 0:
            return -(abs(total) // MAX_PHASE)

        return total // MAX_PHASE

    # Obtener la evaluacion posicional de una pieza
    @staticmethod
    def piece_position_score(
        piece: chess.Piece,
        square: chess.Square,
        phase: int
    ) -> int:

        if piece.color == chess.WHITE:

            index = chess.square_mirror(square)

        else:

            index = square

        middlegame = PIECE_SQUARE_TABLES[
            piece.piece_type
        ][index]

        endgame = ENDGAME_TABLES[
            piece.piece_type
        ][index]

        return TaperedEvaluator.interpolate(
            middlegame,
            endgame,
            phase
        )

    # Evaluar la posicion completa
    @staticmethod
    def evaluate(board: chess.Board) -> int:

        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:
                return MATE_SCORE

            if outcome.winner == chess.BLACK:
                return -MATE_SCORE

            return 0

        middlegame_score = 0
        endgame_score = 0
        phase = 0

        for square, piece in board.piece_map().items():

            piece_type = piece.piece_type

            material = PIECE_VALUES[piece_type]

            phase += PHASE_WEIGHTS[piece_type]

            if piece.color == chess.WHITE:

                index = chess.square_mirror(square)
                sign = 1

            else:

                index = square
                sign = -1

            middlegame_position = (
                PIECE_SQUARE_TABLES[piece_type][index]
            )

            endgame_position = (
                ENDGAME_TABLES[piece_type][index]
            )

            middlegame_score += sign * (
                material + middlegame_position
            )

            endgame_score += sign * (
                material + endgame_position
            )

        return TaperedEvaluator.interpolate(
            middlegame_score,
            endgame_score,
            min(phase, MAX_PHASE)
        )
