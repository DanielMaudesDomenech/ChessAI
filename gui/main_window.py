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

from gui.chess_board import ChessBoard
from gui.history_panel import HistoryPanel


class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("ChessAI")
        self.resize(1200, 800)

        # Contenedor principal
        central_widget = QWidget()

        # Distribución horizontal principal
        main_layout = QHBoxLayout()

        # Tablero de ajedrez
        self.board = ChessBoard()

        # Panel lateral
        side_panel = QWidget()
        side_layout = QVBoxLayout()

        # Botones de control de la partida
        self.new_game_button = QPushButton("New Game")
        self.undo_button = QPushButton("Undo")
        self.redo_button = QPushButton("Redo")

        # Botones de gestión de archivos
        self.save_button = QPushButton("Save PGN")
        self.load_button = QPushButton("Load PGN")

        # Distribución horizontal de controles
        controls_layout = QHBoxLayout()

        controls_layout.addWidget(self.new_game_button)
        controls_layout.addWidget(self.undo_button)
        controls_layout.addWidget(self.redo_button)

        # Distribución horizontal de archivos
        file_layout = QHBoxLayout()

        file_layout.addWidget(self.save_button)
        file_layout.addWidget(self.load_button)

        # Indicador del turno actual
        self.status_label = QLabel()

        # Historial de movimientos
        self.history_panel = HistoryPanel()

        # Añadir componentes al panel lateral
        side_layout.addLayout(controls_layout)
        side_layout.addLayout(file_layout)
        side_layout.addWidget(self.status_label)
        side_layout.addWidget(self.history_panel, 1)

        side_panel.setLayout(side_layout)

        # Añadir tablero y panel lateral
        main_layout.addWidget(self.board)
        main_layout.addWidget(side_panel, 1)

        central_widget.setLayout(main_layout)

        self.setCentralWidget(central_widget)

        # Conectar botones de control
        self.new_game_button.clicked.connect(self.new_game)
        self.undo_button.clicked.connect(self.board.undo_move)
        self.redo_button.clicked.connect(self.board.redo_move)

        # Conectar botones de archivos
        self.save_button.clicked.connect(self.save_game)
        self.load_button.clicked.connect(self.load_game)

        # Actualizar la interfaz cuando cambie la partida
        self.board.move_made.connect(self.update_history)

        # Configurar el estado inicial
        self.update_history()

    # Reiniciar la partida con confirmación
    def new_game(self):

        if (
            self.board.board.move_stack
            or self.board.controller.can_redo()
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

    # Actualizar historial y controles
    def update_history(self):

        controller = self.board.controller

        # Obtener y mostrar el historial
        moves = controller.get_move_history()
        self.history_panel.update_history(moves)

        # Activar o desactivar los botones
        self.undo_button.setEnabled(controller.can_undo())
        self.redo_button.setEnabled(controller.can_redo())

        # Actualizar el estado de la partida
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

        self.status_label.setText(status)

    # Guardar la partida en un archivo PGN
    def save_game(self):

        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Game",
            "game.pgn",
            "PGN Files (*.pgn)"
        )

        # Comprobar si el usuario ha cancelado
        if not filename:
            return

        # Añadir la extensión si es necesario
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

    # Cargar una partida desde un archivo PGN
    def load_game(self):

        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Load Game",
            "",
            "PGN Files (*.pgn)"
        )

        # Comprobar si el usuario ha cancelado
        if not filename:
            return

        # Solicitar confirmación antes de reemplazar la partida
        if (
            self.board.board.move_stack
            or self.board.controller.can_redo()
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

            # Cargar la partida mediante el controlador
            self.board.controller.load_game(filename)

            # Actualizar tablero, historial y controles
            self.board.refresh_board()

        except (OSError, ValueError) as error:

            QMessageBox.critical(
                self,
                "Load Error",
                str(error)
            )
