import chess

from pathlib import Path

from PySide6.QtWidgets import (
    QWidget,
    QInputDialog,
    QMessageBox,
    QSizePolicy
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QBrush,
    QPen,
    QFont,
    QRadialGradient
)

from PySide6.QtCore import (
    Qt,
    QRectF,
    QPointF,
    QSize,
    Signal
)

from PySide6.QtSvg import QSvgRenderer

from game.game_controller import GameController
from gui.theme import Theme


class ChessBoard(QWidget):

    move_made = Signal()

    def __init__(self):
        super().__init__()

        # Estado lógico de la partida
        self.controller = GameController()
        self.board = self.controller.board

        # Estado de selección
        self.selected_square = None
        self.legal_moves = []

        # Permitir que el tablero cambie de tamaño
        self.setMinimumSize(320, 320)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        # Cargar piezas SVG
        self.piece_renderers = {}
        self.load_pieces()

    def sizeHint(self):
        return QSize(720, 720)

    # Obtener el tamaño dinámico de una casilla
    @property
    def square_size(self):

        board_size = min(self.width(), self.height())

        return board_size / 8

    # Obtener el rectángulo del tablero centrado
    def board_rect(self):

        size = self.square_size * 8

        x = (self.width() - size) / 2
        y = (self.height() - size) / 2

        return QRectF(x, y, size, size)

    # Obtener el rectángulo de una casilla
    def square_rect(self, square):

        board_rect = self.board_rect()

        col = chess.square_file(square)
        row = 7 - chess.square_rank(square)

        return QRectF(
            board_rect.x() + col * self.square_size,
            board_rect.y() + row * self.square_size,
            self.square_size,
            self.square_size
        )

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

    # Coordinar todas las capas de dibujo
    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor(Theme.BACKGROUND)
        )

        self.draw_squares(painter)
        self.draw_last_move(painter)
        self.draw_selection(painter)
        self.draw_check(painter)
        self.draw_coordinates(painter)
        self.draw_pieces(painter)
        self.draw_legal_moves(painter)

    # Dibujar las 64 casillas
    def draw_squares(self, painter):

        for square in chess.SQUARES:

            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            if (row + col) % 2 == 0:
                color = QColor(Theme.LIGHT_SQUARE)
            else:
                color = QColor(Theme.DARK_SQUARE)

            painter.fillRect(
                self.square_rect(square),
                color
            )

    # Dibujar las piezas SVG
    def draw_pieces(self, painter):

        margin = self.square_size * 0.03

        for square in chess.SQUARES:

            piece = self.board.piece_at(square)

            if piece is None:
                continue

            color = "w" if piece.color else "b"

            name = color + piece.symbol().upper()

            renderer = self.piece_renderers[name]

            rect = self.square_rect(square)

            rect = rect.adjusted(
                margin,
                margin,
                -margin,
                -margin
            )

            renderer.render(painter, rect)

    # Dibujar las coordenadas algebraicas
    def draw_coordinates(self, painter):

        painter.save()

        font = QFont("DejaVu Sans")

        font.setPixelSize(
            max(9, int(self.square_size * 0.15))
        )

        font.setBold(True)

        painter.setFont(font)

        padding = self.square_size * 0.04

        for row in range(8):

            for col in range(8):

                if col != 0 and row != 7:
                    continue

                square = chess.square(col, 7 - row)

                rect = self.square_rect(square)

                rect = rect.adjusted(
                    padding,
                    padding,
                    -padding,
                    -padding
                )

                if (row + col) % 2 == 0:
                    color = QColor(Theme.DARK_SQUARE)
                else:
                    color = QColor(Theme.LIGHT_SQUARE)

                painter.setPen(color)

                # Numeración vertical
                if col == 0:

                    painter.drawText(
                        rect,
                        Qt.AlignmentFlag.AlignTop
                        | Qt.AlignmentFlag.AlignLeft,
                        str(8 - row)
                    )

                # Letras horizontales
                if row == 7:

                    painter.drawText(
                        rect,
                        Qt.AlignmentFlag.AlignBottom
                        | Qt.AlignmentFlag.AlignRight,
                        chr(ord("a") + col)
                    )

        painter.restore()

    # Resaltar la última jugada
    def draw_last_move(self, painter):

        if not self.board.move_stack:
            return

        last_move = self.board.peek()

        color = QColor(Theme.LAST_MOVE)
        color.setAlpha(100)

        for square in [
            last_move.from_square,
            last_move.to_square
        ]:

            painter.fillRect(
                self.square_rect(square),
                color
            )

    # Resaltar la pieza seleccionada
    def draw_selection(self, painter):

        if self.selected_square is None:
            return

        painter.save()

        rect = self.square_rect(self.selected_square)

        color = QColor(Theme.SELECTED_SQUARE)
        color.setAlpha(45)

        painter.fillRect(rect, color)

        # Borde de selección
        pen = QPen(QColor(Theme.SELECTED_SQUARE))

        pen.setWidthF(
            self.square_size * 0.04
        )

        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        margin = self.square_size * 0.025

        painter.drawRect(
            rect.adjusted(
                margin,
                margin,
                -margin,
                -margin
            )
        )

        painter.restore()

    # Resaltar al rey cuando está en jaque
    def draw_check(self, painter):

        if not self.board.is_check():
            return

        king_square = self.board.king(self.board.turn)

        if king_square is None:
            return

        painter.save()

        rect = self.square_rect(king_square)

        gradient = QRadialGradient(
            rect.center(),
            self.square_size * 0.7
        )

        center_color = QColor(Theme.CHECK)
        center_color.setAlpha(220)

        edge_color = QColor(Theme.CHECK)
        edge_color.setAlpha(0)

        gradient.setColorAt(0.0, center_color)
        gradient.setColorAt(1.0, edge_color)

        painter.fillRect(
            rect,
            QBrush(gradient)
        )

        painter.restore()

    # Dibujar movimientos legales y capturas
    def draw_legal_moves(self, painter):

        painter.save()

        destinations = {
            move.to_square for move in self.legal_moves
        }

        for square in destinations:

            rect = self.square_rect(square)

            center = rect.center()

            color = QColor(Theme.LEGAL_MOVE)
            color.setAlpha(100)

            # Comprobar si el movimiento es una captura
            is_capture = any(
                move.to_square == square
                and self.board.is_capture(move)
                for move in self.legal_moves
            )

            if is_capture:

                # Anillo alrededor de la pieza capturable
                pen = QPen(color)

                pen.setWidthF(
                    self.square_size * 0.07
                )

                painter.setPen(pen)
                painter.setBrush(Qt.BrushStyle.NoBrush)

                radius = self.square_size * 0.43

                painter.drawEllipse(
                    center,
                    radius,
                    radius
                )

            else:

                # Punto para los movimientos normales
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QBrush(color))

                radius = self.square_size * 0.11

                painter.drawEllipse(
                    center,
                    radius,
                    radius
                )

        painter.restore()

    # Convertir una posición del ratón en una casilla
    def position_to_square(self, position):

        rect = self.board_rect()

        if not rect.contains(position):
            return None

        x = position.x() - rect.x()
        y = position.y() - rect.y()

        col = int(x // self.square_size)
        row = int(y // self.square_size)

        if not (0 <= row < 8 and 0 <= col < 8):
            return None

        return chess.square(col, 7 - row)

    # Gestionar los clics del ratón
    def mousePressEvent(self, event):

        if self.controller.is_game_over():
            return

        if event.button() != Qt.MouseButton.LeftButton:
            return

        square = self.position_to_square(
            event.position()
        )

        if square is None:
            return

        # Intentar ejecutar un movimiento
        if self.selected_square is not None:

            if self.move_piece(square):
                return

        piece = self.board.piece_at(square)

        # Seleccionar una pieza propia
        if piece is not None and piece.color == self.board.turn:

            # Deseleccionar pulsando otra vez
            if self.selected_square == square:

                self.selected_square = None
                self.legal_moves = []

            else:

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

        if not possible_moves:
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

        # Ejecutar mediante el controlador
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

    # Actualizar tablero y componentes externos
    def refresh_board(self):

        self.selected_square = None
        self.legal_moves = []

        self.update()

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
