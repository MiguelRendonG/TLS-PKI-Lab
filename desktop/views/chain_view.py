"""Mapa interactivo de la PKI de nuestro laboratorio.

Visualiza exclusivamente los datos del analizador y del experimento.
No construye rutas generales X.509 ni simula verificaciones de OpenSSL.
"""
from PySide6.QtCore import Qt, Signal, QSize, QPointF, QRectF
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QToolButton, QPushButton, QSizePolicy)

from desktop.styles import COLORS
from desktop.widgets.common import label, panel, status, text_area

GRID_SIZE = 48
ROLES = ('Certificado del servidor', 'CA intermedia', 'CA raíz presentada',
         'Ancla de confianza del cliente')
VALIDITY = {'valid': 'Vigente', 'expired': 'Expirado',
            'not_yet_valid': 'Todavía no vigente'}


def chain_facts(chain):
    """Resume evidencia del analizador; None significa no comprobado.

    El orden servidor -> intermedia -> raíz corresponde a esta PKI,
    no a cualquier cadena de certificados de Internet.
    """
    certs = chain['certificates']
    anchor = chain['trusted_ca']
    links = chain['signature_links']
    # Los primeros n-1 enlaces son los pares consecutivos presentados.
    # Una eventual relación adicional enlaza el último con el ancla.
    adjacent = [links[j]['verified'] if j < len(certs)-1 and j < len(links)
                else None for j in range(2)]
    root_match = (certs[2]['fingerprint_sha256'] == anchor['fingerprint_sha256']
                  if len(certs) >= 3 else None)
    return {'adjacent': adjacent, 'root_match': root_match,
            'verified_count': sum(link['verified'] for link in links),
            'link_count': len(links),
            'route': chain['reaches_trust_anchor']}


def node_icon(anchor=False):
    """Iconos lineales propios, sin recursos externos."""
    pix = QPixmap(44, 44)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(COLORS['bright']), 1.8))
    if anchor:
        p.drawLine(22, 4, 36, 10); p.drawLine(36, 10, 36, 24)
        p.drawLine(36, 24, 29, 34); p.drawLine(29, 34, 22, 39)
        p.drawLine(22, 39, 15, 34); p.drawLine(15, 34, 8, 24)
        p.drawLine(8, 24, 8, 10); p.drawLine(8, 10, 22, 4)
        p.drawRoundedRect(QRectF(16, 19, 12, 10), 2, 2)
        p.drawArc(QRectF(18, 12, 8, 13), 0, 180 * 16)
    else:
        p.drawRoundedRect(QRectF(9, 4, 26, 35), 4, 4)
        for y in (12, 18, 24):
            p.drawLine(15, y, 29 if y != 24 else 23, y)
        p.setBrush(QColor(COLORS['board']))
        p.drawEllipse(QPointF(30, 32), 6, 6)
    p.end()
    return QIcon(pix)


class GridBoard(QWidget):
    """Fondo técnico; el tamaño de la cuadrícula no depende de la ventana."""
    def paintEvent(self, event):
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(COLORS['board']))
        p.setPen(QPen(QColor(COLORS['border']), 0.65))
        for x in range(0, self.width(), GRID_SIZE):
            p.drawLine(x, 0, x, self.height())
        for y in range(0, self.height(), GRID_SIZE):
            p.drawLine(0, y, self.width(), y)
        p.end()


class ChainView(QWidget):
    # El índice corresponde a la lista de CertificatesView:
    # primero los certificados presentados, después el ancla del cliente.
    open_certificate = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.payload = None
        self.selected = 0
        self.nodes = []
        self.links = []
        self.build_ui()
        self.refresh_nodes()
        self.select_node(0)

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 20)
        root.setSpacing(14)
        root.addWidget(label('Cadena de confianza', 'title'))
        root.addWidget(label('Explora las firmas, la ruta de certificación y el ancla del cliente.', 'muted'))
        self.context = label('SIN EXPERIMENTO / Ejecuta una prueba en Laboratorio', 'eyebrow')
        root.addWidget(self.context)

        # Resumen: las firmas verificadas y la confianza son independientes.
        metrics = QHBoxLayout()
        self.metrics = {}
        for key, title in [('count', 'Certificados presentados'), ('signatures', 'Relaciones verificadas'),
                           ('route', 'Ruta hacia el ancla'), ('tls', 'Resultado TLS real')]:
            card, layout = panel()
            layout.addWidget(label(title, 'muted'))
            value = label('—', 'metric')
            layout.addWidget(value)
            self.metrics[key] = value
            metrics.addWidget(card, 1)
        root.addLayout(metrics)

        root.addWidget(label('01 / MAPA DE CERTIFICACIÓN', 'eyebrow'))
        board = GridBoard()
        board.setMinimumHeight(320)
        layout = QGridLayout(board)
        layout.setContentsMargins(14, 18, 14, 18)
        layout.setHorizontalSpacing(5)
        layout.setVerticalSpacing(6)
        for col in (0, 2, 4):
            layout.setColumnStretch(col, 1)
        for idx in range(4):
            button = QToolButton()
            button.setIcon(node_icon(idx == 3))
            button.setIconSize(QSize(40, 40))
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
            button.setMinimumWidth(128)
            button.setMinimumHeight(116)
            button.setAccessibleName(ROLES[idx])
            button.clicked.connect(lambda checked=False, j=idx: self.select_node(j))
            self.nodes.append(button)
            if idx < 3:
                layout.addWidget(button, 0, idx * 2)
            else:
                layout.addWidget(button, 2, 4)

        # Cada flecha expresa una relación examinada, no una suposición.
        for col in (1, 3):
            link = label('→\nSin datos')
            link.setAlignment(Qt.AlignmentFlag.AlignCenter)
            link.setMinimumWidth(64)
            layout.addWidget(link, 0, col)
            self.links.append(link)
        self.anchor_link = label('⋮\nSin datos')
        self.anchor_link.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.anchor_link, 1, 4)
        self.anchor_note = label('El ancla se configura en el cliente; recibir una raíz no implica confiar en ella.', 'muted')
        self.anchor_note.setAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
        layout.addWidget(self.anchor_note, 1, 0, 2, 4)
        root.addWidget(board)
        root.addWidget(label('Las flechas van del certificado a su emisor. Verde: comprobación positiva; ámbar: sin evidencia; rojo: comprobación negativa.', 'muted'))

        # Inspector: seleccionable incluso si el nodo no fue presentado.
        card, layout = panel()
        layout.addWidget(label('02 / INSPECTOR DEL NODO', 'eyebrow'))
        self.detail_title = label('Selecciona un nodo', 'sectionTitle')
        self.detail_status = label('Sin datos', 'muted')
        self.detail = label('')
        self.detail.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        layout.addWidget(self.detail_title)
        layout.addWidget(self.detail_status)
        layout.addWidget(self.detail)
        self.open_button = QPushButton('Abrir en explorador de certificados →')
        self.open_button.setObjectName('secondary')
        self.open_button.clicked.connect(self.open_selected)
        layout.addWidget(self.open_button, 0, Qt.AlignmentFlag.AlignLeft)
        root.addWidget(card)

        card, layout = panel()
        layout.addWidget(label('03 / DIAGNÓSTICO DE LA RUTA', 'eyebrow'))
        self.diagnosis = label('Ejecuta un experimento para obtener el diagnóstico.')
        layout.addWidget(self.diagnosis)
        self.evidence = text_area('Aquí aparecerán las firmas examinadas y los resultados reales.')
        self.evidence.setMinimumHeight(140)
        layout.addWidget(self.evidence)
        layout.addWidget(label('Análisis independiente de archivos configurados. No es una captura del tráfico ni sustituye la validación completa de OpenSSL.', 'muted'))
        root.addWidget(card)
        root.addStretch(1)

    def certificate_at(self, index):
        """No confunde una raíz no presentada con el ancla disponible."""
        if self.payload is None:
            return None
        chain = self.payload['analysis']['chain_analysis']
        if index == 3:
            return chain['trusted_ca']
        certs = chain['certificates']
        return certs[index] if index < len(certs) else None

    def refresh_nodes(self):
        names = ('Servidor', 'Intermedia', 'Raíz presentada', 'Ancla del cliente')
        for idx, button in enumerate(self.nodes):
            cert = self.certificate_at(idx)
            if cert is None:
                desc = 'Sin datos' if self.payload is None else 'No presentado'
                tone = 'muted' if self.payload is None else 'warning'
            else:
                desc = VALIDITY.get(cert['validity']['status'], cert['validity']['status'])
                tone = 'success' if cert['validity']['is_valid'] else 'danger'
                # La vigencia de una raíz y su confianza no son equivalentes.
                if idx == 2:
                    chain = self.payload['analysis']['chain_analysis']
                    if chain_facts(chain)['root_match'] is False:
                        desc += ' · Ancla distinta'
                        tone = 'danger'
                elif idx == 3:
                    desc += ' · Configurada'
            color = COLORS[tone]
            button.setText(f'{names[idx]}\n{desc}')
            button.setToolTip(cert['common_name'] if cert else desc)
            border = COLORS['primary'] if self.selected == idx else color
            style = 'dashed' if cert is None else 'solid'
            # La selección se distingue también por grosor y fondo.
            background = '#284640' if self.selected == idx else COLORS['panel']
            button.setStyleSheet(f'''QToolButton {{ background: {background}; color: {color};
                border: {2 if self.selected == idx else 1}px {style} {border};
                border-radius: 10px; padding: 6px; font-weight: 600; }}
                QToolButton:hover, QToolButton:focus {{ background: #284640; border-color: #78D5C6; }}''')

    def select_node(self, index):
        self.selected = index
        self.refresh_nodes()
        cert = self.certificate_at(index)
        self.detail_title.setText(ROLES[index])
        self.open_button.setEnabled(cert is not None)
        if cert is None:
            status(self.detail_status, 'Sin datos' if self.payload is None else 'No presentado', 'muted' if self.payload is None else 'warning')
            self.detail.setText('Ejecuta un experimento desde Laboratorio.' if self.payload is None else
                'Este certificado no está en el archivo presentado por el servidor. Su ausencia por sí sola no siempre implica un error: la raíz normalmente puede omitirse si el cliente ya confía en ella.')
            return
        valid = cert['validity']
        status(self.detail_status, VALIDITY.get(valid['status'], valid['status']),
               'success' if valid['is_valid'] else 'danger')
        key = cert['public_key']
        role_note = (
            'Identidad final que el cliente intenta autenticar.',
            'Autoridad que puede emitir el certificado del servidor.',
            'Raíz incluida en el archivo presentado; su inclusión no demuestra confianza.',
            'Certificado que el cliente ha configurado como ancla de confianza.'
        )[index]
        self.detail.setText(f"{role_note}\nNombre: {cert['common_name']}\nEmisor: {cert['issuer']}\n"
            f"Clave pública: {key['algorithm']} {key.get('key_size', '')} bits\n"
            f"Válido desde: {valid['not_before']}\nVálido hasta: {valid['not_after']}\n"
            f"Huella SHA-256: {cert['fingerprint_sha256']}")

    def open_selected(self):
        if self.certificate_at(self.selected) is None:
            return
        chain = self.payload['analysis']['chain_analysis']
        index = len(chain['certificates']) if self.selected == 3 else self.selected
        self.open_certificate.emit(index)

    def load_payload(self, payload):
        """Actualiza desde un experimento real o una instantánea del historial."""
        self.payload = payload
        result = payload['result']
        analysis = payload['analysis']
        chain = analysis['chain_analysis']
        facts = chain_facts(chain)
        certs = chain['certificates']
        self.context.setText(f"RESULTADO MOSTRADO / {result['name']}")
        status(self.metrics['count'], str(chain['certificate_count']), 'primary')
        n, total = facts['verified_count'], facts['link_count']
        status(self.metrics['signatures'], f'{n}/{total}' if total else 'Sin evidencia',
               ('success' if n == total else 'danger') if total else 'warning')
        status(self.metrics['route'], 'Establecida' if facts['route'] else 'No establecida',
               'success' if facts['route'] else 'danger')
        tls_text, tls_color = {'accepted': ('Aceptada', 'success'), 'rejected': ('Rechazada', 'danger'),
                               'error': ('Error de ejecución', 'warning')}.get(result['status'], ('Sin datos', 'muted'))
        status(self.metrics['tls'], tls_text, tls_color)
        for widget, value in zip(self.links, facts['adjacent']):
            status(widget, '→\nFirma OK' if value is True else '→\nFirma incorrecta' if value is False else '⋯\nSin evidencia',
                   'success' if value is True else 'danger' if value is False else 'warning')
        match = facts['root_match']
        if match is not None:
            status(self.anchor_link, '↓\nMisma huella' if match else '×\nHuella distinta', 'success' if match else 'danger')
        else:
            status(self.anchor_link, '⋮\nRaíz no enviada', 'warning')
        self.anchor_note.setText(f"Ancla configurada: {chain['trusted_ca']['common_name']}\n"
            + ('La ruta examinada llega a esta autoridad.' if facts['route'] else 'La ruta examinada no alcanza esta autoridad.')
            + ('\nUna raíz omitida puede ser normal si existe un enlace válido hacia el ancla.' if match is None else ''))

        # El diagnóstico no sustituye la decisión del protocolo; se basa
        # en resultados observados, no en el ID del escenario.
        explanations = []
        if len(certs) == 1 and not facts['route']:
            explanations.append('Falta una relación de certificación disponible para llegar al ancla: el servidor presenta solo su certificado.')
        if match is False:
            explanations.append('La raíz presentada y el ancla configurada son certificados distintos. Las firmas pueden ser correctas sin que exista confianza.')
        if any(not c['validity']['is_valid'] for c in certs):
            explanations.append('Al menos un certificado presentado está fuera de su periodo de validez.')
        if not analysis['hostname_analysis']['matches']:
            explanations.append('La identidad DNS esperada no coincide con los nombres del certificado del servidor.')
        if facts['route']:
            explanations.append('La ruta examinada llega al ancla; esto no garantiza por sí solo la aceptación TLS.')
        elif not explanations:
            explanations.append('La ruta examinada no llega al ancla de confianza.')
        self.diagnosis.setText('\n\n'.join(explanations))
        lines = ['[PKI] RELACIONES EXAMINADAS']
        if not total:
            lines.append('[N/D] No hay pares disponibles para verificar. No significa que una firma sea incorrecta.')
        for link in chain['signature_links']:
            lines.append(f"[{'OK' if link['verified'] else 'ERR'}] {link['certificate']} → {link['issuer_candidate']}")
            if link.get('error'):
                lines.append(f"      {link['error']}")
        lines.append(f"[TLS] {tls_text}")
        if result.get('verify_code') is not None:
            lines.append(f"[OPENSSL] {result['verify_code']} / {result['verify_message']}")
        elif result.get('client_error'):
            lines.append(f"[ERROR] {result['client_error']}")
        self.evidence.setPlainText('\n'.join(lines))
        self.select_node(0)
