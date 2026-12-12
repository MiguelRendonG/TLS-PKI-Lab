"""Diagrama propio dibujado con QPainter, sin imágenes externas ni HTML."""
from PySide6.QtCore import Qt, QRectF, QPointF, QTimer
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import QWidget
from desktop.styles import COLORS as C


class ConnectionBoard(QWidget):
    # Cambiar este valor aumenta o reduce las celdas del tablero.
    GRID_SIZE = 48

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(188)
        self.result = None
        self.stage = 0
        self.running = False
        self.pulse = 0.0
        # El pequeño punto móvil es una transición visual, no un paquete capturado.
        self.motion = QTimer(self)
        self.motion.setInterval(25)
        self.motion.timeout.connect(self.advance_pulse)

    def advance_pulse(self):
        self.pulse = min(1.0, self.pulse + 0.075)
        self.update()
        if self.pulse >= 1.0:
            self.motion.stop()

    def show_stage(self, result=None, stage=0, running=False):
        """Recibe datos observados y la etapa visual que debe revelarse."""
        self.motion.stop()
        self.result, self.stage, self.running = result, stage, running
        self.pulse = 0.0
        if stage in (1, 2):
            self.motion.start()
        self.update()  # Solicita repintado; no bloquea el hilo gráfico.

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        # Fondo y cuadrícula en píxeles reales, para evitar celdas diminutas.
        p.fillRect(self.rect(), QColor(C['board']))
        p.setPen(QPen(QColor('#29403E'), 1))
        for x in range(0, self.width(), self.GRID_SIZE):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), self.GRID_SIZE):
            p.drawLine(0, y, self.width(), y)

        # Sistema de coordenadas lógico para adaptar el dibujo al tamaño.
        scale = min(self.width() / 700, self.height() / 188)
        p.translate((self.width() - 700 * scale) / 2,
                    (self.height() - 188 * scale) / 2)
        p.scale(scale, scale)

        def pen(color, width=1.5, dashed=False):
            q = QPen(QColor(color), width)
            if dashed:
                q.setStyle(Qt.PenStyle.DashLine)
            p.setPen(q)

        def text(x, y, w, h, value, color=C['text'], size=12, mono=False):
            p.setFont(QFont('Consolas' if mono else 'Segoe UI', size))
            pen(color, 1)
            p.drawText(QRectF(x, y, w, h), Qt.AlignmentFlag.AlignCenter, value)

        def line(x1, y1, x2, y2):
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        for x, name, server in [(22, 'Cliente', False), (528, 'Servidor', True)]:
            pen('#416965')
            p.setBrush(QColor(C['panel']))
            p.drawRoundedRect(QRectF(x, 25, 150, 130), 10, 10)
            p.setBrush(Qt.BrushStyle.NoBrush)
            pen(C['bright'], 2)
            if not server:
                p.drawRoundedRect(QRectF(x+51, 41, 48, 32), 3, 3)
                line(x+75, 73, x+75, 82)
                line(x+60, 82, x+90, 82)
            else:
                for yy in (40, 61):
                    p.drawRoundedRect(QRectF(x+50, yy, 50, 16), 3, 3)
                    p.drawEllipse(QPointF(x+59, yy+8), 2, 2)
                    line(x+69, yy+8, x+91, yy+8)
            text(x, 90, 150, 24, name, size=14)
            text(x, 118, 150, 18, '127.0.0.1', C['muted'], 10, True)

        r = self.result or {}
        # No se muestra éxito o fallo antes de contar con el resultado real.
        tcp = (C['success'] if r.get('tcp_connected') else C['danger']) if self.stage >= 1 else C['border']
        tls = (C['success'] if r.get('handshake_completed') else C['danger']) if self.stage >= 2 else C['border']
        for y, color, name, revealed in [(62,tcp,'TCP / TRANSPORTE',self.stage>=1), (120,tls,'TLS / HANDSHAKE',self.stage>=2)]:
            pen(color, 2, not revealed or color == C['danger'])
            line(172,y,528,y)
            p.setBrush(QColor(C['board']))
            p.drawEllipse(QPointF(350,y), 13,13)
            p.setBrush(Qt.BrushStyle.NoBrush)
            pen(color, 2)
            if revealed and color == C['success']:
                line(344,y,348,y+4); line(348,y+4,357,y-6)
            elif revealed:
                line(345,y-5,355,y+5); line(355,y-5,345,y+5)
            else:
                line(345,y,355,y)
            text(180,y-28,340,19,name,color if revealed else C['muted'],10,True)
        if self.stage in (1, 2) and self.pulse < 1.0:
            y = 62 if self.stage == 1 else 120
            color = tcp if self.stage == 1 else tls
            # La transición se detiene en el centro si la comprobación falló.
            distance = 356 if color == C['success'] else 178
            pen(color, 1)
            p.setBrush(QColor(color))
            p.drawEllipse(QPointF(172 + distance * self.pulse, y), 4, 4)
            p.setBrush(Qt.BrushStyle.NoBrush)
        footer = 'EJECUCIÓN REAL EN CURSO' if self.running else ('PRESENTACIÓN DE RESULTADOS' if 0 < self.stage < 7 else 'LOOPBACK / FIG. 01')
        text(10,166,680,18,footer,C['muted'],9,True)
        p.end()
