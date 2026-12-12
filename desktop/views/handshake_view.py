"""Inspector didáctico TLS 1.3 (Sentinel Graphite).

El tablero reproduce el modelo de un handshake completo, sin PSK,
HelloRetryRequest ni autenticación de cliente. No es una captura de red.
Los resultados observados proceden exclusivamente del controlador TLS.
"""
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import QColor, QPainter, QPen, QFont
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox, QProgressBar
from desktop.styles import COLORS
from desktop.widgets.common import label, panel, page, text_area, status

GRID_SIZE = 48
# Nombre, dirección (1 cliente->servidor, -1 inversa, 0 ambas),
# fase, protección y explicación original en español.
STEPS = (
    ('ClientHello', 1, 'NEGOCIACIÓN', 'Sin cifrado de handshake',
     'El cliente anuncia versiones, suites criptográficas y extensiones. En el flujo normal aporta una participación pública para establecer las claves.'),
    ('ServerHello', -1, 'NEGOCIACIÓN', 'Sin cifrado de handshake',
     'El servidor selecciona los parámetros y aporta su participación pública. Ambas partes pueden derivar los secretos de handshake; todavía falta autenticar al servidor.'),
    ('EncryptedExtensions', -1, 'PARÁMETROS', 'Cifrado de handshake',
     'El servidor comunica extensiones negociadas que no pertenecen a ServerHello. Desde aquí los mensajes del handshake se protegen con claves de handshake.'),
    ('Certificate', -1, 'AUTENTICACIÓN', 'Cifrado de handshake',
     'El servidor presenta su cadena X.509. El cliente necesita comprobar vigencia, identidad y ruta de confianza. Los cuatro errores de nuestro laboratorio pertenecen a esta validación.'),
    ('CertificateVerify', -1, 'AUTENTICACIÓN', 'Cifrado de handshake',
     'El servidor firma el contexto y el hash del transcript según TLS 1.3, demostrando posesión de la clave privada asociada a su certificado. No es la firma de la CA sobre el certificado.'),
    ('Finished · servidor', -1, 'CONFIRMACIÓN', 'Cifrado de handshake',
     'El servidor envía un MAC calculado sobre el transcript con una clave derivada del secreto de handshake. Confirma las claves y protege la integridad de la negociación.'),
    ('Finished · cliente', 1, 'CONFIRMACIÓN', 'Cifrado de handshake',
     'El cliente verifica los mensajes de autenticación del servidor y, si todo es correcto, envía su propio Finished. Nuestro modelo no solicita certificado de cliente.'),
    ('Datos de aplicación', 0, 'CANAL SEGURO', 'Claves de aplicación',
     'Tras completar la autenticación, las partes pueden intercambiar datos protegidos. En nuestro laboratorio el cliente envía un byte y el servidor devuelve ese byte.'),
)


class HandshakeBoard(QWidget):
    """Dibuja la secuencia y un punto móvil; no realiza operaciones de red."""
    def __init__(self):
        super().__init__()
        self.setMinimumHeight(485)
        self.setAccessibleName('Diagrama teórico de mensajes TLS 1.3')
        self.step = 0
        self.fraction = 0.0
        self.rejected = False

    def set_state(self, step, fraction=0.0, rejected=False):
        self.step = step
        self.fraction = max(0.0, min(1.0, fraction))
        self.rejected = rejected
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        p.fillRect(self.rect(), QColor(COLORS['board']))
        p.setPen(QPen(QColor(COLORS['border']), 0.65))
        for x in range(0, w, GRID_SIZE):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, GRID_SIZE):
            p.drawLine(0, y, w, y)
        left, right = w * .18, w * .82
        top, bottom = 70.0, h - 34.0
        spacing = (bottom - top) / len(STEPS)
        p.setPen(QPen(QColor(COLORS['border']), 1.2, Qt.PenStyle.DashLine))
        for x in (left, right):
            p.drawLine(QPointF(x, 47), QPointF(x, bottom + 8))
        # Cabeceras de los dos participantes.
        for x, name in ((left, 'CLIENTE'), (right, 'SERVIDOR')):
            rect = QRectF(x - 54, 10, 108, 37)
            p.setPen(QPen(QColor(COLORS['primary']), 1))
            p.setBrush(QColor(COLORS['panel']))
            p.drawRoundedRect(rect, 7, 7)
            p.setPen(QColor(COLORS['text']))
            p.setFont(QFont('Segoe UI', 10, QFont.Weight.DemiBold))
            p.drawText(rect, Qt.AlignmentFlag.AlignCenter, name)
        for i, (name, direction, phase, protection, explanation) in enumerate(STEPS):
            y = top + i * spacing + spacing * .55
            active = i == self.step
            # El rojo señala el tema de la comprobación, no un paquete capturado.
            color = COLORS['danger'] if self.rejected and i == 3 else (
                COLORS['bright'] if active else COLORS['primary'] if i < self.step else COLORS['muted'])
            if active:
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor('#203634'))
                p.drawRoundedRect(QRectF(left - 10, y - 24, right-left+20, 39), 5, 5)
            p.setPen(QPen(QColor(color), 2.0 if active else 1.0,
                          Qt.PenStyle.SolidLine if i <= self.step else Qt.PenStyle.DashLine))
            start, end = (right, left) if direction == -1 else (left, right)
            p.drawLine(QPointF(start, y), QPointF(end, y))
            # Flechas: el último renglón representa comunicación bidireccional.
            for dest, sign in ((end, 1 if end > start else -1),) + (((start, -1),) if direction == 0 else ()):
                p.drawLine(QPointF(dest, y), QPointF(dest-sign*8, y-5))
                p.drawLine(QPointF(dest, y), QPointF(dest-sign*8, y+5))
            p.setPen(QColor(color))
            p.setFont(QFont('Consolas', 10, QFont.Weight.DemiBold if active else QFont.Weight.Normal))
            p.drawText(QRectF(left+6, y-23, right-left-12, 20), Qt.AlignmentFlag.AlignCenter, name)
            if active:
                px = start + (end-start)*self.fraction
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(color))
                p.drawEllipse(QPointF(px, y), 4.5, 4.5)
        p.setPen(QColor(COLORS['muted']))
        p.setFont(QFont('Consolas', 8))
        p.drawText(QRectF(10, h-22, w-20, 18), Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                   'FIG. 04 / MODELO TEÓRICO · NO ES CAPTURA DE RED')
        p.end()


class HandshakeView(QWidget):
    """Controles del reproductor y panel independiente de observaciones."""
    def __init__(self):
        super().__init__()
        self.step = 0
        self.fraction = 0.0
        self.result = None
        # Un solo temporizador controla el avance y el punto móvil.
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self.tick)
        self.build_ui()
        self.refresh_step()

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(13)
        root.addWidget(label('Handshake TLS 1.3', 'title'))
        root.addWidget(label('Reproduce el protocolo y contrasta su teoría con el experimento real.', 'muted'))
        self.context = label('SIN EXPERIMENTO / MODO TEÓRICO', 'eyebrow')
        root.addWidget(self.context)
        model, ml = panel()
        ml.addWidget(label('01 / REPRODUCTOR DIDÁCTICO', 'eyebrow'))
        ml.addWidget(label('Handshake completo con autenticación del servidor. Sin reanudación ni autenticación de cliente.', 'muted'))
        self.board = HandshakeBoard()
        ml.addWidget(self.board)
        self.progress = QProgressBar()
        self.progress.setRange(0, len(STEPS))
        self.progress.setTextVisible(False)
        ml.addWidget(self.progress)
        controls = QHBoxLayout()
        self.reset_button = QPushButton('↺ Reiniciar')
        self.prev_button = QPushButton('← Anterior')
        self.play_button = QPushButton('▶ Reproducir')
        self.next_button = QPushButton('Siguiente →')
        for button in (self.reset_button, self.prev_button, self.next_button):
            button.setObjectName('secondary')
        for button in (self.reset_button, self.prev_button, self.play_button, self.next_button):
            controls.addWidget(button)
        self.speed = QComboBox()
        for title, duration in (('0.5×', 2600), ('1×', 1300), ('2×', 650)):
            self.speed.addItem(title, duration)
        self.speed.setCurrentIndex(1)
        self.speed.setAccessibleName('Velocidad de reproducción')
        controls.addWidget(self.speed)
        ml.addLayout(controls)
        self.reset_button.clicked.connect(self.reset)
        self.prev_button.clicked.connect(lambda: self.seek(self.step-1))
        self.next_button.clicked.connect(lambda: self.seek(self.step+1))
        self.play_button.clicked.connect(self.toggle_play)
        self.phase = label('', 'eyebrow')
        self.heading = label('', 'sectionTitle')
        self.protection = label('', 'muted')
        self.description = label('')
        for widget in (self.phase, self.heading, self.protection, self.description):
            ml.addWidget(widget)
        root.addWidget(model)
        observed, ol = panel()
        ol.addWidget(label('02 / RESULTADOS OBSERVADOS', 'eyebrow'))
        self.outcome = label('Todavía no hay un experimento ejecutado.', 'sectionTitle')
        ol.addWidget(self.outcome)
        self.notice = label('Puedes estudiar el modelo sin ejecutar una conexión.', 'muted')
        ol.addWidget(self.notice)
        self.observed = text_area('Ejecuta un escenario en Laboratorio para cargar observaciones.')
        self.observed.setMinimumHeight(155)
        ol.addWidget(self.observed)
        root.addWidget(observed)
        root.addStretch(1)

    def refresh_step(self):
        """Actualiza texto, controles y tablero desde el estado del reproductor."""
        name, direction, phase, protection, explanation = STEPS[self.step]
        rejected = bool(self.result and self.result['status'] == 'rejected')
        self.board.set_state(self.step, self.fraction, rejected)
        self.phase.setText(f'{self.step+1:02d} / {len(STEPS):02d} · {phase}')
        self.heading.setText(name)
        self.protection.setText(f'Protección: {protection}')
        self.description.setText(explanation)
        self.progress.setValue(self.step+1)
        self.prev_button.setEnabled(self.step > 0)
        self.next_button.setEnabled(self.step < len(STEPS)-1)

    def pause(self):
        self.timer.stop()
        self.play_button.setText('▶ Reproducir')

    def seek(self, index):
        self.pause()
        self.step = max(0, min(len(STEPS)-1, index))
        self.fraction = 0.0
        self.refresh_step()

    def reset(self):
        self.seek(0)

    def toggle_play(self):
        if self.timer.isActive():
            self.pause()
            return
        if self.step == len(STEPS)-1 and self.fraction >= 1:
            self.reset()
        self.play_button.setText('Ⅱ Pausar')
        self.timer.start()

    def tick(self):
        """Avance visual; no corresponde a tiempos medidos por TLS."""
        self.fraction += self.timer.interval() / self.speed.currentData()
        if self.fraction >= 1.0:
            if self.step == len(STEPS)-1:
                self.fraction = 1.0
                self.pause()
            else:
                self.step += 1
                self.fraction = 0.0
                self.refresh_step()
        self.board.set_state(self.step, self.fraction,
                             bool(self.result and self.result['status'] == 'rejected'))

    def load_payload(self, payload):
        """Carga datos reales sin inferir mensajes ni etapas observadas."""
        r = payload['result']
        self.result = r
        self.reset()
        self.context.setText(f"ÚLTIMO RESULTADO / {r['name']}")
        if r['status'] == 'rejected':
            status(self.outcome, f"Validación rechazada · Error {r['verify_code']}", 'danger')
            self.notice.setText('El rojo en Certificate destaca el tema del fallo X.509. La secuencia sigue mostrando el caso teórico completo; no sabemos qué mensajes exactos llegaron a cada extremo.')
        elif r['status'] == 'accepted':
            status(self.outcome, 'Conexión aceptada', 'success')
            self.notice.setText('El handshake y el intercambio de datos se completaron. El diagrama es explicativo, no un registro de mensajes capturados.')
        else:
            status(self.outcome, 'Error de ejecución', 'warning')
            self.notice.setText('Un problema de ejecución no implica necesariamente un fallo de validación de certificados.')
        yes = lambda value: 'Sí' if value else 'No'
        lines = [f"Escenario: {r['name']}",
                 f"TCP establecido: {yes(r['tcp_connected'])}",
                 f"Handshake completado por el cliente: {yes(r['handshake_completed'])}",
                 f"Intercambio de aplicación exitoso: {yes(r['success'])}"]
        if r['handshake_completed']:
            lines += [f"Versión: {r['tls_version']}", f"Cipher suite: {r['cipher_suite']}"]
        if r['verify_code'] is not None:
            lines += [f"Código de validación: {r['verify_code']}", f"Mensaje: {r['verify_message']}"]
        for key, title in (('client_error', 'Cliente'), ('server_error', 'Servidor')):
            if r.get(key):
                lines += ['', f'{title}: {r[key]}']
        self.observed.setPlainText('\n'.join(lines))
