from PySide6.QtCore import QSize
from PySide6.QtWidgets import QWidget, QSizePolicy

from gui.chess_board import ChessBoard
from gui.evaluation_bar import EvaluationBar


class BoardContainer(QWidget):

    BAR_WIDTH = EvaluationBar.WIDTH
    GAP = 6

    def __init__(self, parent=None):

        super().__init__(parent)

        self.chess_board = ChessBoard()
        self.chess_board.setParent(self)

        self.evaluation_bar = EvaluationBar(self)

        self.setMinimumSize(348, 320)

        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Expanding
        )

    def sizeHint(self):

        return QSize(748, 720)

    def resizeEvent(self, event):

        super().resizeEvent(event)

        available_width = (
            self.width()
            - self.BAR_WIDTH
            - self.GAP
        )

        size = min(
            available_width,
            self.height()
        )

        size = max(0, size)

        total_width = (
            size
            + self.BAR_WIDTH
            + self.GAP
        )

        x = (self.width() - total_width) // 2

        y = (self.height() - size) // 2

        self.chess_board.setGeometry(
            x + self.BAR_WIDTH + self.GAP,
            y,
            size,
            size
        )

        self.evaluation_bar.setGeometry(
            x,
            y,
            self.BAR_WIDTH,
            size
        )