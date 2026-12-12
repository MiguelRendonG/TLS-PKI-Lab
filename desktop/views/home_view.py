"""Inicio de Sentinel Graphite: mapa de navegación con un núcleo hexagonal.

El tablero se dibuja con QPainter; los accesos son botones Qt reales,
con foco, teclado y señales. No depende de HTML ni de imágenes externas.
"""
from PySide6.QtCore import Qt, Signal, QPointF, QRectF, QLineF, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QToolButton, QSizePolicy)
from desktop.styles import COLORS
from desktop.widgets.common import label

GRID_SIZE = 44  # Misma separación de cuadrícula del laboratorio v0.2.
CENTER = Qt.AlignmentFlag.AlignCenter


def shield_pixmap():
    """Dibuja el escudo central a resolución doble para pantallas HiDPI."""
    image = QPixmap(104, 104)
    image.setDevicePixelRatio(2)
    image.fill(Qt.GlobalColor.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(COLORS['bright']), 1.8))
    points = [(26, 3), (44, 11), (44, 29), (39, 39),
              (26, 49), (13, 39), (8, 29), (8, 11)]
    p.drawPolygon(QPolygonF([QPointF(x, y) for x, y in points]))
    p.drawRoundedRect(QRectF(18, 24, 16, 13), 2, 2)
    p.drawArc(QRectF(21, 16, 10, 16), 0, 180 * 16)
    p.drawPoint(QPointF(26, 30))
    p.end()
    return image


class NavigationBoard(QWidget):
    """Fondo de ingeniería y distribución adaptable al ancho de la ventana."""
    navigate = Signal(int)

    def __init__(self, icon_factory, parent=None):
        super().__init__(parent)
        self.setMinimumSize(600, 440)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMaximumWidth(1240)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent)

        # El núcleo es un widget transparente sobre el hexágono pintado.
        self.center = QWidget(self)
        self.center.setStyleSheet('background: transparent;')
        content = QVBoxLayout(self.center)
        content.setContentsMargins(3, 2, 3, 2)
        content.setSpacing(8)
        content.addStretch(1)
        emblem = QLabel()
        emblem.setPixmap(shield_pixmap())
        emblem.setAlignment(CENTER)
        content.addWidget(emblem)
        title = label('Comprende antes\nde confiar.', 'sectionTitle')
        title.setAlignment(CENTER)
        content.addWidget(title)
        caption = label('X.509 · TLS 1.3 · RSA', 'eyebrow')
        caption.setAlignment(CENTER)
        content.addWidget(caption)
        enter = QPushButton('Entrar al laboratorio →')
        enter.setIcon(icon_factory(1))
        enter.setAccessibleName('Entrar al laboratorio TLS')
        # El botón principal usa un texto corto cuando la ventana es estrecha.
        enter.setStyleSheet('QPushButton { background: #4FC3B1; color: #10201D; padding: 9px 4px; }'
                            'QPushButton:hover { background: #78D5C6; }'
                            'QPushButton:focus { border: 2px solid #EBF3F1; }')
        enter.clicked.connect(lambda checked=False: self.navigate.emit(1))
        content.addWidget(enter)
        content.addStretch(1)

        # Cuatro módulos secundarios. Se usan los mismos índices del menú.
        self.modules = []
        entries = [(2, 'Certificados', 'Explorador X.509'),
                   (3, 'Cadena PKI', 'Mapa de confianza'),
                   (4, 'Handshake', 'Protocolo TLS'),
                   (5, 'Historial', 'Registro de sesión')]
        for index, title, description in entries:
            button = QToolButton(self)
            button.setText(f'{title}\n{description}')
            button.setIcon(icon_factory(index))
            button.setIconSize(QSize(36, 36))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setAccessibleName(f'Abrir {title}')
            button.setToolTip(description)
            button.setStyleSheet('''
                QToolButton { background: #1B2829; color: #EBF3F1;
                    border: 1px solid #416965; border-radius: 12px;
                    font-size: 13px; font-weight: 600; padding: 5px; }
                QToolButton:hover { background: #284640; border-color: #4FC3B1; }
                QToolButton:pressed { background: #203936; }
                QToolButton:focus { border: 2px solid #78D5C6; }
            ''')
            button.clicked.connect(lambda checked=False, i=index: self.navigate.emit(i))
            self.modules.append(button)

    def resizeEvent(self, event):
        """Reubica controles reales manteniendo las proporciones del dibujo."""
        w, h = self.width(), self.height()
        self.center.setGeometry(round(w*.325), round(h*.20),
                                round(w*.35), round(h*.60))
        for button, (x, y) in zip(self.modules,
                ((.025,.13), (.745,.13), (.025,.60), (.745,.60))):
            button.setGeometry(round(w*x), round(h*y), round(w*.23), round(h*.27))
        super().resizeEvent(event)

    def paintEvent(self, event):
        """Pinta únicamente decoración: cuadrícula, conexiones y hexágono."""
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(COLORS['board']))
        p.setPen(QPen(QColor('#29403E'), .8))
        # Centrar la cuadrícula evita que cambie de fase al redimensionar.
        for x in range((w//2) % GRID_SIZE, w, GRID_SIZE):
            p.drawLine(x, 0, x, h)
        for y in range((h//2) % GRID_SIZE, h, GRID_SIZE):
            p.drawLine(0, y, w, y)
        def point(x, y):
            return QPointF(x*w, y*h)
        pen = QPen(QColor('#4A827A'), 1.5, Qt.PenStyle.DashLine)
        p.setPen(pen)
        for coords in [((.255,.265),(.315,.265),(.365,.34)),
                       ((.745,.265),(.685,.265),(.635,.34)),
                       ((.255,.735),(.315,.735),(.365,.66)),
                       ((.745,.735),(.685,.735),(.635,.66))]:
            for start, end in zip(coords, coords[1:]):
                p.drawLine(QLineF(point(*start), point(*end)))
        # Doble contorno de un hexágono horizontal, sin rellenos luminosos.
        for vertices, fill, edge, width in [
            ([(.375,.08),(.625,.08),(.735,.5),(.625,.92),(.375,.92),(.265,.5)],
             '#101819', '#304B49', 1.2),
            ([(.385,.115),(.615,.115),(.715,.5),(.615,.885),(.385,.885),(.285,.5)],
             COLORS['panel'], COLORS['primary'], 1.8)]:
            p.setBrush(QColor(fill))
            p.setPen(QPen(QColor(edge), width))
            p.drawPolygon(QPolygonF([point(x,y) for x,y in vertices]))
        p.setPen(QPen(QColor(COLORS['muted'])))
        font = p.font(); font.setFamily('Consolas'); font.setPixelSize(10); p.setFont(font)
        p.drawText(QRectF(12, h-23, w-24, 16),
                   Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   'FIG. 01 / WORKSPACE MAP')
        p.end()


class HomeView(QWidget):
    """Página inicial con la información existente y accesos directos."""
    navigate = Signal(int)

    def __init__(self, icon_factory, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 14, 24, 16)
        layout.setSpacing(8)
        for text, style in [('TRUST / AUTHENTICATION / VALIDATION','eyebrow'),
                            ('Laboratorio de confianza digital','title'),
                            ('Criptografía y Seguridad Informática','muted')]:
            item = label(text, style); item.setAlignment(CENTER); layout.addWidget(item)
        self.board = NavigationBoard(icon_factory)
        self.board.navigate.connect(self.navigate.emit)
        # El tablero se expande verticalmente y se centra en pantallas anchas.
        board_row = QHBoxLayout(); board_row.setContentsMargins(0, 0, 0, 0)
        board_row.addStretch(1); board_row.addWidget(self.board, 100); board_row.addStretch(1)
        layout.addLayout(board_row, 1)
        description = label('Explora certificados X.509, firmas digitales y las condiciones bajo las que un cliente TLS acepta o rechaza al servidor.', 'muted')
        description.setAlignment(CENTER); layout.addWidget(description)
        # Una sola franja de métricas sustituye las cuatro tarjetas antiguas.
        stats = QHBoxLayout(); stats.setSpacing(8)
        for i, (value, caption) in enumerate([('05','Escenarios'), ('03','Niveles PKI'),
                                              ('1.3','Protocolo TLS'), ('LOCAL','Entorno')]):
            if i:
                separator = QWidget(); separator.setFixedWidth(1)
                separator.setStyleSheet('background: #304B49;'); stats.addWidget(separator)
            column = QVBoxLayout(); column.setSpacing(2)
            metric = label(value, 'metric'); metric.setAlignment(CENTER)
            metric.setStyleSheet(f"color: {COLORS['bright']};")
            name = label(caption, 'muted'); name.setAlignment(CENTER)
            column.addWidget(metric); column.addWidget(name)
            stats.addLayout(column, 1)
        layout.addLayout(stats)
