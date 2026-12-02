import os
import sys
import signal

from PySide6.QtWidgets import QApplication
from gui.main_window import MainWindow


def main():
    os.environ["QT_STYLE_OVERRIDE"] = "Fusion"

    # Permitir detener el programa con Ctrl + C
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()