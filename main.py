import sys
from PySide6.QtWidgets import QApplication
from PySide6.QtGui import QIcon
from app.window import ICON_PATH, MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FACTUR")
    app.setApplicationDisplayName("FACTUR")
    app.setOrganizationName("FACTUR")
    app.setOrganizationDomain("factur.app")
    app.setWindowIcon(QIcon(str(ICON_PATH)))
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
