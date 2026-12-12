"""Tema Sentinel Graphite: toda la paleta y estilos QSS en un lugar."""
COLORS = {
    'background': '#101819', 'sidebar': '#152021', 'panel': '#1B2829',
    'board': '#101A1B', 'border': '#304B49', 'primary': '#4FC3B1',
    'bright': '#78D5C6', 'text': '#EBF3F1', 'muted': '#A0B6B2',
    'success': '#62D39B', 'danger': '#EC858D', 'warning': '#E3BD78',
}

# Los identificadores (#panel, #title...) corresponden a objectName de Qt.
STYLESHEET = '''
QWidget { background: #101819; color: #EBF3F1; font-family: "Segoe UI"; font-size: 13px; }
QLabel { background: transparent; }
QFrame#sidebar { background: #152021; border-right: 1px solid #304B49; }
QFrame#panel { background: #1B2829; border: 1px solid #304B49; border-radius: 12px; }
QFrame#panel QLabel { background: transparent; }
QLabel#title { font-size: 29px; font-weight: 700; }
QLabel#sectionTitle { font-size: 17px; font-weight: 600; }
QLabel#muted { color: #A0B6B2; }
QLabel#eyebrow { color: #78D5C6; font-family: Consolas; font-size: 11px; }
QLabel#metric { font-size: 20px; font-weight: 700; }
QLabel#brand { color: #78D5C6; font-size: 21px; font-weight: 700; }
QPushButton { background: #4FC3B1; color: #10201D; border: 1px solid #4FC3B1; border-radius: 8px; padding: 10px 16px; font-weight: 700; }
QPushButton:hover { background: #78D5C6; }
QPushButton:pressed { background: #389E91; }
QPushButton:disabled { background: #30413F; color: #A0B6B2; border-color: #30413F; }
QPushButton#secondary { background: #192526; color: #BCE6DF; border: 1px solid #416965; }
QPushButton#secondary:hover { background: #283E3B; }
QFrame#panel QPushButton { background-color: #4FC3B1; }
QFrame#panel QPushButton:hover { background-color: #78D5C6; }
QFrame#panel QPushButton:disabled { background-color: #30413F; }
QFrame#panel QPushButton#secondary { background-color: #192526; }
QListWidget { background: #152021; border: 1px solid #304B49; border-radius: 8px; outline: none; }
QFrame#sidebar QListWidget { background: transparent; border: none; }
QListWidget::item { padding: 13px 10px; margin: 3px; border-radius: 8px; color: #A0B6B2; }
QListWidget::item:hover { background: #243736; color: #EBF3F1; }
QListWidget::item:selected { background: #284640; color: #D1F5ED; }
QComboBox, QFrame#panel QComboBox { background: #132021; border: 1px solid #416965; border-radius: 8px; padding: 8px 12px; min-height: 20px; }
QComboBox QAbstractItemView { background: #1B2829; selection-background-color: #284640; color: #EBF3F1; }
QCheckBox { color: #A0B6B2; spacing: 7px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #416965; border-radius: 3px; background: #132021; }
QCheckBox::indicator:checked { background: #4FC3B1; border: 3px solid #284640; }
QPlainTextEdit, QFrame#panel QPlainTextEdit { background: #0C1415; color: #BCE6DF; border: 1px solid #304B49; border-radius: 8px; padding: 10px; font-family: Consolas; font-size: 12px; selection-background-color: #32665F; }
QTableWidget { background: #1B2829; alternate-background-color: #152021; border: 1px solid #304B49; gridline-color: #304B49; selection-background-color: #284640; border-radius: 8px; }
QHeaderView::section { background: #243736; color: #BCE6DF; padding: 9px; border: none; }
QProgressBar { background: #243736; border: none; border-radius: 4px; min-height: 7px; max-height: 7px; }
QProgressBar::chunk { background: #4FC3B1; border-radius: 4px; }
QScrollArea { border: none; background: transparent; }
QScrollBar:vertical { background: #101819; width: 10px; margin: 0; }
QScrollBar::handle:vertical { background: #416965; min-height: 25px; border-radius: 5px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QStatusBar { background: #152021; color: #A0B6B2; }
/* Controles secundarios y foco de teclado: misma identidad en todas las vistas. */
QPushButton:focus, QComboBox:focus, QToolButton:focus { border: 2px solid #78D5C6; }
QPushButton#secondary:checked { background: #284640; border-color: #4FC3B1; }
QPushButton#secondary:disabled { background: #243130; color: #829794; border-color: #304B49; }
QComboBox:disabled { color: #829794; border-color: #304B49; }
QListWidget::item:focus { border: 1px solid #78D5C6; }
QTabWidget::pane { border: 1px solid #304B49; border-radius: 6px; background: #1B2829; }
QTabBar::tab { background: #152021; color: #A0B6B2; padding: 9px 12px; margin-right: 2px; border-top-left-radius: 6px; border-top-right-radius: 6px; }
QTabBar::tab:selected { background: #284640; color: #EBF3F1; border-bottom: 2px solid #4FC3B1; }
QTabBar::tab:hover { color: #EBF3F1; background: #243736; }
QTabBar::tab:focus { border: 1px solid #78D5C6; }
QToolTip { background: #243736; color: #EBF3F1; border: 1px solid #416965; padding: 5px; }
QScrollBar:horizontal { background: #101819; height: 10px; }
QScrollBar::handle:horizontal { background: #416965; min-width: 25px; border-radius: 5px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QSlider::groove:horizontal { height: 5px; background: #304B49; border-radius: 2px; }
QSlider::handle:horizontal { background: #4FC3B1; width: 14px; margin: -5px 0; border-radius: 7px; }
QTableWidget::item { padding: 5px; }
QCheckBox:disabled { color: #829794; }
QCheckBox::indicator:disabled { border-color: #304B49; }
QLabel#analysisContext { color: #BCE6DF; padding: 7px 14px; background: #192526; border-bottom: 1px solid #304B49; }
'''
