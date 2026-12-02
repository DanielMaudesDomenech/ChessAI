import chess

from PySide6.QtWidgets import QWidget
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QPainter, QColor, QFont, QBrush

class ChessBoard(QWidget):

    def __init__(self):
        super().__init__()

        # Estado lógico de la partida
        self.board = chess.Board()
        self.selected_square = None
        self.legal_moves = []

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
        self.draw_selection(painter)
        self.draw_legal_moves(painter)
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



    def mousePressEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        x = event.position().x()
        y = event.position().y()

        col = int(x // self.square_size)
        row = int(y // self.square_size)

        if not (0 <= row < 8 and 0 <= col < 8):
            return

        square = chess.square(col, 7 - row)

        # Intentar mover la pieza seleccionada
        if self.selected_square is not None:

            if self.move_piece(square):
                return

        # Obtener la pieza pulsada
        piece = self.board.piece_at(square)

        # Seleccionar una pieza del jugador actual
        if piece is not None and piece.color == self.board.turn:

            self.selected_square = square
            self.legal_moves = self.get_legal_moves(square)

        else:

            self.selected_square = None
            self.legal_moves = []

        self.update()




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


    def get_legal_moves(self, square):

        moves = []

        for move in self.board.legal_moves:
            if move.from_square == square:
                moves.append(move)

        return moves


    def draw_legal_moves(self, painter):

        painter.setBrush(QBrush(QColor(0, 0, 0, 80)))
        painter.setPen(Qt.PenStyle.NoPen)

        radius = self.square_size // 6

        for move in self.legal_moves:

            square = move.to_square

            col = chess.square_file(square)
            row = 7 - chess.square_rank(square)

            x = col * self.square_size
            y = row * self.square_size

            center_x = x + self.square_size // 2
            center_y = y + self.square_size // 2

            painter.drawEllipse(
                center_x - radius,
                center_y - radius,
                radius * 2,
                radius * 2
            )

    def move_piece(self, square):

        for move in self.legal_moves:

            if move.to_square == square:

                self.board.push(move)

                self.selected_square = None
                self.legal_moves = []

                self.update()

                return True

        return False
