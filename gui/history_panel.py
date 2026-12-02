from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView
)

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont

from gui.theme import Theme


class HistoryPanel(QWidget):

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

        # Eliminar cuadrícula
        self.table.setShowGrid(False)

        # Alternar colores de las filas
        self.table.setAlternatingRowColors(True)

        # Desactivar edición
        self.table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        # Desactivar selección manual por ahora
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

        # Altura uniforme de las filas
        self.table.verticalHeader().setDefaultSectionSize(34)

        layout.addWidget(self.title)
        layout.addWidget(self.table)

        self.setLayout(layout)

    # Actualizar el historial
    def update_history(self, moves):

        rows = (len(moves) + 1) // 2

        self.table.clearContents()

        self.table.setRowCount(rows)

        # Numerar las jugadas
        for row in range(rows):

            number = QTableWidgetItem(str(row + 1))

            number.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            number.setForeground(
                QColor(Theme.SECONDARY_TEXT)
            )

            self.table.setItem(row, 0, number)

        # Introducir las jugadas
        for index, move in enumerate(moves):

            row = index // 2
            col = index % 2 + 1

            item = QTableWidgetItem(move)

            item.setTextAlignment(
                Qt.AlignmentFlag.AlignCenter
            )

            # Resaltar la última jugada
            if index == len(moves) - 1:

                item.setBackground(
                    QColor("#203E4D")
                )

                item.setForeground(
                    QColor(Theme.ACCENT)
                )

                font = QFont()
                font.setBold(True)

                item.setFont(font)

            self.table.setItem(row, col, item)

        self.table.scrollToBottom()
