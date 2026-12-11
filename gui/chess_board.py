import chess
import math

from PySide6.QtCore import QPointF
from PySide6.QtGui import QPolygonF
from pathlib import Path
from PySide6.QtGui import QPixmap, QIcon

from PySide6.QtWidgets import (
    QWidget,
    QDialog,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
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
    QSize,
    Signal
)

from PySide6.QtSvg import QSvgRenderer

from game.game_controller import GameController
from gui.theme import Theme
from engine.engine_manager import EngineManager


class ChessBoard(QWidget):

    move_made = Signal()

    def __init__(self):
        super().__init__()

        self.setAttribute(
            Qt.WidgetAttribute.WA_OpaquePaintEvent,
            True
        )

        # Estado lógico de la partida
        self.controller = GameController()
        self.board = self.controller.board

        # Estado de selección
        self.selected_square = None
        self.legal_moves = []
        self.best_move = None
        self.engine_moves = {}
        self.show_engine_arrows = True

        # Estado del arrastre
        self.dragging = False
        self.drag_square = None
        self.drag_position = None
        self.press_position = None

        self.setMouseTracking(True)

        # Permitir que el tablero cambie de tamaño
        self.setMinimumSize(320, 320)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

        # Cargar piezas SVG
        self.piece_renderers = {}
        self.piece_pixmaps = {}
        self.cached_piece_size = None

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
        self.draw_best_move(painter)
        self.draw_dragged_piece(painter)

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

        self.update_piece_cache()

        margin = self.square_size * 0.03

        for square in chess.SQUARES:

            if (
                self.dragging
                and square == self.drag_square
            ):
                continue

            piece = self.board.piece_at(square)

            if piece is None:
                continue

            color = "w" if piece.color else "b"

            name = color + piece.symbol().upper()

            pixmap = self.piece_pixmaps[name]

            rect = self.square_rect(square).adjusted(
                margin,
                margin,
                -margin,
                -margin
            )

            painter.drawPixmap(
                rect,
                pixmap,
                QRectF(pixmap.rect())
            )


    # Dibujar la pieza que sigue al cursor
    def draw_dragged_piece(self, painter):

        if (
            not self.dragging
            or self.drag_square is None
            or self.drag_position is None
        ):
            return

        piece = self.board.piece_at(
            self.drag_square
        )

        if piece is None:
            return

        self.update_piece_cache()

        color = "w" if piece.color else "b"

        name = color + piece.symbol().upper()

        pixmap = self.piece_pixmaps[name]

        size = self.square_size * 0.94

        rect = QRectF(
            self.drag_position.x() - size / 2,
            self.drag_position.y() - size / 2,
            size,
            size
        )

        painter.drawPixmap(
            rect,
            pixmap,
            QRectF(pixmap.rect())
        )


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

                # Anillo para las capturas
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

    # Convertir la posición del ratón en una casilla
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

    # Gestionar la pulsación del ratón
    def mousePressEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self.controller.is_game_over():
            return

        self.clear_drag()

        square = self.position_to_square(
            event.position()
        )

        if square is None:

            self.selected_square = None
            self.legal_moves = []

            self.update()

            return

        # Intentar un movimiento mediante dos clics
        if self.selected_square is not None:

            if self.move_piece(square):
                return

        piece = self.board.piece_at(square)

        # Seleccionar una pieza propia
        if piece is not None and piece.color == self.board.turn:

            self.selected_square = square

            self.legal_moves = (
                self.controller.get_legal_moves(square)
            )

            # Preparar un posible arrastre
            self.drag_square = square
            self.press_position = event.position()
            self.drag_position = event.position()
            self.dragging = False

        else:

            self.selected_square = None
            self.legal_moves = []

        self.update()

    # Gestionar el movimiento del ratón
    def mouseMoveEvent(self, event):

        if self.drag_square is None:
            return

        if self.press_position is None:
            return

        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return

        if not self.dragging:

            distance = (
                event.position() - self.press_position
            ).manhattanLength()

            # Diferenciar un clic de un arrastre
            if distance < 5:
                return

            self.dragging = True

            self.setCursor(
                Qt.CursorShape.ClosedHandCursor
            )

        self.drag_position = event.position()

        self.update()

    # Gestionar la liberación del ratón
    def mouseReleaseEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        if self.dragging:

            square = self.position_to_square(
                event.position()
            )

            # Limpiar el arrastre antes de ejecutar la jugada
            self.clear_drag()

            if square is not None:

                # Intentar realizar el movimiento
                self.move_piece(square)

        else:

            self.clear_drag()

        self.update()

    # Limpiar el estado del arrastre
    def clear_drag(self):

        self.dragging = False
        self.drag_square = None
        self.drag_position = None
        self.press_position = None

        self.unsetCursor()

    # Solicitar la pieza de promoción
    def choose_promotion(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Pawn promotion")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Choose a piece"))
        row = QHBoxLayout()
        layout.addLayout(row)
        color = "w" if self.board.turn else "b"
        self.update_piece_cache()
        choice = None

        def select(piece):
            nonlocal choice
            choice = piece
            dialog.accept()

        for name, letter, piece in (
            ("Queen", "Q", chess.QUEEN),
            ("Rook", "R", chess.ROOK),
            ("Bishop", "B", chess.BISHOP),
            ("Knight", "N", chess.KNIGHT),
        ):
            button = QPushButton(f"{name} ({letter})", dialog)
            button.setIcon(QIcon(self.piece_pixmaps[color + letter]))
            button.setIconSize(QSize(48, 48))
            button.setMinimumHeight(64)
            button.setShortcut(letter)
            button.setAutoDefault(False)
            button.clicked.connect(lambda checked=False, p=piece: select(p))
            row.addWidget(button)
        cancel = QPushButton("Cancel", dialog)
        cancel.clicked.connect(dialog.reject)
        layout.addWidget(cancel)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            return choice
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

    # Actualizar tablero y componentes externos
    def refresh_board(self):

        self.selected_square = None
        self.legal_moves = []
        self.best_move = None
        self.engine_moves.clear()

        self.clear_drag()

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

    def set_best_move(self, move):

        if move is not None:

            if move not in self.board.legal_moves:
                move = None

        self.best_move = move

        self.update()

    def clear_best_move(self):

        self.best_move = None

        self.update()

    def set_engine_move(self, engine_id, move):
        if move is None or move not in self.board.legal_moves:
            self.engine_moves.pop(engine_id, None)
        else:
            self.engine_moves[engine_id] = move

        self.update()

    def draw_best_move(self, painter):
        if not self.show_engine_arrows:
            return
        groups = {}

        for engine_id, move in sorted(self.engine_moves.items()):
            if move in self.board.legal_moves:
                key = (move.from_square, move.to_square)
                groups.setdefault(key, []).append(engine_id)

        if not groups and self.best_move is not None and self.best_move in self.board.legal_moves:
            self.draw_engine_arrow(
                painter, self.best_move.from_square, self.best_move.to_square,
                Theme.ACCENT, 0, 1
            )

        for (from_square, to_square), engines in groups.items():
            count = len(engines)

            for index, engine_id in enumerate(engines):
                color = EngineManager.get_info(engine_id).color
                offset = (index - (count - 1) / 2) * 0.22
                self.draw_engine_arrow(
                    painter, from_square, to_square, color, offset, count
                )

    def draw_engine_arrow(
        self, painter, from_square, to_square, color, offset, count
    ):
        start = self.square_rect(from_square).center()
        end = self.square_rect(to_square).center()
        dx = end.x() - start.x()
        dy = end.y() - start.y()
        distance = math.hypot(dx, dy)

        if distance == 0:
            return

        ux, uy = dx / distance, dy / distance
        size = self.square_size
        shift = QPointF(-uy * offset * size, ux * offset * size)
        start += shift
        end += shift

        arrow_width = size * (0.13 if count == 1 else 0.085)
        head_length = size * (0.30 if count == 1 else 0.24)
        head_width = size * (0.22 if count == 1 else 0.10)
        color = QColor(color)
        color.setAlpha(220)

        origin = start + QPointF(ux * size * 0.12, uy * size * 0.12)
        base = end - QPointF(ux * head_length, uy * head_length)
        perpendicular = QPointF(-uy * head_width, ux * head_width)

        painter.save()
        pen = QPen(color)
        pen.setWidthF(arrow_width)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(origin, base)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(color))
        painter.drawPolygon(QPolygonF([end, base + perpendicular, base - perpendicular]))
        painter.restore()

    def update_piece_cache(self):

        size = max(
            1,
            round(self.square_size * 0.94)
        )

        dpr = self.devicePixelRatioF()

        cache_key = (size, dpr)

        # No regenerar si el tamano no ha cambiado
        if self.cached_piece_size == cache_key:
            return

        self.piece_pixmaps.clear()

        pixel_size = max(
            1,
            round(size * dpr)
        )

        for name, renderer in self.piece_renderers.items():

            pixmap = QPixmap(
                pixel_size,
                pixel_size
            )

            pixmap.setDevicePixelRatio(dpr)

            pixmap.fill(
                Qt.GlobalColor.transparent
            )

            painter = QPainter(pixmap)

            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform
            )

            logical_size = pixel_size / dpr

            renderer.render(
                painter,
                QRectF(
                    0,
                    0,
                    logical_size,
                    logical_size
                )
            )

            painter.end()

            self.piece_pixmaps[name] = pixmap

        self.cached_piece_size = cache_key
