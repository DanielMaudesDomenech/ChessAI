import chess

from PySide6.QtCore import Qt, QTimer, QSize, QRectF, QPointF

from PySide6.QtGui import (
    QShortcut,
    QKeySequence, QIcon, QPixmap, QPainter, QPen, QColor
)

from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QStackedWidget,
    QButtonGroup,
    QSplitter,
    QFileDialog,
    QMessageBox,
    QMenu, QToolButton
)

from gui.theme import Theme
from gui.workspace import Workspace, WorkspaceBoard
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
        self.root_layout = root_layout

        root_layout.setContentsMargins(14, 12, 14, 10)

        root_layout.setSpacing(5)

        self.setCentralWidget(central)

        # Independent navigation bar; no native tab frame.
        self.navigation_bar = QWidget(central)
        self.navigation_bar.setFixedHeight(34)
        navigation = QHBoxLayout(self.navigation_bar)
        navigation.setContentsMargins(0, 0, 0, 0)
        navigation.setSpacing(0)

        # Keep the existing currentIndex/currentChanged interface.
        self.tabs = QStackedWidget(central)
        self.tabs.addWidget(self.create_placeholder(
            "Play", "Engine games will be added next."
        ))
        self.tabs.addWidget(self.create_analysis_view())
        self.tabs.addWidget(self.create_placeholder(
            "Compare", "Engine comparison and benchmarks."
        ))
        self.tabs.addWidget(self.create_placeholder(
            "Training", "Neural networks and self-play."
        ))

        self.navigation_group = QButtonGroup(self)
        self.navigation_group.setExclusive(True)
        for index, name in enumerate(("Play", "Analysis", "Compare", "Training")):
            button = QPushButton(name, self.navigation_bar)
            button.setCheckable(True)
            button.setFixedHeight(32)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setStyleSheet(f"""
                QPushButton {{
                    background: transparent;
                    color: {Theme.SECONDARY_TEXT};
                    border: none;
                    border-radius: 0px;
                    border-bottom: 2px solid transparent;
                    padding: 0px 16px;
                }}
                QPushButton:hover {{ color: {Theme.TEXT}; }}
                QPushButton:checked {{
                    color: {Theme.ACCENT};
                    border-bottom: 2px solid {Theme.ACCENT};
                }}
                QPushButton:focus {{ border-top: 1px solid {Theme.BORDER}; }}
            """)
            self.navigation_group.addButton(button, index)
            navigation.addWidget(button, 0, Qt.AlignmentFlag.AlignVCenter)

        self.navigation_group.idClicked.connect(self.tabs.setCurrentIndex)
        self.tabs.currentChanged.connect(self.sync_navigation)
        self.tabs.setCurrentIndex(1)
        self.sync_navigation(1)
        navigation.addStretch()

        self.exit_button = QToolButton()
        self.exit_button.setObjectName("exitButton")
        self.exit_button.setFixedSize(32, 30)
        self.exit_button.setIconSize(QSize(20, 20))
        self.exit_button.setAccessibleName("Exit ChessAI")
        self.exit_button.setToolTip("Close ChessAI safely (Ctrl+Q)")
        self.exit_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.exit_button.setStyleSheet("""
            QToolButton#exitButton { background: transparent; border: none; border-radius: 5px; }
            QToolButton#exitButton:hover { background: #382126; }
            QToolButton#exitButton:pressed { background: #502930; }
            QToolButton#exitButton:disabled { background: transparent; }
        """)
        self.exit_button.setIcon(self.exit_icon())
        
        self.exit_button.clicked.connect(self.close)
        navigation.addWidget(self.exit_button, 0, Qt.AlignmentFlag.AlignVCenter)

        self.exit_angle = 0
        self.exit_timer = QTimer(self)
        self.exit_timer.setInterval(80)
        self.exit_timer.timeout.connect(self.animate_exit)

        root_layout.addWidget(self.navigation_bar)
        root_layout.addWidget(self.tabs, 1)
        self.workspace = Workspace(self, navigation)

    def sync_navigation(self, index):
        button = self.navigation_group.button(index)
        if button is not None:
            button.setChecked(True)

    @staticmethod
    def exit_icon(angle=None):
        icon = QIcon()
        for mode, color in [(QIcon.Mode.Normal, "#8995A3"),
                            (QIcon.Mode.Active, "#F87171"),
                            (QIcon.Mode.Disabled, "#8995A3")]:
            pixmap = QPixmap(40, 40)
            pixmap.fill(Qt.GlobalColor.transparent)
            painter = QPainter(pixmap)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            pen = QPen(QColor(color), 3.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            if angle is None:
                painter.drawArc(QRectF(8, 8, 24, 24), 130 * 16, 280 * 16)
                painter.drawLine(QPointF(20, 4), QPointF(20, 19))
            else:
                painter.drawArc(QRectF(8, 8, 24, 24), angle * 16, 265 * 16)
            painter.end()
            icon.addPixmap(pixmap, mode)
        return icon

    def animate_exit(self):
        self.exit_angle = (self.exit_angle + 30) % 360
        self.exit_button.setIcon(self.exit_icon(self.exit_angle))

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

        self.board_container = WorkspaceBoard(BoardContainer())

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
        self.horizontal_splitter.setCollapsible(1, True)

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

        chart_title = QLabel("Engine evaluation")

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
        self.curve_button = QPushButton("Curves")
        self.curve_menu = QMenu(self.curve_button)
        for engine_id, (name, color) in self.evaluation_chart.series.items():
            action = self.curve_menu.addAction(name)
            action.setCheckable(True)
            action.setChecked(True)
            action.toggled.connect(
                lambda checked, key=engine_id: self.evaluation_chart.set_series_visible(key, checked)
            )
        self.curve_button.setMenu(self.curve_menu)
        chart_header.insertWidget(chart_header.count() - 1, self.curve_button)

        self.vertical_splitter.addWidget(
            self.chart_container
        )
        self.vertical_splitter.setCollapsible(1, True)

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
        self.side_panel = side_panel

        side_panel.setObjectName("sidePanel")

        side_panel.setMinimumWidth(280)

        side_panel.setMaximumWidth(720)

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
        self.analysis_panel.engine_move_changed.connect(
            self.board.set_engine_move
        )

        self.analysis_panel.evaluation_changed.connect(
            self.evaluation_bar.set_score
        )

        self.analysis_panel.static_evaluation_changed.connect(
            self.evaluation_chart.record_score
        )

        self.analysis_panel.engine_evaluation_changed.connect(
            self.evaluation_chart.record_engine_score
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
        self.workspace.toggle("chart")

    def create_shortcuts(self):

        # Window-level shortcuts remain available with hidden panels.







        shortcuts = [
            ("Ctrl+Z", self.previous_move),
            ("Ctrl+Shift+Z", self.next_move),
            ("Ctrl+S", self.save_game),
            ("Ctrl+O", self.load_game),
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
        self.workspace.save()
        self.exit_button.setToolTip("Closing engine sessions...")
        self.animate_exit()
        self.exit_timer.start()
        self.exit_button.setEnabled(False)
        self.centralWidget().setEnabled(False)
        self.analysis_panel.begin_shutdown()

        QTimer.singleShot(100, self.check_shutdown)

    def check_shutdown(self):
        if self.analysis_panel.is_shutdown_complete():
            self.shutdown_complete = True
            self.exit_timer.stop()
            self.close()
            return

        QTimer.singleShot(100, self.check_shutdown)
