import chess

from pathlib import Path

from PySide6.QtWidgets import QWidget, QInputDialog, QMessageBox
from PySide6.QtGui import QPainter, QColor, QBrush
from PySide6.QtCore import Qt, QRectF, Signal
from PySide6.QtSvg import QSvgRenderer

from game.game_controller import GameController


class ChessBoard(QWidget):

    # Señal para notificar cambios en la partida
    move_made = Signal()

    def __init__(self):
        super().__init__()

        # Estado lógico de la partida
        self.controller = GameController()
        self.board = self.controller.board

        # Estado de selección
        self.selected_square = None
        self.legal_moves = []

        # Dimensiones del tablero
        self.square_size = 80

        self.setFixedSize(
            8 * self.square_size,
            8 * self.square_size
        )

        # Cargar las imágenes SVG de las piezas
        self.piece_renderers = {}
        self.load_pieces()

    # Cargar las doce piezas SVG
    def load_pieces(self):

        project_path = Path(__file__).resolve().parent.parent

        pieces_path = project_path / "assets" / "pieces"

        for color in ["w", "b"]:

            for piece in ["K", "Q", "R", "B", "N", "P"]:

                name = color + piece

                filename = pieces_path / f"{name}.svg"

                renderer = QSvgRenderer(str(filename))

                if not renderer.isValid():
                    raise RuntimeError(f"Cannot load {filename}")

                self.piece_renderers[name] = renderer

    # Coordinar las capas de dibujo
    def paintEvent(self, event):

        painter = QPainter(self)

        # Suavizar los bordes de los elementos gráficos
        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        self.draw_squares(painter)
        self.draw_last_move(painter)
        self.draw_selection(painter)
        self.draw_check(painter)
        self.draw_legal_moves(painter)
        self.draw_pieces(painter)

    # Dibujar las 64 casillas
    def draw_squares(self, painter):

        for row in range(8):
            for col in range(8):

                if (row + col) % 2 == 0:
                    color = QColor("#F0D9B5")
                else:
                    color = QColor("#B58863")

                painter.fillRect(
                    col * self.square_size,
                    row * self.square_size,
                    self.square_size,
                    self.square_size,
                    color
                )

    # Dibujar las piezas mediante imágenes SVG
    def draw_pieces(self, painter):

        margin = self.square_size * 0.03

        piece_size = self.square_size - 2 * margin

        for row in range(8):
            for col in range(8):

                square = chess.square(col, 7 - row)

                piece = self.board.piece_at(square)

                if piece is None:
                    continue

                color = "w" if piece.color else "b"

                name = color + piece.symbol().upper()

                renderer = self.piece_renderers[name]

                rect = QRectF(
                    col * self.square_size + margin,
                    row * self.square_size + margin,
                    piece_size,
                    piece_size
                )

                renderer.render(painter, rect)

    # Resaltar la casilla seleccionada
    def draw_selection(self, painter):

        if self.selected_square is None:
            return

        col = chess.square_file(self.selected_square)
        row = 7 - chess.square_rank(self.selected_square)

        painter.fillRect(
            col * self.square_size,
            row * self.square_size,
            self.square_size,
            self.square_size,
            QColor("#E8D34F")
        )

    # Resaltar al rey cuando está en jaque
    def draw_check(self, painter):

        if not self.board.is_check():
            return

        king_square = self.board.king(self.board.turn)

        if king_square is None:
            return

        col = chess.square_file(king_square)
        row = 7 - chess.square_rank(king_square)

        painter.fillRect(
            col * self.square_size,
            row * self.square_size,
            self.square_size,
            self.square_size,
            QColor("#D9534F")
        )

    # Dibujar los destinos legales
    def draw_legal_moves(self, painter):

        painter.save()

        painter.setBrush(QBrush(QColor(0, 0, 0, 80)))
        painter.setPen(Qt.PenStyle.NoPen)

        radius = self.square_size // 6

        # Evitar destinos duplicados durante la promoción
        destinations = {
            move.to_square for move in self.legal_moves
        }

        for square in destinations:

            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            center_x = (
                col * self.square_size
                + self.square_size // 2
            )

            center_y = (
                row * self.square_size
                + self.square_size // 2
            )

            painter.drawEllipse(
                center_x - radius,
                center_y - radius,
                radius * 2,
                radius * 2
            )

        painter.restore()

    # Resaltar el último movimiento
    def draw_last_move(self, painter):

        if not self.board.move_stack:
            return

        last_move = self.board.peek()

        squares = [
            last_move.from_square,
            last_move.to_square
        ]

        for square in squares:

            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            painter.fillRect(
                col * self.square_size,
                row * self.square_size,
                self.square_size,
                self.square_size,
                QColor(155, 199, 70, 130)
            )

    # Gestionar los clics del ratón
    def mousePressEvent(self, event):

        if self.controller.is_game_over():
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        x = event.position().x()
        y = event.position().y()

        col = int(x // self.square_size)
        row = int(y // self.square_size)

        # Comprobar los límites del tablero
        if not (0 <= row < 8 and 0 <= col < 8):
            return

        square = chess.square(col, 7 - row)

        # Intentar mover la pieza seleccionada
        if self.selected_square is not None:

            if self.move_piece(square):
                return

        piece = self.board.piece_at(square)

        # Seleccionar una pieza del jugador actual
        if piece is not None and piece.color == self.board.turn:

            self.selected_square = square

            self.legal_moves = (
                self.controller.get_legal_moves(square)
            )

        else:

            self.selected_square = None
            self.legal_moves = []

        self.update()

    # Solicitar la pieza de promoción
    def choose_promotion(self):

        options = {
            "Queen": chess.QUEEN,
            "Rook": chess.ROOK,
            "Bishop": chess.BISHOP,
            "Knight": chess.KNIGHT
        }

        choice, accepted = QInputDialog.getItem(
            self,
            "Pawn Promotion",
            "Choose a piece:",
            list(options.keys()),
            0,
            False
        )

        if accepted:
            return options[choice]

        return None

    # Gestionar un intento de movimiento
    def move_piece(self, square):

        if self.controller.is_game_over():
            return False

        possible_moves = []

        for move in self.legal_moves:

            if move.to_square == square:
                possible_moves.append(move)

        if len(possible_moves) == 0:
            return False

        move = possible_moves[0]

        # Gestionar la promoción
        if move.promotion is not None:

            promotion = self.choose_promotion()

            if promotion is None:
                return False

            for candidate in possible_moves:

                if candidate.promotion == promotion:
                    move = candidate
                    break

            else:
                return False

        # Validar y ejecutar mediante el controlador
        if not self.controller.make_move(move):
            return False

        self.refresh_board()

        self.check_game_over()

        return True

    # Comunicar el final de la partida
    def check_game_over(self):

        outcome = self.controller.get_outcome()

        if outcome is None:
            return

        if outcome.winner == chess.WHITE:
            result = "White wins!"

        elif outcome.winner == chess.BLACK:
            result = "Black wins!"

        else:
            result = "Draw!"

        reason = outcome.termination.name
        reason = reason.replace("_", " ").title()

        QMessageBox.information(
            self,
            "Game Over",
            f"{result}\n{reason}"
        )

    # Limpiar la selección y actualizar la interfaz
    def refresh_board(self):

        self.selected_square = None
        self.legal_moves = []

        self.update()

        # Avisar a la ventana principal
        self.move_made.emit()

    # Reiniciar la partida
    def reset_game(self):

        self.controller.reset_game()

        self.refresh_board()

    # Deshacer una jugada
    def undo_move(self):

        if self.controller.undo_move():

            self.refresh_board()

    # Rehacer una jugada
    def redo_move(self):

        if self.controller.redo_move():

            self.refresh_board()

            self.check_game_over()
