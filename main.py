import os
import sys
import signal
import multiprocessing as mp


def main():

    os.environ["QT_STYLE_OVERRIDE"] = "Fusion"

    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    signal.signal(
        signal.SIGINT,
        signal.SIG_DFL
    )

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    window = MainWindow()

    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":

    mp.freeze_support()

    main()
