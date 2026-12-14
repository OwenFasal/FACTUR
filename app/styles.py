LIGHT_STYLE = """
QWidget {
    background: #f4f7fc;
    color: #172033;
    font-family: "SF Pro Text", "Helvetica Neue", "Segoe UI";
    font-size: 10pt;
}
QLabel { background: transparent; }
QMainWindow { background: #f4f7fc; }
QLabel#Brand {
    color: #1d4ed8;
    font-size: 14pt;
    font-weight: 850;
    letter-spacing: 1px;
}
QLabel#StorageStatus {
    color: #64748b;
    font-size: 8pt;
    font-weight: 700;
    padding: 7px 11px;
    background: #eaf1fb;
    border-radius: 10px;
}
QLabel#PageTitle {
    color: #101828;
    font-size: 24pt;
    font-weight: 750;
}
QLabel#PanelTitle {
    color: #18243a;
    font-size: 12pt;
    font-weight: 750;
}
QLabel#FieldLabel {
    color: #526075;
    font-size: 9pt;
    font-weight: 650;
}
QLabel#GrandTotal {
    color: #1d4ed8;
    font-size: 19pt;
    font-weight: 850;
}
QLabel#EmptyState {
    color: #687386;
    font-size: 11pt;
    padding: 28px;
}
QLabel#Muted { color: #687386; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QFrame#Panel {
    background: #ffffff;
    border: 1px solid #e1e8f2;
    border-radius: 15px;
}
QFrame#ActionBar {
    background: #ffffff;
    border-top: 1px solid #e1e8f2;
}
QLineEdit, QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox, QTextEdit {
    background: #ffffff;
    border: 1px solid #d8e1ee;
    border-radius: 9px;
    padding: 9px 10px;
    selection-background-color: #2563eb;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {
    border: 1px solid #4f83ef;
    background: #ffffff;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #d8e1ee;
    border-radius: 9px;
    padding: 10px 15px;
    font-weight: 700;
}
QPushButton:hover { background: #f0f5fc; border-color: #bac9df; }
QPushButton:pressed { background: #e4edfa; }
QPushButton:disabled { color: #94a3b8; background: #f3f5f8; }
QPushButton#Primary {
    background: #1f5fe0;
    color: #ffffff;
    border: 1px solid #1f5fe0;
}
QPushButton#Primary:hover { background: #164fc5; border-color: #164fc5; }
QPushButton#Danger { color: #b42318; }
QPushButton#Danger:hover { background: #fff1f0; border-color: #f1b8b4; }
QTableWidget {
    background: #ffffff;
    alternate-background-color: #f8faff;
    border: 1px solid #e1e8f2;
    border-radius: 10px;
    gridline-color: #edf1f7;
    selection-background-color: #e5efff;
    selection-color: #172033;
}
QHeaderView::section {
    background: #f5f8fc;
    color: #526075;
    padding: 11px 9px;
    border: none;
    border-bottom: 1px solid #e1e8f2;
    font-weight: 700;
}
QTabWidget::pane {
    border: 1px solid #e1e8f2;
    border-radius: 13px;
    background: #f8faff;
    top: -1px;
}
QTabBar::tab {
    background: #e9eef6;
    color: #526075;
    padding: 11px 20px;
    margin-right: 6px;
    border-top-left-radius: 9px;
    border-top-right-radius: 9px;
    font-weight: 700;
}
QTabBar::tab:selected { background: #f8faff; color: #1d4ed8; }
QCalendarWidget QWidget { background: #ffffff; }
"""
