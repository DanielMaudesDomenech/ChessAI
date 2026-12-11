import chess
import chess.pgn


class PGNManager:

    @staticmethod
    def save_game(board, filename):

        game = chess.pgn.Game.from_board(board)

        game.headers["Event"] = "ChessAI Game"

        with open(filename, "w", encoding="utf-8") as file:
            print(game, file=file, end="\n\n")

    @staticmethod
    def load_game(filename):

        with open(filename, "r", encoding="utf-8") as file:
            game = chess.pgn.read_game(file)

        if game is None:
            raise ValueError("No game found in PGN file.")

        if game.errors:
            raise ValueError("Invalid PGN file.")

        return game
