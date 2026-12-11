import math

from PySide6.QtCore import (
    Qt,
    QRectF,
    QPointF,
    QSize,
    Signal
)

from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont
)

from PySide6.QtWidgets import QWidget

from engine.evaluation import MATE_SCORE
from engine.engine_manager import EngineManager
from gui.theme import Theme


class EvaluationChart(QWidget):

    position_selected = Signal(int)

    def __init__(self, controller, parent=None):

        super().__init__(parent)

        self.controller = controller

        self.evaluations = {}
        self.engine_evaluations = {}
        self.series = {"static": ("Static", Theme.SECONDARY_TEXT)}
        self.series.update({info.engine_id: (info.name, info.color)
                            for info in EngineManager.get_engines()})
        self.visible_series = set(self.series)

        self.setMinimumHeight(90)

        self.setToolTip(
            "Position evaluation. Click to navigate."
        )

    def sizeHint(self):

        return QSize(700, 130)

    def position_key(self):

        board = self.controller.board

        root = board.root().fen()

        moves = tuple(
            move.uci()
            for move in board.move_stack
        )

        return root, moves

    def record_score(self, score):

        if score is None:
            return

        self.evaluations[
            self.position_key()
        ] = score

        self.update()

    def record_engine_score(self, engine_id, score):
        if score is not None and engine_id in self.series:
            self.engine_evaluations.setdefault(engine_id, {})[self.position_key()] = score
            self.update()

    def set_series_visible(self, engine_id, visible):
        if visible:
            self.visible_series.add(engine_id)
        else:
            self.visible_series.discard(engine_id)
        self.update()

    def clear(self):

        self.evaluations.clear()
        self.engine_evaluations.clear()

        self.update()

    def get_scores(self, engine_id="static"):
        values = self.evaluations if engine_id == "static" else self.engine_evaluations.get(engine_id, {})

        root, current_moves = (
            self.position_key()
        )

        future_moves = tuple(
            move.uci()
            for move in reversed(
                self.controller.redo_stack
            )
        )

        moves = current_moves + future_moves

        scores = []

        for ply in range(len(moves) + 1):

            key = (
                root,
                moves[:ply]
            )

            scores.append(
                values.get(key)
            )

        return scores

    def graph_rect(self):

        return QRectF(
            38,
            8,
            max(1, self.width() - 50),
            max(1, self.height() - 30)
        )

    @staticmethod
    def display_score(score):

        if abs(score) >= MATE_SCORE - 1000:

            return 10.0 if score > 0 else -10.0

        return max(
            -10.0,
            min(10.0, score / 100.0)
        )

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        painter.fillRect(
            self.rect(),
            QColor(Theme.PANEL)
        )

        rect = self.graph_rect()

        scores = self.get_scores()
        curves = {key: self.get_scores(key) for key in self.series
                  if key in self.visible_series}

        known_scores = [
            self.display_score(score)
            for values in curves.values()
            for score in values
            if score is not None
        ]

        limit = max(
            2.0,
            math.ceil(
                max(
                    (abs(s) for s in known_scores),
                    default=0
                )
            )
        )

        total = max(1, len(scores) - 1)

        def get_x(ply):

            return (
                rect.left()
                + rect.width() * ply / total
            )

        def get_y(score):

            return (
                rect.center().y()
                - score / limit
                * rect.height() / 2
            )

        font = QFont("DejaVu Sans")

        font.setPixelSize(9)

        painter.setFont(font)

        # Horizontal grid
        for score in [
            limit,
            limit / 2,
            0,
            -limit / 2,
            -limit
        ]:

            y = get_y(score)

            pen = QPen(
                QColor(Theme.BORDER)
            )

            if score != 0:

                pen.setStyle(
                    Qt.PenStyle.DashLine
                )

            painter.setPen(pen)

            painter.drawLine(
                QPointF(rect.left(), y),
                QPointF(rect.right(), y)
            )

            painter.setPen(
                QColor(Theme.SECONDARY_TEXT)
            )

            painter.drawText(
                QRectF(0, y - 7, 33, 14),
                Qt.AlignmentFlag.AlignRight
                | Qt.AlignmentFlag.AlignVCenter,
                f"{score:g}"
            )

        # Independent curves; missing positions are not interpolated.
        for engine_id, values in curves.items():
            color = QColor(self.series[engine_id][1])
            pen = QPen(color)
            pen.setWidthF(1.7)
            if engine_id == "static":
                pen.setStyle(Qt.PenStyle.DashLine)
            previous = None
            for ply, score in enumerate(values):
                if score is None:
                    previous = None
                    continue
                point = QPointF(get_x(ply), get_y(self.display_score(score)))
                painter.setPen(pen)
                if previous is not None:
                    painter.drawLine(previous, point)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawEllipse(point, 2.2, 2.2)
                previous = point

        # Current position marker
        current = (
            self.controller.get_current_ply()
        )

        x = get_x(current)

        pen = QPen(
            QColor(Theme.TEXT)
        )

        pen.setStyle(
            Qt.PenStyle.DashLine
        )

        painter.setPen(pen)

        painter.drawLine(
            QPointF(x, rect.top()),
            QPointF(x, rect.bottom())
        )

        # Horizontal axis
        painter.setPen(
            QColor(Theme.SECONDARY_TEXT)
        )

        step = max(1, math.ceil(total / 8))

        ticks = list(
            range(0, len(scores), step)
        )

        if len(scores) - 1 not in ticks:

            ticks.append(len(scores) - 1)

        for ply in ticks:

            painter.drawText(
                QRectF(
                    get_x(ply) - 14,
                    rect.bottom() + 4,
                    28,
                    14
                ),
                Qt.AlignmentFlag.AlignCenter,
                str(ply)
            )

    def mousePressEvent(self, event):

        if event.button() != Qt.MouseButton.LeftButton:
            return

        rect = self.graph_rect()

        if not rect.contains(event.position()):
            return

        total = (
            self.controller.get_total_plies()
        )

        fraction = (
            event.position().x() - rect.left()
        ) / rect.width()

        fraction = max(
            0.0,
            min(1.0, fraction)
        )

        ply = round(fraction * total)

        self.position_selected.emit(ply)
