
"""
Estilos visuales de TLS PKI Lab.

Utilizamos Qt Style Sheets (QSS) para personalizar
los componentes graficos de PySide6.

No es HTML ni una pagina web.
"""

# Paleta de colores de la aplicacion.
COLORS = {
    "background": "#0B1220",
    "panel": "#131E30",
    "border": "#26364D",
    "primary": "#38BDF8",
    "text": "#E2E8F0",
    "muted": "#94A3B8",
    "success": "#4ADE80",
    "danger": "#F87171",
    "warning": "#FBBF24"
}


# Hoja de estilos global de Qt.
STYLESHEET = """
QWidget {
    background-color: #0B1220;
    color: #E2E8F0;
    font-family: "Segoe UI";
    font-size: 13px;
}

QFrame#sidebar {
    background-color: #101A2B;
    border-right: 1px solid #26364D;
}

QFrame#panel {
    background-color: #131E30;
    border: 1px solid #26364D;
    border-radius: 12px;
}

QLabel {
    background-color: transparent;
}

QLabel#title {
    font-size: 27px;
    font-weight: 700;
    color: #F1F5F9;
}

QLabel#sectionTitle {
    font-size: 18px;
    font-weight: 600;
    color: #E2E8F0;
}

QLabel#muted {
    color: #94A3B8;
}

QLabel#metric {
    font-size: 21px;
    font-weight: 700;
}

QLabel#brand {
    color: #38BDF8;
    font-size: 21px;
    font-weight: 800;
}

QPushButton {
    background-color: #0284C7;
    border: none;
    border-radius: 8px;
    padding: 11px 18px;
    font-weight: 600;
    color: white;
}

QPushButton:hover {
    background-color: #0369A1;
}

QPushButton:pressed {
    background-color: #075985;
}

QPushButton:disabled {
    background-color: #334155;
    color: #94A3B8;
}

QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}

QListWidget::item {
    padding: 13px;
    margin: 3px;
    border-radius: 7px;
    color: #94A3B8;
}

QListWidget::item:hover {
    background-color: #1E293B;
    color: white;
}

QListWidget::item:selected {
    background-color: #164E63;
    color: #7DD3FC;
}

QComboBox {
    background-color: #172339;
    border: 1px solid #334155;
    border-radius: 8px;
    padding: 10px;
    min-height: 22px;
}

QComboBox QAbstractItemView {
    background-color: #172339;
    selection-background-color: #164E63;
    color: #E2E8F0;
}

QPlainTextEdit {
    background-color: #0D1625;
    border: 1px solid #26364D;
    border-radius: 8px;
    padding: 10px;
    font-family: Consolas;
    font-size: 12px;
    selection-background-color: #0369A1;
}

QTableWidget {
    background-color: #131E30;
    alternate-background-color: #172339;
    border: 1px solid #26364D;
    border-radius: 8px;
    gridline-color: #26364D;
}

QHeaderView::section {
    background-color: #1E293B;
    color: #94A3B8;
    padding: 10px;
    border: none;
}

QProgressBar {
    background-color: #1E293B;
    border: none;
    border-radius: 4px;
    height: 7px;
    text-align: center;
}

QProgressBar::chunk {
    background-color: #38BDF8;
    border-radius: 4px;
}

QStatusBar {
    background-color: #101A2B;
    color: #94A3B8;
}
"""
