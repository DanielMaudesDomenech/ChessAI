from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont

from gui.theme import Theme


class HistoryPanel(QWidget):

    # Señal que indica la posición solicitada
    move_selected = Signal(int)

    def __init__(self):
        super().__init__()

        layout = QVBoxLayout()

        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        # Título
        self.title = QLabel("MOVE HISTORY")
        self.title.setObjectName("sectionTitle")

        # Crear tabla
        self.table = QTableWidget()

        self.table.setColumnCount(3)

        self.table.setHorizontalHeaderLabels(
            ["#", "White", "Black"]
        )

        self.table.verticalHeader().setVisible(False)

        self.table.setShowGrid(False)

        self.table.setAlternatingRowColors(True)

        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.table.setSelectionMode(
            QAbstractItemView.SelectionMode.NoSelection
        )

        self.table.setFocusPolicy(
            Qt.FocusPolicy.NoFocus
        )

        # Configurar anchura de las columnas
        header = self.table.horizontalHeader()

        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeMode.Fixed
        )

        header.setSectionResizeMode(
            1,
            QHeaderView.ResizeMode.Stretch
        )

        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeMode.Stretch
        )

        self.table.setColumnWidth(0, 40)

        self.table.verticalHeader().setDefaultSectionSize(34)

        # Detectar clics en las jugadas
        self.table.cellClicked.connect(
            self.on_cell_clicked
        )

        layout.addWidget(self.title)
        layout.addWidget(self.table)

        self.setLayout(layout)

    # Actualizar el historial completo
    def update_history(
        self,
        moves,
        current_ply,
        start_fullmove=1,
        starts_white=True
    ):

        offset = 0 if starts_white else 1

        rows = (len(moves) + offset + 1) // 2

        self.table.clearContents()

        self.table.setRowCount(rows)

        current_item = None

        # Numerar las jugadas
        for row in range(rows):

            number = QTableWidgetItem(
                str(start_fullmove + row)
            )

            number.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            number.setForeground(
                QColor(Theme.SECONDARY_TEXT)
            )

            self.table.setItem(row, 0, number)

        # Introducir los movimientos
        for index, move in enumerate(moves):

            ply = index + 1

            row = (index + offset) // 2
            col = (index + offset) % 2 + 1

            item = QTableWidgetItem(move)

            item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            # Asociar la celda con su ply
            item.setData(
                Qt.ItemDataRole.UserRole,
                ply
            )

            if ply == current_ply:

                # Posición actualmente visible
                item.setBackground(
                    QColor("#203E4D")
                )

                item.setForeground(
                    QColor(Theme.ACCENT)
                )

                font = QFont()
                font.setBold(True)

                item.setFont(font)

                current_item = item

            elif ply > current_ply:

                # Movimientos posteriores
                item.setForeground(
                    QColor("#67717D")
                )

            else:

                # Movimientos anteriores
                item.setForeground(
                    QColor(Theme.TEXT)
                )

            self.table.setItem(row, col, item)

        # Mantener visible la posición actual
        if current_item is not None:

            self.table.scrollToItem(current_item)

        elif current_ply == 0:

            self.table.scrollToTop()

    # Gestionar un clic sobre una jugada
    def on_cell_clicked(self, row, column):

        if column == 0:
            return

        item = self.table.item(row, column)

        if item is None:
            return

        ply = item.data(
            Qt.ItemDataRole.UserRole
        )

        if ply is not None:

            self.move_selected.emit(ply)
