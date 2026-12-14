LIGHT_STYLE = """
QWidget {
    background: #f4f7fc;
    color: #172033;
    font-family: "SF Pro Text", "Helvetica Neue", "Segoe UI";
    font-size: 10.5pt;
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
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 3px 2px;
}
QScrollBar::handle:vertical {
    background: #c5d0df;
    min-height: 34px;
    border-radius: 5px;
}
QScrollBar::handle:vertical:hover { background: #9cacc1; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0;
    border: none;
    background: transparent;
}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px 3px;
}
QScrollBar::handle:horizontal {
    background: #c5d0df;
    min-width: 34px;
    border-radius: 5px;
}
QScrollBar::handle:horizontal:hover { background: #9cacc1; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0;
    border: none;
    background: transparent;
}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}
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
    border: 1px solid #d4deec;
    border-radius: 10px;
    padding: 9px 11px;
    selection-background-color: #2563eb;
}
QLineEdit:focus, QComboBox:focus, QDateEdit:focus,
QDoubleSpinBox:focus, QSpinBox:focus, QTextEdit:focus {
    border: 1px solid #3b76eb;
    background: #ffffff;
}
QLineEdit:hover, QComboBox:hover, QDateEdit:hover,
QDoubleSpinBox:hover, QSpinBox:hover, QTextEdit:hover {
    border-color: #aebed3;
}
QComboBox, QDateEdit, QDoubleSpinBox, QSpinBox {
    padding-right: 34px;
}
QComboBox::drop-down, QDateEdit::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 30px;
    border-left: 1px solid #e5ebf3;
    border-top-right-radius: 9px;
    border-bottom-right-radius: 9px;
    background: #f9fbfe;
}
QComboBox::drop-down:hover, QDateEdit::drop-down:hover {
    background: #eef4fc;
}
QComboBox::down-arrow, QDateEdit::down-arrow {
    image: url("@ICON_DIR@/chevron-down.png");
    width: 10px;
    height: 10px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    color: #172033;
    border: 1px solid #d8e1ee;
    border-radius: 10px;
    padding: 5px;
    outline: none;
    selection-background-color: #eaf1ff;
    selection-color: #173d89;
}
QComboBox QAbstractItemView::item {
    min-height: 28px;
    padding: 6px 10px;
    border-radius: 6px;
}
QCalendarWidget QWidget { background: #ffffff; }
QCalendarWidget QToolButton {
    color: #172033;
    background: #ffffff;
    border: none;
    border-radius: 6px;
    padding: 5px 8px;
}
QCalendarWidget QToolButton:hover { background: #eef4fc; }
QCalendarWidget QAbstractItemView {
    selection-background-color: #1f5fe0;
    selection-color: #ffffff;
    alternate-background-color: #f7f9fd;
}
QPushButton {
    background: #ffffff;
    border: 1px solid #d5deea;
    border-radius: 10px;
    padding: 10px 15px;
    font-weight: 700;
}
QPushButton:hover { background: #f1f6fd; border-color: #b7c8df; }
QPushButton:pressed { background: #e4edfa; padding-top: 11px; padding-bottom: 9px; }
QPushButton:disabled { color: #94a3b8; background: #f3f5f8; }
QPushButton#Subtle {
    color: #31527f;
    background: #f7f9fd;
    border-color: #e1e8f2;
    padding: 7px 10px;
    font-size: 9pt;
}
QPushButton#Subtle:hover { color: #1d4ed8; background: #eff5ff; }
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
QTableWidget::item { padding: 7px; }
QTableWidget::item:selected { background: #e5efff; }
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
"""
