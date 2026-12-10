import chess

from PySide6.QtCore import Qt, QTimer

from PySide6.QtGui import (
    QShortcut,
    QKeySequence
)

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QTabWidget,
    QSplitter,
    QFileDialog,
    QMessageBox
)

from gui.theme import Theme
from gui.board_container import BoardContainer
from gui.analysis_panel import AnalysisPanel
from gui.history_panel import HistoryPanel
from gui.evaluation_chart import EvaluationChart


class MainWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.closing = False
        self.shutdown_complete = False

        self.setWindowTitle("ChessAI")

        self.resize(1280, 900)

        self.setMinimumSize(740, 540)

        self.setStyleSheet(Theme.STYLESHEET)

        self.shortcuts = []

        self.build_ui()

        self.connect_signals()

        self.create_shortcuts()

        self.update_history()

        self.analysis_panel.update_static_evaluation()

    def build_ui(self):

        central = QWidget()

        root_layout = QVBoxLayout(central)

        root_layout.setContentsMargins(
            10, 4, 10, 8
        )

        root_layout.setSpacing(5)

        self.setCentralWidget(central)

        # Navigation tabs
        self.tabs = QTabWidget()

        self.tabs.setDocumentMode(True)

        self.tabs.addTab(
            self.create_placeholder(
                "Play",
                "Engine games will be added next."
            ),
            "Play"
        )

        self.tabs.addTab(
            self.create_analysis_view(),
            "Analysis"
        )

        self.tabs.addTab(
            self.create_placeholder(
                "Compare",
                "Engine comparison and benchmarks."
            ),
            "Compare"
        )

        self.tabs.addTab(
            self.create_placeholder(
                "Training",
                "Neural networks and self-play."
            ),
            "Training"
        )

        self.tabs.setCurrentIndex(1)

        self.exit_button = QPushButton("Exit")

        self.exit_button.setFixedWidth(55)

        self.exit_button.setToolTip(
            "Close ChessAI and release engine resources (Ctrl+Q)"
        )

        self.exit_button.setShortcut("Ctrl+Q")

        self.exit_button.clicked.connect(self.close)

        self.tabs.setCornerWidget(
        self.exit_button,
        Qt.Corner.TopRightCorner
        )

        root_layout.addWidget(self.tabs)

    def create_placeholder(self, title, description):

        widget = QWidget()

        layout = QVBoxLayout(widget)

        layout.addStretch()

        label = QLabel(title)

        label.setObjectName("appTitle")

        label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(label)

        description_label = QLabel(
            description
        )

        description_label.setObjectName(
            "subtitle"
        )

        description_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(description_label)

        layout.addStretch()

        return widget

    def create_analysis_view(self):

        view = QWidget()

        layout = QVBoxLayout(view)

        layout.setContentsMargins(
            0, 4, 0, 0
        )

        layout.setSpacing(4)

        # Vertical splitter
        self.vertical_splitter = QSplitter(
            Qt.Orientation.Vertical
        )

        self.vertical_splitter.setHandleWidth(3)

        self.vertical_splitter.setChildrenCollapsible(
            False
        )

        layout.addWidget(
            self.vertical_splitter
        )

        # Board and side panel
        self.horizontal_splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        self.horizontal_splitter.setHandleWidth(3)

        self.horizontal_splitter.setChildrenCollapsible(
            False
        )

        self.board_container = BoardContainer()

        self.board = (
            self.board_container.chess_board
        )

        self.evaluation_bar = (
            self.board_container.evaluation_bar
        )

        self.horizontal_splitter.addWidget(
            self.board_container
        )

        self.horizontal_splitter.addWidget(
            self.create_side_panel()
        )

        self.horizontal_splitter.setStretchFactor(
            0, 1
        )

        self.horizontal_splitter.setStretchFactor(
            1, 0
        )

        self.horizontal_splitter.setSizes([
            900, 340
        ])

        self.vertical_splitter.addWidget(
            self.horizontal_splitter
        )

        # Evaluation graph
        self.chart_container = QWidget()

        chart_layout = QVBoxLayout(
            self.chart_container
        )

        chart_layout.setContentsMargins(
            0, 0, 0, 0
        )

        chart_layout.setSpacing(4)

        chart_header = QHBoxLayout()

        chart_title = QLabel("Static evaluation")

        chart_title.setObjectName(
            "sectionTitle"
        )

        self.chart_toggle = QPushButton("Hide")

        self.chart_toggle.setFixedWidth(48)

        self.chart_toggle.clicked.connect(
            self.toggle_chart
        )

        chart_header.addWidget(chart_title)

        chart_header.addStretch()

        chart_header.addWidget(
            self.chart_toggle
        )

        chart_layout.addLayout(chart_header)

        self.evaluation_chart = EvaluationChart(
            self.board.controller
        )

        chart_layout.addWidget(
            self.evaluation_chart, 1
        )

        self.vertical_splitter.addWidget(
            self.chart_container
        )

        self.vertical_splitter.setStretchFactor(
            0, 1
        )

        self.vertical_splitter.setStretchFactor(
            1, 0
        )

        self.vertical_splitter.setSizes([
            720, 140
        ])

        return view

    def create_side_panel(self):

        side_panel = QWidget()

        side_panel.setObjectName("sidePanel")

        side_panel.setMinimumWidth(280)

        side_panel.setMaximumWidth(440)

        layout = QVBoxLayout(side_panel)

        layout.setContentsMargins(
            8, 8, 8, 8
        )

        layout.setSpacing(6)

        # Engine panel
        self.analysis_panel = AnalysisPanel(
            board_provider=lambda: self.board.board,
            parent=side_panel
        )

        layout.addWidget(self.analysis_panel)

        # Game status
        self.status_label = QLabel()

        self.status_label.setObjectName(
            "statusLabel"
        )

        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.status_label.setWordWrap(True)

        layout.addWidget(self.status_label)

        # Move history
        self.history_panel = HistoryPanel()

        layout.addWidget(
            self.history_panel, 1
        )

        # Current position
        self.position_label = QLabel()

        self.position_label.setObjectName(
            "subtitle"
        )

        self.position_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        layout.addWidget(self.position_label)

        # History navigation
        navigation = QHBoxLayout()

        navigation.setSpacing(4)

        self.first_button = QPushButton("|<")
        self.undo_button = QPushButton("<")
        self.redo_button = QPushButton(">")
        self.last_button = QPushButton(">|")

        self.first_button.setToolTip(
            "Initial position"
        )

        self.undo_button.setToolTip(
            "Previous move"
        )

        self.redo_button.setToolTip(
            "Next move"
        )

        self.last_button.setToolTip(
            "Final position"
        )

        for button in [
            self.first_button,
            self.undo_button,
            self.redo_button,
            self.last_button
        ]:

            navigation.addWidget(button)

        layout.addLayout(navigation)

        # Game and file controls
        controls = QHBoxLayout()

        controls.setSpacing(4)

        self.new_game_button = QPushButton(
            "New"
        )

        self.new_game_button.setObjectName(
            "primaryButton"
        )

        self.save_button = QPushButton("Save")

        self.load_button = QPushButton("Load")

        self.new_game_button.setToolTip(
            "New game"
        )

        self.save_button.setToolTip(
            "Save PGN"
        )

        self.load_button.setToolTip(
            "Load PGN"
        )

        controls.addWidget(
            self.new_game_button
        )

        controls.addWidget(
            self.load_button
        )

        controls.addWidget(
            self.save_button
        )

        layout.addLayout(controls)

        return side_panel

    def connect_signals(self):

        # Game controls
        self.new_game_button.clicked.connect(
            self.new_game
        )

        self.first_button.clicked.connect(
            self.go_to_start
        )

        self.undo_button.clicked.connect(
            self.previous_move
        )

        self.redo_button.clicked.connect(
            self.next_move
        )

        self.last_button.clicked.connect(
            self.go_to_end
        )

        self.save_button.clicked.connect(
            self.save_game
        )

        self.load_button.clicked.connect(
            self.load_game
        )

        # History
        self.history_panel.move_selected.connect(
            self.go_to_position
        )

        self.evaluation_chart.position_selected.connect(
            self.go_to_position
        )

        # Board events
        self.board.move_made.connect(
            self.update_history
        )

        self.board.move_made.connect(
            self.analysis_panel.position_changed
        )

        # Engine events
        self.analysis_panel.best_move_changed.connect(
            self.board.set_best_move
        )

        self.analysis_panel.evaluation_changed.connect(
            self.evaluation_bar.set_score
        )

        self.analysis_panel.static_evaluation_changed.connect(
            self.evaluation_chart.record_score
        )

        self.tabs.currentChanged.connect(
            self.tab_changed
        )

    def tab_changed(self, index):

        if index != 1:

            self.analysis_panel.stop_analysis()

        else:

            self.analysis_panel.position_changed()

    def toggle_chart(self):

        visible = self.evaluation_chart.isVisible()

        self.evaluation_chart.setVisible(
            not visible
        )

        self.chart_toggle.setText(
            "Show" if visible else "Hide"
        )

        if visible:

            self.vertical_splitter.setSizes([
                max(
                    1,
                    self.vertical_splitter.height() - 30
                ),
                30
            ])

        else:

            self.vertical_splitter.setSizes([
                720, 140
            ])

    def create_shortcuts(self):

        self.undo_button.setShortcut("Ctrl+Z")

        self.redo_button.setShortcut(
            "Ctrl+Shift+Z"
        )

        self.save_button.setShortcut("Ctrl+S")

        self.load_button.setShortcut("Ctrl+O")

        shortcuts = [
            ("Left", self.previous_move),
            ("Right", self.next_move),
            ("Home", self.go_to_start),
            ("End", self.go_to_end)
        ]

        for sequence, callback in shortcuts:

            shortcut = QShortcut(
                QKeySequence(sequence),
                self
            )

            shortcut.activated.connect(
                callback
            )

            self.shortcuts.append(shortcut)

    def update_history(self):

        controller = self.board.controller

        moves = controller.get_move_history()

        current = controller.get_current_ply()

        total = controller.get_total_plies()

        initial = self.board.board.root()

        self.history_panel.update_history(
            moves,
            current,
            initial.fullmove_number,
            initial.turn
        )

        self.position_label.setText(
            f"{current} / {total}"
        )

        self.first_button.setEnabled(
            controller.can_undo()
        )

        self.undo_button.setEnabled(
            controller.can_undo()
        )

        self.redo_button.setEnabled(
            controller.can_redo()
        )

        self.last_button.setEnabled(
            controller.can_redo()
        )

        board = self.board.board

        outcome = board.outcome()

        if outcome is not None:

            if outcome.winner == chess.WHITE:

                status = "White wins"

            elif outcome.winner == chess.BLACK:

                status = "Black wins"

            else:

                status = "Draw"

        else:

            status = (
                "White to move"
                if board.turn == chess.WHITE
                else "Black to move"
            )

            if board.is_check():

                status += " · Check"

        if current < total:

            status += " · Review"

        self.status_label.setText(status)

        color = (
            Theme.CHECK
            if board.is_check()
            else Theme.SECONDARY_TEXT
        )

        self.status_label.setStyleSheet(
            f"color: {color};"
            "font-size: 11px;"
        )

        self.evaluation_chart.update()

    def go_to_position(self, ply):

        if self.tabs.currentIndex() != 1:
            return

        controller = self.board.controller

        if ply == controller.get_current_ply():
            return

        if controller.go_to_ply(ply):

            self.board.refresh_board()

    def go_to_start(self):

        self.go_to_position(0)

    def go_to_end(self):

        self.go_to_position(
            self.board.controller.get_total_plies()
        )

    def previous_move(self):

        self.go_to_position(
            self.board.controller.get_current_ply() - 1
        )

    def next_move(self):

        self.go_to_position(
            self.board.controller.get_current_ply() + 1
        )

    def confirm_new_position(self):

        controller = self.board.controller

        has_moves = (
            controller.get_total_plies() > 0
        )

        changed_position = (
            self.board.board.fen()
            != chess.STARTING_FEN
        )

        if not has_moves and not changed_position:

            return True

        answer = QMessageBox.question(
            self,
            "ChessAI",
            "Discard the current game?",
            QMessageBox.StandardButton.Yes
            | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )

        return (
            answer
            == QMessageBox.StandardButton.Yes
        )

    def new_game(self):

        if self.tabs.currentIndex() != 1:
            return

        if not self.confirm_new_position():
            return

        self.evaluation_chart.clear()

        self.board.reset_game()

    def save_game(self):

        if self.tabs.currentIndex() != 1:
            return

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save game",
            "",
            "PGN files (*.pgn)"
        )

        if not filename:
            return

        if not filename.lower().endswith(".pgn"):

            filename += ".pgn"

        try:

            self.board.controller.save_game(
                filename
            )

        except (OSError, ValueError) as error:

            QMessageBox.warning(
                self,
                "Save error",
                str(error)
            )

    def load_game(self):

        if self.tabs.currentIndex() != 1:
            return

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Load game",
            "",
            "PGN files (*.pgn)"
        )

        if not filename:
            return

        if not self.confirm_new_position():
            return

        try:

            self.board.controller.load_game(
                filename
            )

            self.evaluation_chart.clear()

            self.board.refresh_board()

        except (OSError, ValueError) as error:

            QMessageBox.warning(
                self,
                "Load error",
                str(error)
            )
            
    def closeEvent(self, event):
        if self.shutdown_complete:
            event.accept()
            return

        event.ignore()

        if self.closing:
            return

        self.closing = True
        self.exit_button.setText("Closing...")
        self.exit_button.setEnabled(False)
        self.centralWidget().setEnabled(False)
        self.analysis_panel.begin_shutdown()

        QTimer.singleShot(100, self.check_shutdown)

    def check_shutdown(self):
        if self.analysis_panel.is_shutdown_complete():
            self.shutdown_complete = True
            self.close()
            return

        QTimer.singleShot(100, self.check_shutdown)