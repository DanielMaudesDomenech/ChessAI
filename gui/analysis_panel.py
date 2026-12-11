import chess

from PySide6.QtCore import Signal, QTimer, QSettings

from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QPushButton,
    QComboBox,
    QVBoxLayout,
    QHBoxLayout,
    QScrollArea
)

from engine.evaluation import MATE_SCORE
from engine.tapered_evaluation import TaperedEvaluator
from engine.engine_manager import EngineManager

from gui.engine_session_worker import (
    EngineSessionWorker
)

from gui.engine_selector import EngineSelector
from gui.engine_result_row import EngineResultRow
from gui.theme import Theme


class AnalysisPanel(QWidget):

    best_move_changed = Signal(object)
    evaluation_changed = Signal(object)

    static_evaluation_changed = Signal(object)

    engine_move_changed = Signal(str, object)
    engine_evaluation_changed = Signal(str, object)

    def __init__(self, board_provider, parent=None):

        super().__init__(parent)

        self.board_provider = board_provider

        self.sessions = {}

        self.ready_engines = set()
        self.closing_engines = set()
        self.failed_engines = set()

        self.active_searches = {}
        self.search_ids = {}
        self.search_boards = {}

        self.results = {}
        self.rows = {}

        self.pending = set()

        self.next_search_id = 0

        self.static_score = 0

        self.shutting_down = False

        self.analysis_timer = QTimer(self)

        self.analysis_timer.setSingleShot(True)

        self.analysis_timer.timeout.connect(
            self.run_pending_analysis
        )

        self.build_ui()

        self.update_visible_engines()
        self.update_buttons()

        QTimer.singleShot(
            0,
            self.initialize_selected_engines
        )

    def build_ui(self):

        layout = QVBoxLayout(self)

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        # Engine selection
        controls = QHBoxLayout()

        controls.setSpacing(4)

        self.engine_selector = EngineSelector()

        controls.addWidget(
            self.engine_selector, 1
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

        controls.addWidget(
            self.time_selector
        )

        self.auto_button = QPushButton("Auto")

        self.auto_button.setCheckable(True)

        self.auto_button.setToolTip(
            "Analyze automatically after each move"
        )

        controls.addWidget(
            self.auto_button
        )

        layout.addLayout(controls)

        # Reference evaluation
        summary = QHBoxLayout()

        self.evaluation_label = QLabel("-")

        self.evaluation_label.setStyleSheet(
            "font-size: 13px;"
            "font-weight: bold;"
        )

        self.settings = QSettings("ChessAI", "ChessAI")
        self.reference_selector = QComboBox()
        self.reference_selector.setToolTip("Engine controlling the advantage bar")
        self.reference_selector.addItem("Auto", "auto")
        self.reference_selector.addItem("Static", "static")
        for info in EngineManager.get_engines():
            self.reference_selector.addItem(info.name, info.engine_id)
        saved = self.settings.value("analysis/reference", "auto", type=str)
        self.reference_selector.setCurrentIndex(max(0, self.reference_selector.findData(saved)))
        self.reference_label = QLabel("Instant")

        self.reference_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        summary.addWidget(
            self.evaluation_label
        )

        summary.addWidget(
            self.reference_label
        )

        summary.addStretch()

        self.status_label = QLabel("Ready")

        self.status_label.setStyleSheet(
            f"color: {Theme.SECONDARY_TEXT};"
            "font-size: 10px;"
        )

        summary.addWidget(
            self.status_label
        )

        layout.addLayout(summary)
        reference_row = QHBoxLayout()
        reference_row.addWidget(QLabel("Reference"))
        reference_row.addWidget(self.reference_selector, 1)
        layout.addLayout(reference_row)
        self.reference_selector.currentIndexChanged.connect(self.reference_changed)

        # Engine results
        self.scroll_area = QScrollArea()

        self.scroll_area.setWidgetResizable(True)

        self.scroll_area.setFrameShape(
            QScrollArea.Shape.NoFrame
        )

        self.scroll_area.setMaximumHeight(300)

        self.results_widget = QWidget()

        self.results_layout = QVBoxLayout(
            self.results_widget
        )

        self.results_layout.setContentsMargins(
            0, 0, 0, 0
        )

        self.results_layout.setSpacing(0)

        for info in EngineManager.get_engines():

            row = EngineResultRow(info)

            self.rows[info.engine_id] = row

            self.results_layout.addWidget(row)

        self.results_layout.addStretch()

        self.scroll_area.setWidget(
            self.results_widget
        )

        layout.addWidget(self.scroll_area)

        # Analyze / Stop
        self.analyze_button = QPushButton(
            "Analyze"
        )

        layout.addWidget(
            self.analyze_button
        )

        self.engine_selector.selection_changed.connect(
            self.selection_changed
        )

        self.auto_button.toggled.connect(
            self.auto_changed
        )

        self.analyze_button.clicked.connect(
            self.toggle_analysis
        )

    def selected_engines(self):

        return self.engine_selector.selected_engines()

    def initialize_selected_engines(self):

        if self.shutting_down:
            return

        for engine_id in self.selected_engines():

            self.open_session(engine_id)

        self.update_status()

    def open_session(self, engine_id):

        if self.shutting_down:
            return

        if engine_id in self.sessions:
            return

        if engine_id in self.failed_engines:
            return

        session = EngineSessionWorker(
            engine_id,
            parent=self
        )

        self.sessions[engine_id] = session

        session.ready.connect(
            self.on_session_ready
        )

        session.iteration_ready.connect(
            self.on_iteration
        )

        session.result_ready.connect(
            self.on_result
        )

        session.search_finished.connect(
            self.on_search_finished
        )

        session.error_occurred.connect(
            self.on_error
        )

        session.finished.connect(
            self.on_session_closed
        )

        self.rows[engine_id].set_status(
            "Loading..."
        )

        session.start()

    def close_session(self, engine_id):

        session = self.sessions.get(
            engine_id
        )

        if session is None:
            return

        self.closing_engines.add(
            engine_id
        )

        self.ready_engines.discard(
            engine_id
        )

        self.pending.discard(engine_id)

        self.search_ids.pop(
            engine_id, None
        )

        session.close_session()

    def on_session_ready(self, engine_id):

        if self.shutting_down:
            return

        if engine_id in self.closing_engines:
            return

        if engine_id not in self.selected_engines():
            return

        self.ready_engines.add(
            engine_id
        )

        self.rows[engine_id].set_status(
            "Ready"
        )

        self.run_pending_analysis()

    def on_session_closed(self):

        session = self.sender()

        engine_id = session.engine_id

        if self.sessions.get(engine_id) is not session:
            return

        was_closing = (
            engine_id in self.closing_engines
        )

        self.sessions.pop(
            engine_id, None
        )

        self.ready_engines.discard(engine_id)
        self.closing_engines.discard(engine_id)

        self.active_searches.pop(
            engine_id, None
        )

        self.search_ids.pop(
            engine_id, None
        )

        self.search_boards.pop(
            engine_id, None
        )

        session.deleteLater()

        if self.shutting_down:
            return

        if (
            was_closing
            and engine_id in self.selected_engines()
        ):

            self.open_session(engine_id)

        self.update_status()

    def update_visible_engines(self):

        selected = self.selected_engines()

        for engine_id, row in self.rows.items():

            row.setVisible(
                engine_id in selected
            )

        count = len(selected)

        self.scroll_area.setVisible(
            count > 0
        )

        self.scroll_area.setFixedHeight(
            min(300, count * 88)
        )

    def update_static_evaluation(self):

        board = self.board_provider()

        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:

                self.static_score = MATE_SCORE

            elif outcome.winner == chess.BLACK:

                self.static_score = -MATE_SCORE

            else:

                self.static_score = 0

        else:

            self.static_score = (
                TaperedEvaluator.evaluate(board)
            )

        self.static_evaluation_changed.emit(
            self.static_score
        )

        self.update_reference()

        return self.static_score

    def update_reference(self):
        score = self.static_score
        move = None
        reference = "Instant"
        color = Theme.SECONDARY_TEXT
        selected = self.selected_engines()
        engine_id = self.reference_selector.currentData()
        if engine_id == "auto":
            engine_id = selected[0] if selected else "static"
        if engine_id in selected:
            result = self.results.get(engine_id)
            if result is not None:
                info = EngineManager.get_info(engine_id)
                if result.score is not None:
                    score = result.score
                    reference = info.name
                    color = info.color
                move = result.move
        self.evaluation_label.setText(EngineResultRow.format_score(score))
        self.reference_label.setText(reference)
        self.reference_label.setStyleSheet(f"color: {color}; font-size: 10px;")
        self.evaluation_changed.emit(score)
        self.best_move_changed.emit(move)

    def reference_changed(self, index):
        self.settings.setValue("analysis/reference", self.reference_selector.currentData())
        self.update_reference()

    def update_buttons(self):

        busy = bool(
            self.active_searches
            or self.pending
        )

        selected = self.selected_engines()

        game_over = (
            self.board_provider().is_game_over()
        )

        self.analyze_button.setText(
            "Stop" if busy else "Analyze"
        )

        self.analyze_button.setEnabled(
            not self.shutting_down
            and (
                busy
                or (
                    bool(selected)
                    and not game_over
                )
            )
        )

        self.time_selector.setEnabled(
            not busy
        )

    def update_status(self):

        selected = set(
            self.selected_engines()
        )

        loading = (
            selected
            - self.ready_engines
            - self.failed_engines
        )

        if self.active_searches:

            self.status_label.setText(
                "Searching"
            )

        elif loading:

            self.status_label.setText(
                "Loading..."
            )

        elif self.pending:

            self.status_label.setText(
                "Waiting"
            )

        elif self.board_provider().is_game_over():

            self.status_label.setText(
                "Game over"
            )

        elif not selected:

            self.status_label.setText(
                "Instant"
            )

        elif selected & self.failed_engines:

            self.status_label.setText(
                "Engine error"
            )

        else:

            self.status_label.setText(
                "Ready"
            )

        self.update_buttons()

    def clear_engine(self, engine_id):

        self.results.pop(
            engine_id, None
        )

        self.rows[engine_id].clear()

        if engine_id in self.failed_engines:

            self.rows[engine_id].set_status(
                "Error"
            )

        elif engine_id not in self.ready_engines:

            self.rows[engine_id].set_status(
                "Loading..."
            )

        self.engine_move_changed.emit(
            engine_id, None
        )

    def selection_changed(self, selected):

        selected = set(selected)

        for engine_id in self.rows:

            if engine_id not in selected:

                self.failed_engines.discard(
                    engine_id
                )

                self.pending.discard(
                    engine_id
                )

                self.close_session(
                    engine_id
                )

                self.clear_engine(
                    engine_id
                )

        for engine_id in selected:

            self.open_session(engine_id)

        self.update_visible_engines()

        if (
            self.auto_button.isChecked()
            and not self.board_provider().is_game_over()
        ):

            for engine_id in selected:

                if (
                    engine_id not in self.results
                    and engine_id not in self.active_searches
                    and engine_id not in self.failed_engines
                ):

                    self.pending.add(engine_id)

            self.analysis_timer.start(150)

        self.update_reference()
        self.update_status()

    def auto_changed(self, enabled):

        if enabled:

            self.position_changed()

        else:

            self.stop_analysis()

    def cancel_active_searches(self):

        for engine_id, search_id in list(
            self.active_searches.items()
        ):

            session = self.sessions.get(
                engine_id
            )

            if session is not None:

                session.cancel(search_id)

    def position_changed(self):

        self.analysis_timer.stop()

        self.pending.clear()

        self.search_ids.clear()

        self.cancel_active_searches()

        for engine_id in self.rows:

            self.clear_engine(engine_id)

        self.update_static_evaluation()

        if (
            self.auto_button.isChecked()
            and not self.board_provider().is_game_over()
        ):

            self.pending.update(
                engine_id
                for engine_id in self.selected_engines()
                if engine_id not in self.failed_engines
            )

            self.analysis_timer.start(150)

        self.update_status()

    def toggle_analysis(self):

        if self.active_searches or self.pending:

            self.stop_analysis()

        else:

            self.start_analysis()

    def start_analysis(self):

        if self.board_provider().is_game_over():
            return

        for engine_id in self.selected_engines():

            self.failed_engines.discard(
                engine_id
            )

            self.open_session(engine_id)

            self.pending.add(engine_id)

        self.run_pending_analysis()

    def run_pending_analysis(self):

        if self.shutting_down:
            return

        selected = set(
            self.selected_engines()
        )

        self.pending.intersection_update(
            selected
        )

        self.pending.difference_update(
            self.failed_engines
        )

        if self.board_provider().is_game_over():

            self.pending.clear()

            self.update_status()

            return

        for engine_id in self.selected_engines():

            if engine_id not in self.pending:
                continue

            if engine_id not in self.ready_engines:
                continue

            if engine_id in self.active_searches:
                continue

            if engine_id in self.closing_engines:
                continue

            self.pending.discard(engine_id)

            self.start_engine(engine_id)

        self.update_status()

    def start_engine(self, engine_id):

        session = self.sessions.get(
            engine_id
        )

        if session is None:
            return

        board = self.board_provider().copy()

        self.clear_engine(engine_id)

        self.next_search_id += 1

        search_id = self.next_search_id

        self.search_ids[engine_id] = (
            search_id
        )

        self.active_searches[engine_id] = (
            search_id
        )

        self.search_boards[engine_id] = (
            board
        )

        accepted = session.submit(
            search_id,
            board,
            self.time_selector.currentData()
        )

        if not accepted:

            self.active_searches.pop(
                engine_id, None
            )

            self.search_ids.pop(
                engine_id, None
            )

            self.pending.add(engine_id)

            return

        self.rows[engine_id].set_status(
            "Searching..."
        )

        self.update_reference()

    def stop_analysis(self):

        self.analysis_timer.stop()

        self.pending.clear()

        self.cancel_active_searches()

        self.update_status()

    def valid_result(self, engine_id, search_id):

        return (
            not self.shutting_down
            and engine_id in self.selected_engines()
            and self.search_ids.get(engine_id)
            == search_id
        )

    def update_result(self, engine_id, result):

        board = self.search_boards.get(
            engine_id
        )

        if board is None:
            return

        self.results[engine_id] = result

        self.rows[engine_id].update_result(
            board, result
        )

        self.engine_move_changed.emit(
            engine_id,
            result.move
        )

        if result.score is not None:

            self.engine_evaluation_changed.emit(
                engine_id,
                result.score
            )

        self.update_reference()

    def on_iteration(self, search_id, result):

        engine_id = result.engine_id

        if not self.valid_result(
            engine_id, search_id
        ):

            return

        self.update_result(
            engine_id, result
        )

    def on_result(self, search_id, result):

        engine_id = result.engine_id

        if not self.valid_result(
            engine_id, search_id
        ):

            return

        if (
            result.move is not None
            and result.depth != 0
        ):

            self.update_result(
                engine_id, result
            )

        elif engine_id not in self.results:

            self.rows[engine_id].set_status(
                "Stopped"
                if result.stop_reason == "cancelled"
                else "No completed search"
            )

    def on_search_finished(self, search_id):

        engine_id = None

        for current_engine, active_id in (
            self.active_searches.items()
        ):

            if active_id == search_id:

                engine_id = current_engine

                break

        if engine_id is None:
            return

        self.active_searches.pop(
            engine_id, None
        )

        self.search_ids.pop(
            engine_id, None
        )

        self.search_boards.pop(
            engine_id, None
        )

        if engine_id not in self.results:

            if engine_id not in self.failed_engines:

                self.rows[engine_id].set_status(
                    "Ready"
                )

        self.run_pending_analysis()

    def on_error(self, search_id, message):

        session = self.sender()

        engine_id = session.engine_id

        if self.sessions.get(engine_id) is not session:
            return

        if engine_id in self.closing_engines:
            return

        self.failed_engines.add(engine_id)

        self.ready_engines.discard(engine_id)

        self.pending.discard(engine_id)

        self.active_searches.pop(
            engine_id, None
        )

        self.search_ids.pop(
            engine_id, None
        )

        self.rows[engine_id].set_status(
            "Error"
        )

        self.rows[engine_id].setToolTip(
            message
        )

        self.update_status()

    def begin_shutdown(self):
        self.shutting_down = True
        self.analysis_timer.stop()
        self.pending.clear()
        self.search_ids.clear()

        self.auto_button.setEnabled(False)
        self.analyze_button.setEnabled(False)
        self.engine_selector.setEnabled(False)
        self.time_selector.setEnabled(False)
        self.reference_selector.setEnabled(False)
        self.status_label.setText("Closing...")

        for session in list(self.sessions.values()):
            session.close_session()

    def is_shutdown_complete(self):
        return not any(
            session.isRunning()
            for session in self.sessions.values()
        )
