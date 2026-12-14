import sys
from PySide6.QtWidgets import QApplication
from app.window import MainWindow

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("FACTUR")
    app.setApplicationDisplayName("FACTUR")
    app.setOrganizationName("FACTUR")
    app.setOrganizationDomain("factur.app")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
