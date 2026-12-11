import chess

from engine.zobrist import ZobristHasher


class IncrementalZobrist:

    def __init__(self, hasher=None):

        self.hasher = (
            hasher if hasher is not None
            else ZobristHasher()
        )

        self.value = 0
        self.stack = []

    # Inicializar el hash de una posicion
    def initialize(self, board: chess.Board):

        self.value = self.hasher.hash(board)
        self.stack.clear()

        return self.value

    # Obtener la clave de una pieza
    def piece_key(self, piece, square):

        index = self.hasher.piece_index(piece)

        return self.hasher.piece_keys[index][square]

    # Calcular las claves de enroque y captura al paso
    def state_hash(self, board):

        value = 0

        rights = [
            board.has_kingside_castling_rights(chess.WHITE),
            board.has_queenside_castling_rights(chess.WHITE),
            board.has_kingside_castling_rights(chess.BLACK),
            board.has_queenside_castling_rights(chess.BLACK)
        ]

        for index, available in enumerate(rights):

            if available:
                value ^= self.hasher.castling_keys[index]

        if (
            board.ep_square is not None
            and board.has_legal_en_passant()
        ):

            file = chess.square_file(board.ep_square)

            value ^= self.hasher.en_passant_keys[file]

        return value

    # Ejecutar movimiento y actualizar hash
    def push(self, board: chess.Board, move: chess.Move):

        previous_hash = self.value
        value = previous_hash

        # Eliminar el estado anterior
        value ^= self.state_hash(board)

        piece = board.piece_at(move.from_square)

        # Eliminar la pieza de la casilla de origen
        value ^= self.piece_key(
            piece,
            move.from_square
        )

        # Captura al paso
        if board.is_en_passant(move):

            captured_square = (
                move.to_square - 8
                if board.turn == chess.WHITE
                else move.to_square + 8
            )

            captured = board.piece_at(captured_square)

            value ^= self.piece_key(
                captured,
                captured_square
            )

        # Captura ordinaria
        elif board.is_capture(move):

            captured = board.piece_at(move.to_square)

            value ^= self.piece_key(
                captured,
                move.to_square
            )

        # Enroque: actualizar tambien la torre
        if board.is_castling(move):

            rank = chess.square_rank(move.from_square)

            if board.is_kingside_castling(move):

                rook_from = chess.square(7, rank)
                rook_to = chess.square(5, rank)

            else:

                rook_from = chess.square(0, rank)
                rook_to = chess.square(3, rank)

            rook = board.piece_at(rook_from)

            value ^= self.piece_key(rook, rook_from)
            value ^= self.piece_key(rook, rook_to)

        # Promocion
        if move.promotion is not None:

            destination_piece = chess.Piece(
                move.promotion,
                piece.color
            )

        else:

            destination_piece = piece

        # Incorporar la pieza en la casilla de destino
        value ^= self.piece_key(
            destination_piece,
            move.to_square
        )

        # Ejecutar el movimiento
        board.push(move)

        # Incorporar el nuevo estado
        value ^= self.state_hash(board)

        # Cambiar el turno
        value ^= self.hasher.turn_key

        # Guardar el hash anterior
        self.stack.append(previous_hash)

        self.value = value

        return self.value

    # Deshacer movimiento y recuperar hash anterior
    def pop(self, board: chess.Board):

        if not self.stack:

            raise IndexError(
                "Incremental Zobrist stack is empty."
            )

        board.pop()

        self.value = self.stack.pop()

        return self.value
