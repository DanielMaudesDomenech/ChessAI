from PySide6.QtCore import Signal, QSettings

from PySide6.QtWidgets import (
    QToolButton,
    QMenu,
    QWidget,
    QWidgetAction,
    QVBoxLayout,
    QHBoxLayout,
    QCheckBox,
    QPushButton
)

from engine.engine_manager import EngineManager
from gui.theme import Theme


class EngineSelector(QToolButton):

    selection_changed = Signal(object)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.settings = QSettings(
            "ChessAI",
            "ChessAI"
        )

        self.engines = EngineManager.get_engines()
        self.checkboxes = {}

        saved = self.settings.value(
            "analysis/engines",
            ["alpha_beta"]
        )

        if isinstance(saved, str):
            saved = [saved]

        if not isinstance(saved, list):
            saved = ["alpha_beta"]

        self.setPopupMode(
            QToolButton.ToolButtonPopupMode.InstantPopup
        )

        self.build_menu(saved)
        self.update_text()

        self.setStyleSheet(f"""
            QToolButton {{
                background: {Theme.BUTTON};
                color: {Theme.TEXT};
                border: 1px solid {Theme.BORDER};
                border-radius: 3px;
                padding: 5px 8px;
            }}

            QToolButton:hover {{
                border-color: {Theme.ACCENT};
            }}
        """)

    def build_menu(self, selected):

        menu = QMenu(self)

        widget = QWidget()

        layout = QVBoxLayout(widget)

        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        for engine in self.engines:

            checkbox = QCheckBox(engine.name)

            checkbox.setChecked(
                engine.engine_id in selected
            )

            checkbox.setStyleSheet(
                f"color: {engine.color};"
            )

            checkbox.toggled.connect(
                self.selection_updated
            )

            self.checkboxes[
                engine.engine_id
            ] = checkbox

            layout.addWidget(checkbox)

        controls = QHBoxLayout()

        all_button = QPushButton("All")
        none_button = QPushButton("None")

        all_button.clicked.connect(
            lambda: self.set_all(True)
        )

        none_button.clicked.connect(
            lambda: self.set_all(False)
        )

        controls.addWidget(all_button)
        controls.addWidget(none_button)

        layout.addLayout(controls)

        action = QWidgetAction(menu)

        action.setDefaultWidget(widget)

        menu.addAction(action)

        self.setMenu(menu)

    def selected_engines(self):

        return [
            engine_id
            for engine_id, checkbox
            in self.checkboxes.items()
            if checkbox.isChecked()
        ]

    def selection_updated(self, checked=False):

        selected = self.selected_engines()

        self.settings.setValue(
            "analysis/engines",
            selected
        )

        self.update_text()

        self.selection_changed.emit(selected)

    def update_text(self):

        selected = self.selected_engines()

        if not selected:

            self.setText("No engines")

        elif len(selected) == 1:

            info = EngineManager.get_info(
                selected[0]
            )

            self.setText(info.name)

        else:

            self.setText(
                f"{len(selected)} engines"
            )

    def set_all(self, checked):

        for checkbox in self.checkboxes.values():

            checkbox.blockSignals(True)

            checkbox.setChecked(checked)

            checkbox.blockSignals(False)

        self.selection_updated()