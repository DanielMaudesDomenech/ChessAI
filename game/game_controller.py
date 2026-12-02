import chess


class GameController:

    def __init__(self):
        self.board = chess.Board()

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

        return True

    # Comprobar si ha terminado la partida
    def is_game_over(self):
        return self.board.is_game_over()

    # Obtener el resultado de la partida
    def get_outcome(self):
        return self.board.outcome()
