class Theme:

    # Board
    LIGHT_SQUARE = "#A8B5C3"
    DARK_SQUARE = "#586779"

    SELECTED_SQUARE = "#58D1FF"
    LAST_MOVE = "#7ED957"
    CHECK = "#FF5C5C"
    LEGAL_MOVE = "#16232E"

    # Interface
    BACKGROUND = "#121417"
    PANEL = "#191D22"
    BUTTON = "#252B33"
    BORDER = "#303842"

    TEXT = "#E8EDF2"
    SECONDARY_TEXT = "#8995A3"

    ACCENT = "#58D1FF"
    SUCCESS = "#7ED957"
    ERROR = "#FF5C5C"

    # Engine colors
    MINIMAX = "#8995A3"
    ALPHA_BETA = "#58D1FF"
    MCTS = "#BBA3F5"
    NEURAL_MCTS = "#7ED957"
    STOCKFISH = "#F0B66A"
    LEELA = "#E879A9"

    STYLESHEET = f"""

        QWidget {{
            background-color: {BACKGROUND};
            color: {TEXT};
            font-family: "DejaVu Sans";
            font-size: 11px;
        }}

        QLabel {{
            background: transparent;
        }}

        QLabel#appTitle {{
            font-size: 16px;
            font-weight: bold;
        }}

        QLabel#subtitle {{
            font-size: 10px;
            color: {SECONDARY_TEXT};
        }}

        QLabel#sectionTitle {{
            font-size: 10px;
            font-weight: bold;
            color: {SECONDARY_TEXT};
        }}

        QLabel#statusLabel {{
            font-size: 11px;
            padding: 3px;
        }}

        QWidget#sidePanel {{
            background: {PANEL};
            border: 1px solid {BORDER};
            border-radius: 4px;
        }}

        QPushButton {{
            background: {BUTTON};
            border: 1px solid {BORDER};
            border-radius: 3px;
            padding: 5px 8px;
            font-size: 11px;
        }}

        QPushButton:hover {{
            border-color: {ACCENT};
        }}

        QPushButton:pressed {{
            background: {BORDER};
        }}

        QPushButton:checked {{
            background: #203E4D;
            color: {ACCENT};
            border-color: #305667;
        }}

        QPushButton:disabled {{
            color: #505963;
        }}

        QPushButton#primaryButton {{
            background: #203E4D;
            color: {ACCENT};
            border-color: #305667;
        }}

        QComboBox {{
            background: {BUTTON};
            border: 1px solid {BORDER};
            border-radius: 3px;
            padding: 4px 6px;
            font-size: 11px;
        }}

        QComboBox QAbstractItemView {{
            background: {PANEL};
            selection-background-color: #203E4D;
        }}

        QTabWidget::pane {{
            background: {BACKGROUND};
            border: none;
            margin: 0px;
            padding: 0px;
        }}

        QTabBar {{
            background: transparent;
            border: none;
            qproperty-drawBase: false;
        }}

        QTabBar::tab {{
            background: transparent;
            color: {SECONDARY_TEXT};
            border: none;
            border-bottom: 2px solid transparent;
            padding: 8px 16px;
        }}

        QTabBar::tab:hover {{
            color: {TEXT};
        }}

        QTabBar::tab:selected {{
            background: transparent;
            color: {ACCENT};
            border-bottom: 2px solid {ACCENT};
        }}

        QTableWidget {{
            background: {PANEL};
            alternate-background-color: {BACKGROUND};
            border: none;
            font-size: 11px;
        }}

        QHeaderView::section {{
            background: {BUTTON};
            color: {SECONDARY_TEXT};
            border: none;
            padding: 4px;
            font-size: 10px;
        }}

        QScrollBar:vertical {{
            background: transparent;
            width: 7px;
        }}

        QScrollBar::handle:vertical {{
            background: #414B56;
            min-height: 20px;
            border-radius: 3px;
        }}

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0;
        }}

        QScrollBar::add-page:vertical,
        QScrollBar::sub-page:vertical {{
            background: transparent;
        }}

        QSplitter::handle {{
            background: {BORDER};
        }}

        QToolTip {{
            background: {BUTTON};
            color: {TEXT};
            border: 1px solid {BORDER};
            padding: 4px;
            font-size: 10px;
        }}

        QMenuBar {{
            font-size: 11px;
        }}

        QMenu {{
            background: {PANEL};
            border: 1px solid {BORDER};
        }}

        QMenu::item:selected {{
            background: #203E4D;
        }}

    """