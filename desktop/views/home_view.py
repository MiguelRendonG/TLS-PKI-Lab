"""Inicio de Sentinel Graphite: mapa de navegación con un núcleo hexagonal.

El tablero se dibuja con QPainter; los accesos son botones Qt reales,
con foco, teclado y señales. No depende de HTML ni de imágenes externas.
"""
import math

from PySide6.QtCore import Qt, Signal, QPointF, QRectF, QLineF, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF, QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                               QPushButton, QSizePolicy)
from desktop.styles import COLORS
from desktop.widgets.common import label

GRID_SIZE = 48  # Misma separación de cuadrícula del laboratorio v0.2.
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
        self.setMinimumSize(720, 440)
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
        # Ancho limitado y centrado: el botón no ocupa todo el núcleo.
        enter.setFixedHeight(40)
        enter.setMaximumWidth(270)
        enter.setMinimumWidth(0)
        self.enter = enter
        content.addWidget(enter, 0, Qt.AlignmentFlag.AlignHCenter)
        content.addStretch(1)

        # Seis módulos secundarios. Se usan los mismos índices del menú.
        self.modules = []
        entries = [(2, 'Certificados', 'Explorador X.509'),
                   (3, 'Cadena PKI', 'Mapa de confianza'),
                   (4, 'Handshake', 'Protocolo TLS'),
                   (5, 'Historial', 'Registro de sesión'),
                   (6, 'Modo libre', 'Sandbox TLS'),
                   (7, 'Modo detective', 'Expedientes TLS')]
        for index, title, description in entries:
            # Un botón real con un layout interior permite centrar el grupo
            # completo (icono + título + subtítulo) en ambos ejes.
            button = QPushButton(self)
            button.setObjectName('homeModule')
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            button.setAccessibleName(f'Abrir {title}')
            button.setToolTip(description)
            button.setStyleSheet("""
                QPushButton#homeModule { background: #1B2829;
                    border: 1px solid #416965; border-radius: 12px; padding: 0px; }
                QPushButton#homeModule:hover { background: #284640; border-color: #4FC3B1; }
                QPushButton#homeModule:pressed { background: #203936; }
                QPushButton#homeModule:focus { border: 2px solid #78D5C6; }
                QPushButton#homeModule QLabel { background: transparent; border: none; }
            """)
            group = QVBoxLayout(button)
            group.setContentsMargins(6, 5, 6, 5)
            group.setSpacing(3)
            group.addStretch(1)
            picture = QLabel(button)
            picture.setPixmap(icon_factory(index).pixmap(QSize(36, 36)))
            picture.setFixedSize(36, 36)
            picture.setAlignment(CENTER)
            heading = label(title)
            heading.setStyleSheet('color: #EBF3F1; font-weight: 600;')
            heading.setAlignment(CENTER)
            detail = label(description)
            detail.setStyleSheet('color: #A0B6B2; font-size: 12px;')
            detail.setAlignment(CENTER)
            for item in (picture, heading, detail):
                # Toda la tarjeta sigue siendo pulsable, incluidos sus hijos.
                item.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
                group.addWidget(item, 0, Qt.AlignmentFlag.AlignHCenter)
            group.addStretch(1)
            button.clicked.connect(lambda checked=False, i=index: self.navigate.emit(i))
            self.modules.append(button)
        self.visible_modules = {i: True for i in range(2, 8)}

    def set_modules_visible(self, options):
        """Reorganiza los accesos visibles sin dejar huecos ni conexiones vacías."""
        self.visible_modules.update(options)
        for index, button in enumerate(self.modules, 2):
            button.setVisible(self.visible_modules[index])
        self.position_modules()
        self.update()

    def hex_radius(self):
        """Radio exterior limitado por ambos ejes, sin deformar el polígono."""
        return min(self.width() * .235, self.height() * .48)

    def regular_hexagon(self, radius):
        """Seis vértices equidistantes: todos los lados tienen igual longitud."""
        cx, cy = self.width() / 2, self.height() / 2
        return QPolygonF([
            QPointF(cx + radius * math.cos(math.radians(60 * i)),
                    cy + radius * math.sin(math.radians(60 * i)))
            for i in range(6)
        ])

    def resizeEvent(self, event):
        """Usa el mismo radio que el dibujo para colocar el contenido."""
        w, h = self.width(), self.height()
        radius = self.hex_radius()
        inner = radius * .92
        # El contenido ocupa la zona interior segura del hexágono.
        cw = round(inner * 1.46)
        ch = round(inner * 1.58)
        self.center.setGeometry(round((w-cw)/2), round((h-ch)/2), cw, ch)
        self.enter.setFixedWidth(min(255, round(cw * .90)))
        self.enter.setText("Entrar al laboratorio →" if cw >= 230 else "Laboratorio →")
        self.position_modules()
        super().resizeEvent(event)

    def position_modules(self):
        w, h = self.width(), self.height()
        radius = self.hex_radius()
        # Las tarjetas se acercan al centro si la ventana es muy ancha.
        card_w = min(round(w * .23), 245)
        card_h = min(max(104, round(h * .23)), 132)
        gap = max(10, round(w * .015))
        left = max(8, round(w/2-radius-gap-card_w))
        right = min(w-card_w-8, round(w/2+radius+gap))
        for indices, x in (((2,4,6), left), ((3,5,7), right)):
            active = [i for i in indices if self.visible_modules[i]]
            positions = (.20,.50,.80) if len(active)==3 else (.265,.735)
            for i,y in zip(active,positions):
                self.modules[i-2].setGeometry(x, round(h*y-card_h/2), card_w, card_h)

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
        # Conexiones calculadas a partir de la posición real de las tarjetas.
        p.setPen(QPen(QColor('#4A827A'), 1.5, Qt.PenStyle.DashLine))
        radius = self.hex_radius()
        cx, cy = w/2, h/2
        for i, button in enumerate(self.modules):
            if not self.visible_modules[i+2]:
                continue
            rect = button.geometry()
            left = i in (0, 2, 4)
            x = rect.right() if left else rect.left()
            y = rect.center().y()
            direction = 1 if left else -1
            elbow = QPointF(x + direction * 16, y)
            p.drawLine(QLineF(QPointF(x, y), elbow))
            p.drawLine(QLineF(elbow, QPointF(cx, cy)))
        # Doble contorno regular. El relleno oculta las líneas interiores.
        for r, fill, edge, width in [
            (radius, '#101819', '#304B49', 1.2),
            (radius * .92, COLORS['panel'], COLORS['primary'], 1.8)
        ]:
            p.setBrush(QColor(fill))
            p.setPen(QPen(QColor(edge), width))
            p.drawPolygon(self.regular_hexagon(r))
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
