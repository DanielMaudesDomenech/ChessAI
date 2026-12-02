import chess

from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtCore import Qt, QRect


class ChessBoard(QWidget):

    def __init__(self):
        super().__init__()

        # Estado lógico de la partida
        self.board = chess.Board()

        # Dimensiones del tablero
        self.square_size = 80
        self.setFixedSize(
            8 * self.square_size,
            8 * self.square_size
        )

        # Diccionario de símbolos de las piezas
        self.piece_symbols = {
            "K": "♔",
            "Q": "♕",
            "R": "♖",
            "B": "♗",
            "N": "♘",
            "P": "♙",
            "k": "♚",
            "q": "♛",
            "r": "♜",
            "b": "♝",
            "n": "♞",
            "p": "♟"
        }

    # Método llamado automáticamente por Qt para dibujar
    def paintEvent(self, event):
        painter = QPainter(self)

        self.draw_squares(painter)
        self.draw_pieces(painter)

    # Dibujar las 64 casillas del tablero
    def draw_squares(self, painter):

        for row in range(8):
            for col in range(8):

                # Alternar colores claros y oscuros
                if (row + col) % 2 == 0:
                    color = QColor("#F0D9B5")
                else:
                    color = QColor("#B58863")

                # Dibujar una casilla
                painter.fillRect(
                    col * self.square_size,
                    row * self.square_size,
                    self.square_size,
                    self.square_size,
                    color
                )

    # Dibujar las piezas de ajedrez
    def draw_pieces(self, painter):

        # Configurar la fuente de los símbolos
        font = QFont("DejaVu Sans")
        font.setPixelSize(int(self.square_size * 0.75))

        painter.setFont(font)
        painter.setPen(QColor("#202020"))

        # Recorrer todas las casillas
        for row in range(8):
            for col in range(8):

                # Convertir coordenadas gráficas a lógicas
                square = chess.square(col, 7 - row)

                # Obtener la pieza de la casilla
                piece = self.board.piece_at(square)

                # Comprobar si existe una pieza
                if piece is not None:

                    # Obtener su símbolo Unicode
                    symbol = self.piece_symbols[piece.symbol()]

                    # Definir el rectángulo de la casilla
                    rect = QRect(
                        col * self.square_size,
                        row * self.square_size,
                        self.square_size,
                        self.square_size
                    )

                    # Dibujar la pieza centrada
                    painter.drawText(
                        rect,
                        Qt.AlignmentFlag.AlignCenter,
                        symbol
                    )
