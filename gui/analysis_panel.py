import chess

from PySide6.QtCore import Slot, Signal, QTimer

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QVBoxLayout,
    QHBoxLayout
)

from engine.evaluation import MATE_SCORE
from engine.tapered_evaluation import TaperedEvaluator

from gui.engine_worker import EngineWorker
from gui.theme import Theme


class AnalysisPanel(QWidget):

    best_move_changed = Signal(object)
    evaluation_changed = Signal(object)

    def __init__(self, board_provider, parent=None):

        super().__init__(parent)

        self.board_provider = board_provider

        self.worker = None
        self.search_board = None

        self.next_search_id = 0
        self.active_search_id = None

        self.total_iteration_nodes = 0
        self.total_iteration_time = 0.0

        self.pending_analysis = False

        self.analysis_timer = QTimer(self)

        self.analysis_timer.setSingleShot(True)

        self.analysis_timer.timeout.connect(
            self.run_pending_analysis
        )

        self.build_ui()
        self.clear_results()
        self.update_buttons()

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # Engine and analysis mode
        controls = QHBoxLayout()

        controls.setSpacing(4)

        self.engine_selector = QComboBox()

        self.engine_selector.addItem(
            "Alpha-Beta",
            "alpha_beta"
        )

        self.mode_selector = QComboBox()

        self.mode_selector.addItems([
            "Instant",
            "Manual",
            "Auto"
        ])

        self.mode_selector.setCurrentText("Manual")

        self.time_selector = QComboBox()

        for label, seconds in [
            ("0.5 s", 0.5),
            ("1 s", 1.0),
            ("3 s", 3.0),
            ("5 s", 5.0),
            ("10 s", 10.0),
            ("30 s", 30.0)
        ]:

            self.time_selector.addItem(
                label, seconds
            )

        self.time_selector.setCurrentIndex(2)

        controls.addWidget(
            self.engine_selector, 1
        )

        controls.addWidget(self.mode_selector)
        controls.addWidget(self.time_selector)

        layout.addLayout(controls)

        # Evaluation and best move
        score_layout = QHBoxLayout()

        self.evaluation_label = QLabel("-")

        self.evaluation_label.setStyleSheet(
            "font-size: 16px;"
            "font-weight: bold;"
        )

        self.best_move_label = QLabel("-")

        self.best_move_label.setStyleSheet(
            f"color: {Theme.ACCENT};"
            "font-size: 13px;"
            "font-weight: bold;"
        )

        score_layout.addWidget(
            self.evaluation_label
        )

        score_layout.addWidget(
            self.best_move_label
        )

        score_layout.addStretch()

        self.status_label = QLabel("Ready")

        self.status_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        self.status_label.setWordWrap(True)

        score_layout.addWidget(
            self.status_label, 1
        )

        layout.addLayout(score_layout)

        # Compact statistics
        statistics = QHBoxLayout()

        statistics.setSpacing(5)

        self.depth_label = QLabel("-")
        self.nodes_label = QLabel("-")
        self.nps_label = QLabel("-")
        self.elapsed_label = QLabel("-")

        for label in [
            self.depth_label,
            self.nodes_label,
            self.nps_label,
            self.elapsed_label
        ]:

            label.setStyleSheet(
                f"color: {Theme.SECONDARY_TEXT};"
                "font-size: 10px;"
            )

            statistics.addWidget(label)

        self.depth_label.setToolTip(
            "Search depth"
        )

        self.nodes_label.setToolTip(
            "Searched nodes"
        )

        self.nps_label.setToolTip(
            "Nodes per second"
        )

        self.elapsed_label.setToolTip(
            "Search time"
        )

        statistics.addStretch()

        layout.addLayout(statistics)

        # Principal variation
        self.pv_label = QLabel("-")

        self.pv_label.setWordWrap(True)

        self.pv_label.setStyleSheet(
            f"background: {Theme.BUTTON};"
            f"color: {Theme.TEXT};"
            "padding: 5px;"
            "border-radius: 3px;"
            "font-size: 11px;"
        )

        layout.addWidget(self.pv_label)

        # Search buttons
        buttons = QHBoxLayout()

        buttons.setSpacing(4)

        self.analyze_button = QPushButton("Analyze")
        self.stop_button = QPushButton("Stop")

        buttons.addWidget(self.analyze_button)
        buttons.addWidget(self.stop_button)

        layout.addLayout(buttons)

        # Connections
        self.analyze_button.clicked.connect(
            self.start_analysis
        )

        self.stop_button.clicked.connect(
            self.stop_analysis
        )

        self.mode_selector.currentTextChanged.connect(
            self.mode_changed
        )

    @staticmethod
    def format_score(score):

        if abs(score) >= MATE_SCORE - 1000:

            plies = MATE_SCORE - abs(score)

            moves = max(0, (plies + 1) // 2)

            sign = "+" if score > 0 else "-"

            return f"{sign}M{moves}"

        return f"{score / 100:+.2f}"

    @staticmethod
    def format_number(number):

        if number >= 1000000:

            return f"{number / 1000000:.1f}M"

        if number >= 1000:

            return f"{number / 1000:.1f}k"

        return str(number)

    def format_move(self, move):

        if move is None:
            return "-"

        return self.search_board.san(move)

    def clear_results(self):

        self.best_move_changed.emit(None)

        self.evaluation_label.setText("-")
        self.best_move_label.setText("-")
        self.depth_label.setText("d -")
        self.nodes_label.setText("- nodes")
        self.nps_label.setText("- n/s")
        self.elapsed_label.setText("- s")
        self.pv_label.setText("-")

        self.best_move_label.setToolTip("")

        self.total_iteration_nodes = 0
        self.total_iteration_time = 0.0

    def update_static_evaluation(self):

        board = self.board_provider()

        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:

                score = MATE_SCORE

            elif outcome.winner == chess.BLACK:

                score = -MATE_SCORE

            else:

                score = 0

        else:

            score = TaperedEvaluator.evaluate(board)

        self.evaluation_label.setText(
            self.format_score(score)
        )

        self.evaluation_label.setToolTip(
            "Instant position evaluation"
        )

        self.evaluation_changed.emit(score)

        return score

    def update_buttons(self):

        busy = self.worker is not None

        instant = (
            self.mode_selector.currentText()
            == "Instant"
        )

        game_over = (
            self.board_provider().is_game_over()
        )

        self.analyze_button.setEnabled(
            not busy
            and not instant
            and not game_over
        )

        self.time_selector.setEnabled(
            not busy and not instant
        )

        self.stop_button.setEnabled(
            self.pending_analysis
            or (
                busy
                and not self.worker.cancel_event.is_set()
            )
        )

    @Slot(str)
    def mode_changed(self, mode):

        self.position_changed()

    @Slot()
    def position_changed(self):

        self.active_search_id = None

        self.pending_analysis = False

        self.analysis_timer.stop()

        if self.worker is not None:

            self.worker.cancel()

        self.clear_results()

        self.update_static_evaluation()

        board = self.board_provider()

        if board.is_game_over():

            self.status_label.setText("Game over")

        elif self.mode_selector.currentText() == "Auto":

            self.pending_analysis = True

            self.status_label.setText("Waiting")

            self.analysis_timer.start(150)

        else:

            self.status_label.setText("Ready")

        self.update_buttons()

    @Slot()
    def run_pending_analysis(self):

        if not self.pending_analysis:
            return

        if self.mode_selector.currentText() != "Auto":
            return

        if self.worker is not None:
            return

        self.pending_analysis = False

        self.start_analysis()

    @Slot()
    def start_analysis(self):

        if self.worker is not None:
            return

        if self.mode_selector.currentText() == "Instant":
            return

        self.pending_analysis = False

        self.analysis_timer.stop()

        self.search_board = (
            self.board_provider().copy()
        )

        self.clear_results()

        self.update_static_evaluation()

        if self.search_board.is_game_over():

            self.status_label.setText("Game over")

            self.update_buttons()

            return

        self.next_search_id += 1

        self.active_search_id = (
            self.next_search_id
        )

        time_limit = (
            self.time_selector.currentData()
        )

        self.worker = EngineWorker(
            board=self.search_board,
            search_id=self.active_search_id,
            time_limit=time_limit,
            parent=self
        )

        self.worker.iteration_ready.connect(
            self.on_iteration
        )

        self.worker.result_ready.connect(
            self.on_result
        )

        self.worker.error_occurred.connect(
            self.on_error
        )

        self.worker.finished.connect(
            self.on_finished
        )

        self.status_label.setText("Searching")

        self.update_buttons()

        self.worker.start()

    @Slot()
    def stop_analysis(self):

        self.pending_analysis = False

        self.analysis_timer.stop()

        if self.worker is None:

            self.status_label.setText("Stopped")

            self.update_buttons()

            return

        self.worker.cancel()

        self.status_label.setText("Stopping")

        self.update_buttons()

    def update_move(self, move):

        self.best_move_label.setText(
            self.format_move(move)
        )

        tooltip = ""

        if move is not None:

            if self.search_board.is_kingside_castling(move):

                tooltip = "Kingside castle"

            elif self.search_board.is_queenside_castling(move):

                tooltip = "Queenside castle"

            else:

                tooltip = move.uci()

        self.best_move_label.setToolTip(tooltip)

        self.best_move_changed.emit(move)

    def update_score(self, score):

        self.evaluation_label.setText(
            self.format_score(score)
        )

        self.evaluation_label.setToolTip(
            "Engine search evaluation"
        )

        self.evaluation_changed.emit(score)

    def update_statistics(
        self,
        depth,
        nodes,
        elapsed
    ):

        nps = int(
            nodes / max(elapsed, 0.000001)
        )

        self.depth_label.setText(
            f"d{depth}"
        )

        self.nodes_label.setText(
            f"{self.format_number(nodes)} nodes"
        )

        self.nps_label.setText(
            f"{self.format_number(nps)} n/s"
        )

        self.elapsed_label.setText(
            f"{elapsed:.1f}s"
        )

    @Slot(int, object)
    def on_iteration(self, search_id, result):

        if search_id != self.active_search_id:
            return

        self.total_iteration_nodes += result.nodes

        self.total_iteration_time += (
            result.elapsed_time
        )

        self.update_move(result.move)

        self.update_score(result.score)

        self.update_statistics(
            result.depth,
            self.total_iteration_nodes,
            self.total_iteration_time
        )

        self.pv_label.setText(
            "Searching..."
        )

    @Slot(int, object)
    def on_result(self, search_id, result):

        if search_id != self.active_search_id:
            return

        if result.depth == 0:

            self.clear_results()

            self.update_static_evaluation()

            self.status_label.setText(
                "Stopped"
            )

            return

        self.update_move(result.move)

        self.update_score(result.score)

        self.update_statistics(
            result.depth,
            result.nodes,
            result.elapsed_time
        )

        self.pv_label.setText(
            result.pv_san or "-"
        )

        messages = {
            "timeout": "Ready",
            "cancelled": "Stopped",
            "mate_found": "Mate",
            "game_over": "Game over",
            "max_depth": "Ready"
        }

        self.status_label.setText(
            messages.get(
                result.stop_reason,
                result.stop_reason
            )
        )

    @Slot(int, str)
    def on_error(self, search_id, message):

        if search_id != self.active_search_id:
            return

        self.status_label.setText("Error")

        self.status_label.setToolTip(message)

    @Slot()
    def on_finished(self):

        worker = self.sender()

        if worker is not self.worker:
            return

        self.worker = None
        self.active_search_id = None

        worker.deleteLater()

        self.update_buttons()

        if self.pending_analysis:

            self.analysis_timer.start(150)

    def shutdown(self):

        self.pending_analysis = False

        self.analysis_timer.stop()

        self.active_search_id = None

        if self.worker is None:
            return True

        self.worker.cancel()

        return self.worker.wait(3000)