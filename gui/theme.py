class Theme:

    # Colores del tablero
    LIGHT_SQUARE = "#A8B5C3"
    DARK_SQUARE = "#586779"

    # Indicadores de la partida
    SELECTED_SQUARE = "#58D1FF"
    LAST_MOVE = "#7ED957"
    CHECK = "#FF5C5C"
    LEGAL_MOVE = "#16232E"

    # Colores de la interfaz
    BACKGROUND = "#121417"
    PANEL = "#1B1F24"
    BUTTON = "#252B33"
    BORDER = "#303842"

    TEXT = "#E8EDF2"
    SECONDARY_TEXT = "#8995A3"

    ACCENT = "#58D1FF"

    # Estilo general de la aplicación
    STYLESHEET = f"""
        QMainWindow, QWidget {{
            background-color: {BACKGROUND};
            color: {TEXT};
            font-family: "Inter", "DejaVu Sans";
            font-size: 13px;
        }}

        QWidget#sidePanel {{
            background-color: {PANEL};
            border: 1px solid {BORDER};
            border-radius: 10px;
        }}

        QLabel {{
            background: transparent;
            color: {TEXT};
        }}

        QLabel#appTitle {{
            font-size: 25px;
            font-weight: bold;
        }}

        QLabel#subtitle {{
            color: {SECONDARY_TEXT};
            font-size: 11px;
        }}

        QLabel#statusLabel {{
            color: {ACCENT};
            font-size: 14px;
            font-weight: bold;
            padding: 8px;
        }}

        QLabel#sectionTitle {{
            color: {SECONDARY_TEXT};
            font-size: 11px;
            font-weight: bold;
        }}

        QPushButton {{
            background-color: {BUTTON};
            color: {TEXT};
            border: 1px solid {BORDER};
            border-radius: 6px;
            padding: 9px;
        }}

        QPushButton:hover {{
            background-color: #35414D;
            border-color: {ACCENT};
        }}

        QPushButton:pressed {{
            background-color: #405365;
        }}

        QPushButton:disabled {{
            background-color: #1D2228;
            color: #505963;
            border-color: #252B33;
        }}

        QPushButton#primaryButton {{
            background-color: #203E4D;
            color: {ACCENT};
            font-weight: bold;
        }}

        QPushButton#primaryButton:hover {{
            background-color: #2A5265;
        }}

        QTableWidget {{
            background-color: {PANEL};
            alternate-background-color: #222830;
            color: {TEXT};
            border: none;
            gridline-color: transparent;
            outline: none;
        }}

        QTableWidget::item {{
            padding: 5px;
        }}

        QHeaderView::section {{
            background-color: #252B33;
            color: {SECONDARY_TEXT};
            border: none;
            padding: 7px;
            font-size: 11px;
        }}

        QScrollBar:vertical {{
            background-color: {PANEL};
            width: 7px;
            margin: 0px;
        }}

        QScrollBar::handle:vertical {{
            background-color: #414B56;
            border-radius: 3px;
            min-height: 25px;
        }}

        QScrollBar::add-line:vertical,
        QScrollBar::sub-line:vertical {{
            height: 0px;
        }}

        QScrollBar::add-page:vertical,
        QScrollBar::sub-page:vertical {{
            background: transparent;
        }}

        QToolTip {{
            background-color: {PANEL};
            color: {TEXT};
            border: 1px solid {BORDER};
            padding: 5px;
        }}
    """
