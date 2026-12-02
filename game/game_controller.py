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

        # Una nueva jugada elimina la continuación anterior
        self.redo_stack.clear()

        return True

    # Comprobar si ha terminado la partida
    def is_game_over(self):
        return self.board.is_game_over()

    # Obtener el resultado de la partida
    def get_outcome(self):
        return self.board.outcome()

    # Obtener el historial en notación SAN
    def get_move_history(self):

        history = []

        temporary_board = self.board.root()

        for move in self.board.move_stack:

            san = temporary_board.san(move)

            history.append(san)

            temporary_board.push(move)

        return history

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

    # Comprobar si podemos deshacer
    def can_undo(self):
        return bool(self.board.move_stack)

    # Comprobar si podemos rehacer
    def can_redo(self):
        return bool(self.redo_stack)

    # Guardar la partida actual
    def save_game(self, filename):

        PGNManager.save_game(self.board, filename)

    # Cargar una partida guardada
    def load_game(self, filename):

        game = PGNManager.load_game(filename)

        new_board = game.board()

        if not new_board.is_valid():
            raise ValueError("Invalid starting position.")

        if game.headers.get("Variant", "Standard") != "Standard":
            raise ValueError("Unsupported chess variant.")

        for move in game.mainline_moves():

            if move not in new_board.legal_moves:
                raise ValueError("Illegal move in PGN file.")

            new_board.push(move)

        # Conservar la referencia al tablero original
        self.board.set_fen(game.board().fen())

        for move in new_board.move_stack:
            self.board.push(move)

        self.redo_stack.clear()
