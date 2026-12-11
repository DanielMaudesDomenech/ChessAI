import math

from PySide6.QtCore import Qt, QRectF, QPointF, QSize
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QWidget

from engine.evaluation import MATE_SCORE
from gui.theme import Theme


class EvaluationBar(QWidget):

    WIDTH = 22

    def __init__(self, parent=None):

        super().__init__(parent)

        self.score = None

        self.setFixedWidth(self.WIDTH)

        self.setToolTip("Position evaluation")

    def sizeHint(self):

        return QSize(self.WIDTH, 720)

    def set_score(self, score):

        if self.score == score:
            return

        self.score = score

        if score is None:

            self.setToolTip("No evaluation")

        else:

            self.setToolTip(
                f"White evaluation: {self.format_score()}"
            )

        self.update()

    def clear(self):

        self.set_score(None)

    def get_white_fraction(self):

        if self.score is None:
            return 0.5

        if abs(self.score) >= MATE_SCORE - 1000:

            return 1.0 if self.score > 0 else 0.0

        score = max(-4000, min(4000, self.score))

        return 1.0 / (
            1.0 + math.exp(-score / 400.0)
        )

    def format_score(self):

        if self.score is None:
            return "-"

        if abs(self.score) >= MATE_SCORE - 1000:

            plies = MATE_SCORE - abs(self.score)

            moves = max(0, (plies + 1) // 2)

            sign = "+" if self.score > 0 else "-"

            return f"{sign}M{moves}"

        return f"{self.score / 100:+.2f}"

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor(Theme.BACKGROUND)
        )

        rect = QRectF(self.rect())

        black = QColor("#252B33")
        white = QColor("#E8EDF2")

        white_height = (
            rect.height()
            * self.get_white_fraction()
        )

        painter.fillRect(rect, black)

        white_rect = QRectF(
            rect.left(),
            rect.bottom() - white_height,
            rect.width(),
            white_height
        )

        painter.fillRect(white_rect, white)

        # Equilibrium line
        painter.setPen(
            QColor(Theme.SECONDARY_TEXT)
        )

        painter.drawLine(
            QPointF(
                rect.left(),
                rect.center().y()
            ),
            QPointF(
                rect.right(),
                rect.center().y()
            )
        )

        # Compact evaluation
        font = QFont("DejaVu Sans")
        font.setPixelSize(9)
        font.setBold(True)

        painter.setFont(font)

        if self.score is None:

            label = "-"

        elif abs(self.score) >= MATE_SCORE - 1000:

            plies = MATE_SCORE - abs(self.score)

            label = f"M{max(0, (plies + 1) // 2)}"

        else:

            label = f"{abs(self.score) / 100:.1f}"

        if self.score is None or self.score >= 0:

            painter.setPen(black)

            text_rect = QRectF(
                rect.left(),
                rect.bottom() - 20,
                rect.width(),
                20
            )

        else:

            painter.setPen(white)

            text_rect = QRectF(
                rect.left(),
                rect.top(),
                rect.width(),
                20
            )

        painter.drawText(
            text_rect,
            Qt.AlignmentFlag.AlignCenter,
            label
        )