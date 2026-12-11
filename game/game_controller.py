import chess

from game.pgn_manager import PGNManager


class GameController:

    def __init__(self):
        self.board = chess.Board()
        self.redo_stack = []

    # Obtener los movimientos legales de una pieza
    def get_legal_moves(self, square):

        moves = []

        for move in self.board.legal_moves:
            if move.from_square == square:
                moves.append(move)

        return moves

    # Validar y ejecutar un movimiento
    def make_move(self, move):

        if self.board.is_game_over():
            return False

        if move not in self.board.legal_moves:
            return False

        self.board.push(move)

        # Descartar la continuación anterior
        self.redo_stack.clear()

        return True

    # Comprobar si ha terminado la partida
    def is_game_over(self):
        return self.board.is_game_over()

    # Obtener el resultado
    def get_outcome(self):
        return self.board.outcome()

    # Obtener el historial completo en notación SAN
    def get_move_history(self):

        history = []

        temporary_board = self.board.root()

        moves = (
            list(self.board.move_stack)
            + list(reversed(self.redo_stack))
        )

        for move in moves:

            san = temporary_board.san(move)

            history.append(san)

            temporary_board.push(move)

        return history

    # Obtener la posición actual del historial
    def get_current_ply(self):
        return len(self.board.move_stack)

    # Obtener el número total de medias jugadas
    def get_total_plies(self):

        return (
            len(self.board.move_stack)
            + len(self.redo_stack)
        )

    # Recuperar una posición concreta
    def go_to_ply(self, target_ply):

        if not 0 <= target_ply <= self.get_total_plies():
            return False

        while self.get_current_ply() > target_ply:

            if not self.undo_move():
                return False

        while self.get_current_ply() < target_ply:

            if not self.redo_move():
                return False

        return True

    # Reiniciar la partida
    def reset_game(self):

        self.board.reset()

        self.redo_stack.clear()

    # Deshacer el último movimiento
    def undo_move(self):

        if not self.board.move_stack:
            return False

        move = self.board.pop()

        self.redo_stack.append(move)

        return True

    # Recuperar un movimiento deshecho
    def redo_move(self):

        if not self.redo_stack:
            return False

        if self.board.is_game_over():
            return False

        move = self.redo_stack[-1]

        if move not in self.board.legal_moves:
            return False

        self.board.push(move)

        self.redo_stack.pop()

        return True

    # Comprobar si podemos retroceder
    def can_undo(self):
        return bool(self.board.move_stack)

    # Comprobar si podemos avanzar
    def can_redo(self):
        return bool(self.redo_stack)

    # Guardar la partida completa
    def save_game(self, filename):

        temporary_board = self.board.copy()

        for move in reversed(self.redo_stack):

            temporary_board.push(move)

        PGNManager.save_game(
            temporary_board,
            filename
        )

    # Cargar una partida guardada
    def load_game(self, filename):

        game = PGNManager.load_game(filename)

        new_board = game.board()

        if not new_board.is_valid():
            raise ValueError("Invalid starting position.")

        if (
            game.headers.get("Variant", "Standard")
            != "Standard"
            or new_board.chess960
        ):
            raise ValueError("Unsupported chess variant.")

        for move in game.mainline_moves():

            if new_board.is_game_over():
                raise ValueError("Moves after game over.")

            if move not in new_board.legal_moves:
                raise ValueError("Illegal move in PGN file.")

            new_board.push(move)

        # Conservar la referencia al tablero original
        self.board.set_fen(
            game.board().fen(en_passant="fen")
        )

        for move in new_board.move_stack:

            self.board.push(move)

        self.redo_stack.clear()
