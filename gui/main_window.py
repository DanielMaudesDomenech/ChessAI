from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QHBoxLayout,
    QVBoxLayout,
    QPushButton,
    QLabel,
    QMessageBox,
    QFileDialog
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QShortcut, QKeySequence

from gui.chess_board import ChessBoard
from gui.history_panel import HistoryPanel
from gui.theme import Theme


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("ChessAI")

        self.resize(1280, 900)

        self.setMinimumSize(720, 500)

        self.setStyleSheet(Theme.STYLESHEET)

        # Contenedor principal
        central_widget = QWidget()

        main_layout = QHBoxLayout()

        main_layout.setContentsMargins(
            18, 18, 18, 18
        )

        main_layout.setSpacing(18)

        # Tablero de ajedrez
        self.board = ChessBoard()

        # Panel lateral
        side_panel = QWidget()

        side_panel.setObjectName("sidePanel")

        side_panel.setMinimumWidth(260)
        side_panel.setMaximumWidth(320)

        side_layout = QVBoxLayout()

        side_layout.setContentsMargins(
            16, 16, 16, 16
        )

        side_layout.setSpacing(12)

        # Título de la aplicación
        app_title = QLabel("ChessAI")
        app_title.setObjectName("appTitle")

        subtitle = QLabel("CHESS ANALYSIS PLATFORM")
        subtitle.setObjectName("subtitle")

        # Estado de la partida
        self.status_label = QLabel()

        self.status_label.setObjectName("statusLabel")

        self.status_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        self.status_label.setWordWrap(True)

        # Botón principal
        self.new_game_button = QPushButton("New Game")

        self.new_game_button.setObjectName(
            "primaryButton"
        )

        # Botones de archivos
        self.save_button = QPushButton("Save PGN")
        self.load_button = QPushButton("Load PGN")

        file_layout = QHBoxLayout()

        file_layout.addWidget(self.save_button)
        file_layout.addWidget(self.load_button)

        # Historial
        self.history_panel = HistoryPanel()

        # Botones de navegación
        self.first_button = QPushButton("<<")
        self.undo_button = QPushButton("<")
        self.redo_button = QPushButton(">")
        self.last_button = QPushButton(">>")

        self.first_button.setToolTip(
            "Go to initial position"
        )

        self.undo_button.setToolTip(
            "Previous move"
        )

        self.redo_button.setToolTip(
            "Next move"
        )

        self.last_button.setToolTip(
            "Go to final position"
        )

        navigation_layout = QHBoxLayout()

        navigation_layout.addWidget(self.first_button)
        navigation_layout.addWidget(self.undo_button)
        navigation_layout.addWidget(self.redo_button)
        navigation_layout.addWidget(self.last_button)

        # Indicador de posición dentro del historial
        self.position_label = QLabel()

        self.position_label.setObjectName("subtitle")

        self.position_label.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )

        # Añadir componentes al panel lateral
        side_layout.addWidget(app_title)
        side_layout.addWidget(subtitle)

        side_layout.addSpacing(8)

        side_layout.addWidget(self.status_label)

        side_layout.addWidget(self.new_game_button)
        side_layout.addLayout(file_layout)

        side_layout.addSpacing(8)

        side_layout.addWidget(self.history_panel, 1)

        side_layout.addWidget(self.position_label)

        side_layout.addLayout(navigation_layout)

        side_panel.setLayout(side_layout)

        # Añadir tablero y panel lateral
        main_layout.addWidget(self.board, 1)

        main_layout.addWidget(side_panel)

        central_widget.setLayout(main_layout)

        self.setCentralWidget(central_widget)

        # Conectar botones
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

        # Conectar el historial con la navegación
        self.history_panel.move_selected.connect(
            self.go_to_position
        )

        # Atajos de teclado
        self.undo_button.setShortcut("Ctrl+Z")
        self.redo_button.setShortcut("Ctrl+Shift+Z")

        self.save_button.setShortcut("Ctrl+S")
        self.load_button.setShortcut("Ctrl+O")

        self.shortcuts = []

        self.create_shortcuts()

        # Actualizar cuando cambie la partida
        self.board.move_made.connect(
            self.update_history
        )

        self.update_history()

    # Crear atajos adicionales
    def create_shortcuts(self):

        shortcuts = {
            "Left": self.previous_move,
            "Right": self.next_move,
            "Home": self.go_to_start,
            "End": self.go_to_end
        }

        for key, action in shortcuts.items():

            shortcut = QShortcut(
                QKeySequence(key),
                self
            )

            shortcut.activated.connect(action)

            self.shortcuts.append(shortcut)

    # Recuperar una posición concreta
    def go_to_position(self, ply):

        controller = self.board.controller

        if controller.go_to_ply(ply):

            self.board.refresh_board()

    # Ir a la posición inicial
    def go_to_start(self):

        self.go_to_position(0)

    # Ir a la posición final
    def go_to_end(self):

        controller = self.board.controller

        self.go_to_position(
            controller.get_total_plies()
        )

    # Retroceder una media jugada
    def previous_move(self):

        controller = self.board.controller

        if controller.can_undo():

            self.go_to_position(
                controller.get_current_ply() - 1
            )

    # Avanzar una media jugada
    def next_move(self):

        controller = self.board.controller

        if controller.can_redo():

            self.go_to_position(
                controller.get_current_ply() + 1
            )

    # Reiniciar la partida
    def new_game(self):

        controller = self.board.controller

        if (
            controller.get_total_plies() > 0
            or controller.board.fen() !=
            controller.board.starting_fen
        ):

            answer = QMessageBox.question(
                self,
                "New Game",
                "Do you want to start a new game?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        self.board.reset_game()

    # Actualizar historial y estado
    def update_history(self):

        controller = self.board.controller

        moves = controller.get_move_history()

        current_ply = controller.get_current_ply()

        total_plies = controller.get_total_plies()

        initial_board = controller.board.root()

        # Actualizar historial completo
        self.history_panel.update_history(
            moves,
            current_ply,
            initial_board.fullmove_number,
            initial_board.turn
        )

        # Actualizar indicador de posición
        self.position_label.setText(
            f"Position {current_ply} / {total_plies}"
        )

        # Actualizar botones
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

        # Obtener estado de la partida
        outcome = controller.get_outcome()

        if outcome is not None:

            if outcome.winner is None:
                status = "Draw"

            elif outcome.winner:
                status = "White wins!"

            else:
                status = "Black wins!"

        else:

            if controller.board.turn:
                status = "White to move"

            else:
                status = "Black to move"

            if controller.board.is_check():
                status += " - Check"

        # Indicar si estamos revisando una posición
        if current_ply < total_plies:

            status += "\nReviewing game"

        self.status_label.setText(status)

        # Cambiar el color si hay jaque
        if controller.board.is_check():

            self.status_label.setStyleSheet(
                f"color: {Theme.CHECK};"
            )

        else:

            self.status_label.setStyleSheet(
                f"color: {Theme.ACCENT};"
            )

    # Guardar partida PGN
    def save_game(self):

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Game",
            "game.pgn",
            "PGN Files (*.pgn)"
        )

        if not filename:
            return

        if not filename.lower().endswith(".pgn"):
            filename += ".pgn"

        try:

            self.board.controller.save_game(filename)

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Save Error",
                str(error)
            )

    # Cargar partida PGN
    def load_game(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Load Game",
            "",
            "PGN Files (*.pgn)"
        )

        if not filename:
            return

        controller = self.board.controller

        if (
            controller.get_total_plies() > 0
            or controller.board.fen() !=
            controller.board.starting_fen
        ):

            answer = QMessageBox.question(
                self,
                "Load Game",
                "Replace the current game?",
                QMessageBox.StandardButton.Yes
                | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )

            if answer != QMessageBox.StandardButton.Yes:
                return

        try:

            controller.load_game(filename)

            self.board.refresh_board()

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Load Error",
                str(error)
            )
