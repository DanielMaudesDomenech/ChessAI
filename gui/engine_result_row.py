from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QVBoxLayout,
    QHBoxLayout
)

from engine.evaluation import MATE_SCORE
from gui.theme import Theme


class EngineResultRow(QWidget):

    def __init__(self, info, parent=None):

        super().__init__(parent)

        self.info = info

        self.build_ui()
        self.clear()

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(3, 5, 3, 5)
        layout.setSpacing(3)

        header = QHBoxLayout()

        self.name_label = QLabel(
            self.info.name
        )

        self.name_label.setStyleSheet(
            f"color: {self.info.color};"
            "font-size: 11px;"
        )

        self.score_label = QLabel("-")

        self.score_label.setStyleSheet(
            "font-size: 13px;"
            "font-weight: bold;"
        )

        self.move_label = QLabel("-")

        self.move_label.setStyleSheet(
            f"color: {self.info.color};"
            "font-size: 12px;"
            "font-weight: bold;"
        )

        header.addWidget(self.name_label)

        header.addStretch()

        header.addWidget(self.score_label)
        header.addWidget(self.move_label)

        layout.addLayout(header)

        self.statistics_label = QLabel("-")

        self.statistics_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        self.statistics_label.setWordWrap(True)

        layout.addWidget(
            self.statistics_label
        )

        self.pv_label = QLabel("-")

        self.pv_label.setWordWrap(True)

        self.pv_label.setStyleSheet(
            f"background: {Theme.BUTTON};"
            "border-radius: 3px;"
            "font-size: 10px;"
            "padding: 4px;"
        )

        layout.addWidget(self.pv_label)

        separator = QWidget()

        separator.setFixedHeight(1)

        separator.setStyleSheet(
            f"background: {Theme.BORDER};"
        )

        layout.addWidget(separator)

    @staticmethod
    def format_score(score):

        if score is None:
            return "-"

        if abs(score) >= MATE_SCORE - 1000:

            plies = MATE_SCORE - abs(score)

            moves = max(0, (plies + 1) // 2)

            sign = "+" if score > 0 else "-"

            return f"{sign}M{moves}"

        return f"{score / 100:+.2f}"

    @staticmethod
    def format_number(number):

        if number is None:
            return "-"

        if number >= 1000000:
            return f"{number / 1000000:.1f}M"

        if number >= 1000:
            return f"{number / 1000:.1f}k"

        return str(number)

    def clear(self):

        self.score_label.setText("-")
        self.move_label.setText("-")
        self.statistics_label.setText("Ready")
        self.pv_label.setText("-")

        self.setToolTip("")

    def set_status(self, status):

        self.statistics_label.setText(status)

    def update_result(self, board, result):

        self.score_label.setText(
            self.format_score(result.score)
        )

        if (
            result.move is not None
            and result.move in board.legal_moves
        ):

            self.move_label.setText(
                board.san(result.move)
            )

        else:

            self.move_label.setText("-")

        stats = []

        if result.depth is not None:

            stats.append(
                f"d{result.depth}"
            )

        if result.simulations is not None:

            stats.append(
                f"{self.format_number(result.simulations)} sim"
            )

            stats.append(
                f"{self.format_number(result.simulations_per_second)} sim/s"
            )

        elif result.nodes is not None:

            stats.append(
                f"{self.format_number(result.nodes)} nodes"
            )

            stats.append(
                f"{self.format_number(result.nps)} n/s"
            )

        stats.append(
            f"{result.elapsed_time:.1f}s"
        )

        self.statistics_label.setText(
            " · ".join(stats)
        )

        self.pv_label.setText(
            result.pv_san or "-"
        )

        self.setToolTip(
            result.pv_san or ""
        )