import chess
import random


class ZobristHasher:

    def __init__(self, seed=42):

        rng = random.Random(seed)

        # 12 tipos de piezas y 64 casillas
        self.piece_keys = [
            [
                rng.getrandbits(64)
                for _ in range(64)
            ]
            for _ in range(12)
        ]

        # Derechos de enroque
        self.castling_keys = [
            rng.getrandbits(64)
            for _ in range(4)
        ]

        # Columnas de captura al paso
        self.en_passant_keys = [
            rng.getrandbits(64)
            for _ in range(8)
        ]

        # Turno de las negras
        self.turn_key = rng.getrandbits(64)

    @staticmethod
    def piece_index(piece: chess.Piece) -> int:

        index = piece.piece_type - 1

        if piece.color == chess.BLACK:
            index += 6

        return index

    # Calcular la clave de una posicion
    def hash(self, board: chess.Board) -> int:

        value = 0

        # Piezas del tablero
        for square, piece in board.piece_map().items():

            index = self.piece_index(piece)

            value ^= self.piece_keys[index][square]

        # Turno
        if board.turn == chess.BLACK:

            value ^= self.turn_key

        # Enroque corto de las blancas
        if board.has_kingside_castling_rights(
            chess.WHITE
        ):

            value ^= self.castling_keys[0]

        # Enroque largo de las blancas
        if board.has_queenside_castling_rights(
            chess.WHITE
        ):

            value ^= self.castling_keys[1]

        # Enroque corto de las negras
        if board.has_kingside_castling_rights(
            chess.BLACK
        ):

            value ^= self.castling_keys[2]

        # Enroque largo de las negras
        if board.has_queenside_castling_rights(
            chess.BLACK
        ):

            value ^= self.castling_keys[3]

        # Captura al paso legal
        if (
            board.ep_square is not None
            and board.has_legal_en_passant()
        ):

            file = chess.square_file(
                board.ep_square
            )

            value ^= self.en_passant_keys[file]

        return value
