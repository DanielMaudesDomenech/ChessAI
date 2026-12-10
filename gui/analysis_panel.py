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
from engine.engine_manager import EngineManager

from gui.engine_worker import EngineWorker
from gui.theme import Theme


class AnalysisPanel(QWidget):

    best_move_changed = Signal(object)
    evaluation_changed = Signal(object)

    def __init__(
        self,
        board_provider,
        parent=None
    ):

        super().__init__(parent)

        self.board_provider = board_provider

        self.worker = None
        self.search_board = None

        self.next_search_id = 0
        self.active_search_id = None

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

        layout.setContentsMargins(
            0, 0, 0, 0
        )

        layout.setSpacing(6)

        # Engine controls
        controls = QHBoxLayout()

        controls.setSpacing(4)

        self.engine_selector = QComboBox()

        for engine in EngineManager.get_engines():

            self.engine_selector.addItem(
                engine.name,
                engine.engine_id
            )

        self.time_selector = QComboBox()

        for seconds in [
            0.5, 1, 3, 5, 10, 30
        ]:

            self.time_selector.addItem(
                f"{seconds:g} s",
                float(seconds)
            )

        self.time_selector.setCurrentIndex(2)

        self.auto_button = QPushButton("Auto")

        self.auto_button.setCheckable(True)

        self.auto_button.setToolTip(
            "Automatic analysis after every move"
        )

        controls.addWidget(
            self.engine_selector, 1
        )

        controls.addWidget(
            self.time_selector
        )

        controls.addWidget(
            self.auto_button
        )

        layout.addLayout(controls)

        # Evaluation and best move
        score_layout = QHBoxLayout()

        self.evaluation_label = QLabel("-")

        self.evaluation_label.setStyleSheet(
            "font-size: 15px;"
            "font-weight: bold;"
        )

        self.best_move_label = QLabel("-")

        self.best_move_label.setStyleSheet(
            f"color: {Theme.ACCENT};"
            "font-size: 12px;"
            "font-weight: bold;"
        )

        self.status_label = QLabel("Ready")

        self.status_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        score_layout.addWidget(
            self.evaluation_label
        )

        score_layout.addWidget(
            self.best_move_label
        )

        score_layout.addStretch()

        score_layout.addWidget(
            self.status_label
        )

        layout.addLayout(score_layout)

        # Compact statistics
        self.statistics_label = QLabel("-")

        self.statistics_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        self.statistics_label.setWordWrap(True)

        layout.addWidget(
            self.statistics_label
        )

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

        layout.addWidget(
            self.pv_label
        )

        # Single search button
        self.analyze_button = QPushButton(
            "Analyze"
        )

        layout.addWidget(
            self.analyze_button
        )

        # Connections
        self.analyze_button.clicked.connect(
            self.toggle_analysis
        )

        self.auto_button.toggled.connect(
            self.auto_changed
        )

        self.engine_selector.currentIndexChanged.connect(
            self.engine_changed
        )

    @staticmethod
    def format_score(score):

        if score is None:
            return "-"

        if abs(score) >= MATE_SCORE - 1000:

            plies = MATE_SCORE - abs(score)

            moves = max(
                0,
                (plies + 1) // 2
            )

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

    def clear_results(self):

        self.best_move_changed.emit(None)

        self.best_move_label.setText("-")

        self.best_move_label.setToolTip("")

        self.statistics_label.setText("-")

        self.pv_label.setText("-")

        self.status_label.setToolTip("")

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

            score = TaperedEvaluator.evaluate(
                board
            )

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

        pending = self.pending_analysis

        game_over = (
            self.board_provider().is_game_over()
        )

        self.analyze_button.setText(
            "Stop"
            if busy or pending
            else "Analyze"
        )

        stopping = (
            busy
            and self.worker.cancel_event.is_set()
            and not pending
        )

        self.analyze_button.setEnabled(
            not stopping
            and (busy or pending or not game_over)
        )

        self.time_selector.setEnabled(
            not busy
        )

    @Slot()
    def toggle_analysis(self):

        if (
            self.worker is not None
            or self.pending_analysis
        ):

            self.stop_analysis()

        else:

            self.start_analysis()

    @Slot(bool)
    def auto_changed(self, enabled):

        if enabled:

            self.position_changed()

        else:

            self.stop_analysis()

    @Slot(int)
    def engine_changed(self, index):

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

            self.status_label.setText(
                "Game over"
            )

        elif self.auto_button.isChecked():

            self.pending_analysis = True

            self.status_label.setText(
                "Waiting"
            )

            self.analysis_timer.start(150)

        else:

            self.status_label.setText(
                "Ready"
            )

        self.update_buttons()

    @Slot()
    def run_pending_analysis(self):

        if not self.pending_analysis:
            return

        if not self.auto_button.isChecked():
            return

        if self.worker is not None:
            return

        self.pending_analysis = False

        self.start_analysis()

    @Slot()
    def start_analysis(self):

        if self.worker is not None:
            return

        self.pending_analysis = False

        self.analysis_timer.stop()

        self.search_board = (
            self.board_provider().copy()
        )

        self.clear_results()

        self.update_static_evaluation()

        if self.search_board.is_game_over():

            self.status_label.setText(
                "Game over"
            )

            self.update_buttons()

            return

        self.next_search_id += 1

        self.active_search_id = (
            self.next_search_id
        )

        engine_id = (
            self.engine_selector.currentData()
        )

        time_limit = (
            self.time_selector.currentData()
        )

        self.worker = EngineWorker(
            board=self.search_board,
            search_id=self.active_search_id,
            time_limit=time_limit,
            engine_id=engine_id,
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

        self.status_label.setText(
            "Searching"
        )

        self.update_buttons()

        self.worker.start()

    @Slot()
    def stop_analysis(self):

        self.pending_analysis = False

        self.analysis_timer.stop()

        if self.worker is not None:

            self.worker.cancel()

            self.status_label.setText(
                "Stopping"
            )

        else:

            self.status_label.setText(
                "Stopped"
            )

        self.update_buttons()

    def update_result(self, result):

        if result.move is not None:

            if result.move in self.search_board.legal_moves:

                san = self.search_board.san(
                    result.move
                )

                self.best_move_label.setText(san)

                if self.search_board.is_kingside_castling(
                    result.move
                ):

                    tooltip = "Kingside castle"

                elif self.search_board.is_queenside_castling(
                    result.move
                ):

                    tooltip = "Queenside castle"

                else:

                    tooltip = result.move.uci()

                self.best_move_label.setToolTip(
                    tooltip
                )

                self.best_move_changed.emit(
                    result.move
                )

        if result.score is not None:

            self.evaluation_label.setText(
                self.format_score(result.score)
            )

            self.evaluation_label.setToolTip(
                "Engine search evaluation"
            )

            self.evaluation_changed.emit(
                result.score
            )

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

        if result.pv_san:

            self.pv_label.setText(
                result.pv_san
            )

    @Slot(int, object)
    def on_iteration(
        self,
        search_id,
        result
    ):

        if search_id != self.active_search_id:
            return

        self.update_result(result)

    @Slot(int, object)
    def on_result(
        self,
        search_id,
        result
    ):

        if search_id != self.active_search_id:
            return

        if result.depth == 0 or result.move is None:

            self.clear_results()

            self.update_static_evaluation()

        else:

            self.update_result(result)

        messages = {
            "timeout": "Ready",
            "cancelled": "Stopped",
            "completed": "Ready",
            "max_depth": "Ready",
            "mate_found": "Mate",
            "game_over": "Game over"
        }

        self.status_label.setText(
            messages.get(
                result.stop_reason,
                result.stop_reason
            )
        )

    @Slot(int, str)
    def on_error(
        self,
        search_id,
        message
    ):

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

        if self.status_label.text() == "Stopping":

            self.status_label.setText(
                "Stopped"
            )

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