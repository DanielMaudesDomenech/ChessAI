"""Presentation-only workspace controls; engine sessions remain untouched."""
from PySide6.QtCore import Qt, QSettings, QSize, QTimer, QRectF, QPointF
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor, QShortcut, QKeySequence
from PySide6.QtWidgets import QWidget, QToolButton, QMenu
from gui.theme import Theme


def workspace_icon(kind):
    pixmap = QPixmap(40, 40)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(Theme.SECONDARY_TEXT), 2.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    if kind == "layout":
        p.drawRoundedRect(QRectF(6, 8, 28, 24), 2, 2)
        p.drawLine(QPointF(25, 8), QPointF(25, 32))
        p.drawLine(QPointF(6, 25), QPointF(25, 25))
    else:
        for x, y, dx, dy in [(7, 7, 1, 1), (33, 7, -1, 1), (7, 33, 1, -1), (33, 33, -1, -1)]:
            if kind == "restore":
                x, y = x + dx * 8, y + dy * 8
                dx, dy = -dx, -dy
            p.drawLine(QPointF(x, y), QPointF(x + dx * 8, y))
            p.drawLine(QPointF(x, y), QPointF(x, y + dy * 8))
    p.end()
    return QIcon(pixmap)


def tool_button(kind, tooltip, parent=None):
    button = QToolButton(parent)
    button.setFixedSize(32, 30)
    button.setIconSize(QSize(20, 20))
    button.setIcon(workspace_icon(kind))
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setStyleSheet("""
        QToolButton { background: transparent; border: none; border-radius: 5px; }
        QToolButton:hover { background: #25323D; }
        QToolButton:pressed { background: #304352; }
        QToolButton::menu-indicator { image: none; width: 0px; }
    """)
    return button


class WorkspaceBoard(QWidget):
    """Square board and optional evaluation strip, independent of old layout."""
    def __init__(self, original):
        super().__init__()
        self.original = original
        original.setParent(self)
        original.hide()
        self.chess_board = original.chess_board
        self.evaluation_bar = original.evaluation_bar
        self.chess_board.setParent(self)
        self.evaluation_bar.setParent(self)
        self.chess_board.show()
        self.evaluation_bar.show()
        self.bar_visible = True
        self.setMinimumSize(320, 320)
        self.restore_button = tool_button("restore", "Restore workspace (Esc)", self)
        self.restore_button.setStyleSheet("""
            QToolButton { background: #191D22; border: 1px solid #303842; border-radius: 5px; }
            QToolButton:hover { background: #304352; }
        """)
        self.restore_button.hide()

    def sizeHint(self):
        return QSize(740, 720)

    def set_bar_visible(self, visible):
        self.bar_visible = visible
        self.evaluation_bar.setVisible(visible)
        self.arrange()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange()

    def arrange(self):
        bar_width = 16 if self.bar_visible else 0
        gap = 4 if self.bar_visible else 0
        size = max(1, min(self.height(), self.width() - bar_width - gap))
        x = (self.width() - size - bar_width - gap) // 2
        y = (self.height() - size) // 2
        if self.bar_visible:
            self.evaluation_bar.setGeometry(x, y, bar_width, size)
        self.chess_board.setGeometry(x + bar_width + gap, y, size, size)
        self.restore_button.move(max(0, self.width() - 38), 6)
        self.restore_button.raise_()


class Workspace:
    DEFAULTS = {"side": True, "engines": True, "history": True,
                "chart": True, "bar": True, "arrows": True, "navigation": True}

    def __init__(self, window, navigation):
        self.w = window
        self.settings = QSettings("ChessAI", "ChessAI")
        self.state = {key: self.settings.value("workspace/" + key, default, type=bool)
                      for key, default in self.DEFAULTS.items()}
        self.focus = False
        self.side_width = max(280, self.settings.value("workspace/side_width", 340, type=int))
        self.chart_height = max(100, self.settings.value("workspace/chart_height", 140, type=int))
        self.applying = False
        self.actions = {}
        self.button = tool_button("layout", "Workspace layout")
        self.menu = QMenu(self.button)
        self.button.setMenu(self.menu)
        self.button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        for label, fn in [("Full workspace", lambda: self.preset(False)),
                          ("Compact workspace", lambda: self.preset(True)),
                          ("Focus mode", self.toggle_focus)]:
            self.menu.addAction(label).triggered.connect(fn)
        self.menu.addSeparator()
        for key, label in [("side", "Side panel"), ("engines", "Engine analysis"),
                           ("history", "Move history"), ("chart", "Evaluation chart"),
                           ("bar", "Evaluation bar"), ("arrows", "Engine arrows"),
                           ("navigation", "Navigation bar")]:
            action = self.menu.addAction(label)
            action.setCheckable(True)
            action.toggled.connect(lambda checked, k=key: self.set_option(k, checked))
            self.actions[key] = action
        self.menu.addSeparator()
        self.menu.addAction("Reset layout").triggered.connect(self.reset)
        self.focus_button = tool_button("focus", "Focus mode (Ctrl+Shift+F)")
        self.focus_button.clicked.connect(self.toggle_focus)
        navigation.insertWidget(navigation.count() - 1, self.button)
        navigation.insertWidget(navigation.count() - 1, self.focus_button)
        w = self.w
        w.board_container.restore_button.clicked.connect(self.restore)
        w.horizontal_splitter.splitterMoved.connect(self.splitters_moved)
        w.vertical_splitter.splitterMoved.connect(self.splitters_moved)
        w.tabs.currentChanged.connect(self.page_changed)
        for seq, fn in [("Ctrl+Shift+B", lambda: self.toggle("side")),
                        ("Ctrl+Shift+G", lambda: self.toggle("chart")),
                        ("Ctrl+Shift+E", lambda: self.toggle("bar")),
                        ("Ctrl+Shift+A", lambda: self.toggle("arrows")),
                        ("Ctrl+Shift+F", self.toggle_focus),
                        ("Ctrl+Shift+N", lambda: self.toggle("navigation")),
                        ("F11", self.fullscreen), ("Ctrl+Q", w.close)]:
            self.shortcut(seq, fn)
        self.escape = self.shortcut("Esc", self.restore)
        self.escape.setEnabled(False)
        geometry = self.settings.value("workspace/geometry")
        if geometry is not None:
            w.restoreGeometry(geometry)
        self.apply()
        QTimer.singleShot(0, self.restore_sizes)

    def shortcut(self, sequence, fn):
        shortcut = QShortcut(QKeySequence(sequence), self.w)
        shortcut.activated.connect(fn)
        self.w.shortcuts.append(shortcut)
        return shortcut

    def save(self):
        for key, value in self.state.items():
            self.settings.setValue("workspace/" + key, value)
        self.settings.setValue("workspace/side_width", self.side_width)
        self.settings.setValue("workspace/chart_height", self.chart_height)
        self.settings.setValue("workspace/geometry", self.w.saveGeometry())
        self.settings.sync()

    def set_option(self, key, value):
        self.state[key] = value
        if value and key in ("engines", "history"):
            self.state["side"] = True
        self.apply()
        self.restore_sizes()
        self.save()

    def toggle(self, key):
        if self.focus:
            self.focus = False
        self.set_option(key, not self.state[key])

    def preset(self, compact):
        self.focus = False
        self.state = self.DEFAULTS.copy()
        if compact:
            self.state.update(side=False, chart=False, arrows=False)
        self.apply()
        self.restore_sizes()
        self.save()

    def reset(self):
        self.side_width, self.chart_height = 340, 140
        self.preset(False)

    def toggle_focus(self):
        if self.focus:
            self.restore()
            return
        self.w.tabs.setCurrentIndex(1)
        self.focus = True
        self.apply()

    def restore(self):
        self.focus = False
        self.state["navigation"] = True
        self.apply()
        self.restore_sizes()
        self.save()

    def fullscreen(self):
        if self.w.isFullScreen():
            self.w.showNormal()
        else:
            self.w.showFullScreen()

    def page_changed(self, index):
        if index != 1:
            self.focus = False
        self.apply()

    def apply(self):
        self.applying = True
        try:
            w = self.w
            analysis = w.tabs.currentIndex() == 1
            focus = self.focus and analysis
            w.navigation_bar.setVisible(not focus and (self.state["navigation"] or not analysis))
            w.side_panel.setVisible(not focus and self.state["side"])
            w.analysis_panel.setVisible(self.state["engines"])
            w.history_panel.setVisible(self.state["history"])
            w.chart_container.setVisible(not focus and self.state["chart"])
            w.board_container.set_bar_visible(not focus and self.state["bar"])
            w.board.show_engine_arrows = not focus and self.state["arrows"]
            w.board.update()
            w.board_container.restore_button.setVisible(analysis and (focus or not self.state["navigation"]))
            w.board_container.arrange()
            self.escape.setEnabled(analysis and (focus or not self.state["navigation"]))
            w.root_layout.setContentsMargins(*( (0, 0, 0, 0) if focus else (14, 12, 14, 10)))
            for key, action in self.actions.items():
                action.blockSignals(True)
                action.setChecked(self.state[key])
                action.blockSignals(False)
        finally:
            self.applying = False

    def restore_sizes(self):
        if self.focus or self.w.tabs.currentIndex() != 1:
            return
        w = self.w
        if self.state["side"]:
            width = w.horizontal_splitter.width()
            if width > 0:
                right = min(self.side_width, max(280, width - 320))
                w.horizontal_splitter.setSizes([max(320, width - right), right])
        if self.state["chart"]:
            height = w.vertical_splitter.height()
            if height > 0:
                bottom = min(self.chart_height, max(100, height - 320))
                w.vertical_splitter.setSizes([max(320, height - bottom), bottom])

    def splitters_moved(self, *args):
        if self.applying or self.focus:
            return
        side = self.w.horizontal_splitter.sizes()[1]
        chart = self.w.vertical_splitter.sizes()[1]
        if self.state["side"]:
            if side > 0:
                self.side_width = side
            else:
                self.state["side"] = False
        if self.state["chart"]:
            if chart > 0:
                self.chart_height = chart
            else:
                self.state["chart"] = False
        self.apply()
        self.save()
