LIGHT_STYLE = """
QWidget {
    background: #f5f7fb;
    color: #172033;
    font-family: "SF Pro Text", "Helvetica Neue", "Segoe UI";
    font-size: 10pt;
}
QMainWindow { background: #f5f7fb; }
QFrame#Panel {
    background: #ffffff;
    border: 1px solid #e4e9f1;
    border-radius: 12px;
}
QLabel#PageTitle { font-size: 22pt; font-weight: 700; color: #111827; }
QLabel#Muted { color: #687386; }
QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox, QTextEdit {
    background: #ffffff;
    border: 1px solid #d9e0ea;
    border-radius: 7px;
    padding: 8px;
    selection-background-color: #2563eb;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus, QDoubleSpinBox:focus, QTextEdit:focus {
    border: 1px solid #2563eb;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #d9e0ea;
    border-radius: 8px;
    padding: 9px 14px;
    font-weight: 600;
}
QPushButton:hover { background: #eef3fb; }
QPushButton#Primary {
    background: #2563eb;
    color: white;
    border: 1px solid #2563eb;
}
QPushButton#Primary:hover { background: #1d4ed8; }
QPushButton#Danger { color: #b42318; }
QTableWidget {
    background: white;
    border: 1px solid #e4e9f1;
    border-radius: 8px;
    gridline-color: #edf0f5;
    selection-background-color: #e8f0ff;
    selection-color: #172033;
}
QHeaderView::section {
    background: #f1f4f9;
    color: #526075;
    padding: 9px;
    border: none;
    font-weight: 600;
}
QTabWidget::pane { border: none; }
QTabBar::tab {
    background: #e9edf4;
    padding: 10px 18px;
    margin-right: 4px;
    border-radius: 7px;
}
QTabBar::tab:selected { background: #ffffff; color: #2563eb; font-weight: 700; }
"""
