"""Ventana principal v0.2: coordina las vistas y el worker existente.

El núcleo core/ no cambia. El laboratorio vive en views/lab_view.py;
las otras páginas conservan sus funciones de v0.1 hasta su rediseño.
"""
import json
from datetime import datetime
from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor
from PySide6.QtWidgets import (QMainWindow, QWidget, QFrame, QHBoxLayout,
    QVBoxLayout, QListWidget, QListWidgetItem, QStackedWidget,
    QPushButton, QComboBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMessageBox)
from desktop.styles import STYLESHEET, COLORS
from desktop.widgets.common import label, panel, page, scroll_page, text_area, status
from desktop.views.lab_view import LabView
from desktop.views.home_view import HomeView
from desktop.worker import ExperimentWorker


def yes_no(value):
    return 'Sí' if value else 'No'


def nav_icon(index):
    """Iconos lineales propios: se dibujan una sola vez al crear el menú."""
    pixmap = QPixmap(24, 24)
    pixmap.fill(Qt.GlobalColor.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(COLORS['bright']), 1.6))
    if index == 0:  # Cuadrícula de inicio
        for x in (3, 13):
            for y in (3, 13):
                p.drawRoundedRect(x, y, 8, 8, 2, 2)
    elif index == 1:  # Matraz
        p.drawLine(9, 3, 15, 3); p.drawLine(10, 3, 10, 9)
        p.drawLine(14, 3, 14, 9); p.drawLine(10, 9, 4, 19)
        p.drawLine(14, 9, 20, 19); p.drawLine(4, 19, 20, 19)
        p.drawLine(7, 14, 17, 14)
    elif index == 2:  # Certificado
        p.drawRoundedRect(5, 3, 14, 18, 2, 2)
        p.drawLine(8, 7, 16, 7); p.drawLine(8, 11, 16, 11)
        p.drawEllipse(12, 14, 5, 5)
    elif index == 3:  # Red de confianza
        p.drawRoundedRect(9, 2, 6, 6, 1, 1)
        p.drawRoundedRect(2, 15, 6, 6, 1, 1)
        p.drawRoundedRect(16, 15, 6, 6, 1, 1)
        p.drawLine(12, 8, 12, 12); p.drawLine(5, 12, 19, 12)
        p.drawLine(5, 12, 5, 15); p.drawLine(19, 12, 19, 15)
    elif index == 4:  # Mensajes en ambas direcciones
        p.drawLine(3, 7, 21, 7); p.drawLine(21, 7, 17, 3); p.drawLine(21, 7, 17, 11)
        p.drawLine(21, 17, 3, 17); p.drawLine(3, 17, 7, 13); p.drawLine(3, 17, 7, 21)
    else:  # Reloj de historial
        p.drawEllipse(3, 3, 18, 18); p.drawLine(12, 6, 12, 12); p.drawLine(12, 12, 16, 15)
    p.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    def __init__(self, scenarios):
        super().__init__()
        self.scenarios = scenarios
        self.worker = None
        self.history = []
        self.current_certificates = []
        self.setWindowTitle('TLS PKI Lab | Sentinel Graphite v0.2')
        self.resize(1280, 820)
        self.setMinimumSize(900, 620)
        self.setStyleSheet(STYLESHEET)
        self.build_interface()
        self.statusBar().showMessage('SYSTEM READY  /  Entorno local · TLS 1.3')

    # -----------------------------------------------------
    # Estructura y navegación
    # -----------------------------------------------------
    def build_interface(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        sidebar = QFrame()
        self.sidebar = sidebar  # Referencia para mostrar u ocultar el menú.
        sidebar.setObjectName('sidebar')
        sidebar.setFixedWidth(205)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(12, 24, 12, 16)
        side.addWidget(label('TLS / PKI LAB', 'brand'))
        side.addWidget(label('SENTINEL GRAPHITE / v0.2', 'eyebrow'))
        side.addSpacing(20)
        side.addWidget(label('WORKSPACE', 'muted'))
        self.navigation = QListWidget()
        for i, title in enumerate(('Inicio', 'Laboratorio', 'Certificados', 'Cadena PKI', 'Handshake', 'Historial')):
            self.navigation.addItem(QListWidgetItem(nav_icon(i), title))
        side.addWidget(self.navigation, 1)
        local = label('●  LOCAL / ONLINE', 'eyebrow')
        status(local, '●  ENTORNO LOCAL', 'success')
        side.addWidget(local)
        side.addWidget(label('Python · Qt · OpenSSL', 'muted'))
        root.addWidget(sidebar)
        # Cabecera permanente: el menú sigue accesible incluso estando oculto.
        workspace = QWidget()
        work_layout = QVBoxLayout(workspace)
        work_layout.setContentsMargins(0, 0, 0, 0)
        work_layout.setSpacing(0)
        toolbar = QFrame()
        toolbar.setStyleSheet('QFrame { background: #152021; border-bottom: 1px solid #304B49; }')
        tools = QHBoxLayout(toolbar)
        tools.setContentsMargins(14, 6, 14, 6)
        self.menu_button = QPushButton('☰  Mostrar menú')
        self.menu_button.setObjectName('secondary')
        self.menu_button.setAccessibleName('Mostrar u ocultar menú lateral')
        self.menu_button.clicked.connect(self.toggle_sidebar)
        tools.addWidget(self.menu_button)
        tools.addWidget(label('TLS / PKI LAB', 'eyebrow'))
        tools.addStretch(1)
        self.home_button = QPushButton('Inicio')
        self.home_button.setObjectName('secondary')
        self.home_button.clicked.connect(lambda: self.navigation.setCurrentRow(0))
        tools.addWidget(self.home_button)
        work_layout.addWidget(toolbar)
        self.pages = QStackedWidget()
        work_layout.addWidget(self.pages, 1)
        root.addWidget(workspace, 1)
        self.lab = LabView(self.scenarios)
        self.lab.run_requested.connect(self.start_experiment)
        self.lab.presentation_finished.connect(self.on_presentation_finished)
        # Las vistas de contenido largo tienen desplazamiento vertical.
        for widget in (self.build_home(), self.lab, self.build_certificates(),
                       self.build_chain(), self.build_handshake(), self.build_history()):
            self.pages.addWidget(scroll_page(widget))
        self.navigation.currentRowChanged.connect(self.change_page)
        self.navigation.setCurrentRow(0)
        # Inicio tiene el menú oculto de forma predeterminada.
        self.change_page(0)

    def set_sidebar_visible(self, visible):
        """Actualiza menú y botón sin depender de isVisible durante el arranque."""
        self.sidebar.setVisible(visible)
        self.menu_button.setText('☰  Ocultar menú' if visible else '☰  Mostrar menú')

    def toggle_sidebar(self):
        """El usuario puede abrir/cerrar el menú desde cualquier pantalla."""
        self.set_sidebar_visible(self.sidebar.isHidden())

    def change_page(self, index):
        """Al entrar a Inicio se oculta; al entrar a otro módulo se despliega."""
        if not 0 <= index < self.pages.count():
            return
        self.pages.setCurrentIndex(index)
        self.set_sidebar_visible(index != 0)
        self.home_button.setVisible(index != 0)

    def build_home(self):
        """La portada vive en su propio módulo, como el laboratorio."""
        home = HomeView(nav_icon)
        home.navigate.connect(self.navigation.setCurrentRow)
        return home

    # -----------------------------------------------------
    # Explorador (mantiene la vista técnica de la v0.1)
    # -----------------------------------------------------
    def build_certificates(self):
        widget, layout = page('Explorador X.509', 'Propiedades reales de los certificados configurados.')
        self.cert_context = label('Ejecuta un experimento para comenzar.', 'eyebrow')
        layout.addWidget(self.cert_context)
        self.cert_combo = QComboBox(); layout.addWidget(self.cert_combo)
        self.cert_heading = label('', 'sectionTitle'); layout.addWidget(self.cert_heading)
        self.cert_summary = label('', 'muted'); layout.addWidget(self.cert_summary)
        self.cert_view = text_area('Clave pública, firma, huella, extensiones y PEM.')
        self.cert_view.setMinimumHeight(300)
        layout.addWidget(self.cert_view, 1)
        self.cert_combo.currentIndexChanged.connect(self.show_certificate)
        return widget

    def show_certificate(self, index):
        if not 0 <= index < len(self.current_certificates):
            return
        c = self.current_certificates[index]; v = c['validity']; k = c['public_key']
        self.cert_heading.setText(c['common_name'])
        self.cert_summary.setText(f"Emisor: {c['issuer']}\nClave: {k['algorithm']} {k.get('key_size','')} bits\nVigencia: {v['status']}\nDesde: {v['not_before']}\nHasta: {v['not_after']}")
        self.cert_view.setPlainText(json.dumps(c, indent=2, ensure_ascii=False))

    # -----------------------------------------------------
    # Cadena PKI (se conserva hasta la siguiente subfase)
    # -----------------------------------------------------
    def build_chain(self):
        widget, layout = page('Cadena de confianza', 'Certificados presentados y verificación de relaciones.')
        self.chain_context = label('Sin experimento', 'eyebrow'); layout.addWidget(self.chain_context)
        row = QHBoxLayout(); self.nodes = []
        for i, title in enumerate(('Servidor','Intermedia','Raíz presentada')):
            card, cl = panel(); cl.addWidget(label(title, 'muted'))
            node = label('Sin analizar'); cl.addWidget(node); self.nodes.append(node)
            row.addWidget(card, 1)
            if i != 2: row.addWidget(label('→', 'sectionTitle'))
        layout.addLayout(row)
        anchor, al = panel(); al.addWidget(label('Ancla del cliente', 'sectionTitle'))
        self.anchor = label('Sin analizar'); al.addWidget(self.anchor); layout.addWidget(anchor)
        self.chain_view = text_area('Aquí aparecerán las firmas examinadas.'); self.chain_view.setMinimumHeight(220)
        layout.addWidget(self.chain_view, 1)
        return widget

    def update_chain(self, analysis):
        chain = analysis['chain_analysis']; certs = chain['certificates']
        for i, node in enumerate(self.nodes):
            if i >= len(certs):
                status(node, 'No presentado', 'warning')
                continue
            cert = certs[i]; valid = cert['validity']['is_valid']
            status(node, f"{cert['common_name']}\n{'Vigente' if valid else 'No vigente'}", 'success' if valid else 'danger')
        self.anchor.setText(f"{chain['trusted_ca']['common_name']}\nRuta examinada alcanza el ancla: {yes_no(chain['reaches_trust_anchor'])}")
        lines = [f"Certificados presentados: {chain['certificate_count']}", '', 'VERIFICACIÓN INDIVIDUAL DE FIRMAS', '']
        for link in chain['signature_links']:
            lines.append(f"{link['certificate']} → {link['issuer_candidate']}\nFirma: {'CORRECTA' if link['verified'] else 'INCORRECTA'}\n")
        if not chain['signature_links']:
            lines.append('No hay relaciones de firma disponibles para comprobar.')
        lines.extend(['', f"Ruta alcanza el ancla: {yes_no(chain['reaches_trust_anchor'])}", '', 'Análisis de archivos configurados; no sustituye a OpenSSL.'])
        self.chain_view.setPlainText('\n'.join(lines))

    # -----------------------------------------------------
    # Handshake: teoría separada de observaciones
    # -----------------------------------------------------
    def build_handshake(self):
        widget, layout = page('Análisis del handshake', 'Teoría del protocolo y resultados reales.')
        self.handshake_context = label('Sin experimento', 'eyebrow'); layout.addWidget(self.handshake_context)
        card, cl = panel(); cl.addWidget(label('TLS 1.3 / FLUJO TEÓRICO SIMPLIFICADO','eyebrow'))
        cl.addWidget(label('Cliente → ClientHello → Servidor\nCliente ← ServerHello ← Servidor\nCliente ← EncryptedExtensions ← Servidor\nCliente ← Certificate ← Servidor\nCliente ← CertificateVerify ← Servidor\nCliente ← Finished ← Servidor\nCliente → Finished → Servidor\nDatos de aplicación si la autenticación es satisfactoria.'))
        cl.addWidget(label('No es una captura de paquetes.', 'muted')); layout.addWidget(card)
        self.handshake_view = text_area('Eventos observados por el programa.'); self.handshake_view.setMinimumHeight(200)
        layout.addWidget(self.handshake_view, 1)
        return widget

    def update_handshake(self, r):
        lines = ['EVENTOS OBSERVADOS', '', f"TCP establecido: {yes_no(r['tcp_connected'])}", f"Handshake completado: {yes_no(r['handshake_completed'])}"]
        if r['handshake_completed']:
            lines.extend([f"Versión: {r['tls_version']}", f"Cipher suite: {r['cipher_suite']}"])
        if r['status'] == 'rejected':
            lines.extend(['', f"Código: {r['verify_code']}", f"Mensaje: {r['verify_message']}"])
        lines.extend(['', f"Intercambio exitoso: {yes_no(r['success'])}"])
        for key in ('client_error', 'server_error'):
            if r[key]: lines.extend(['', f'{key}: {r[key]}'])
        self.handshake_view.setPlainText('\n'.join(lines))

    # -----------------------------------------------------
    # Historial en memoria
    # -----------------------------------------------------
    def build_history(self):
        widget, layout = page('Historial de sesión', 'Doble clic en un resultado para volver a explorarlo.')
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(['Hora','Escenario','Resultado TLS','Código','Coincide con teoría'])
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.setMinimumHeight(260)
        self.history_table.cellDoubleClicked.connect(self.restore_history)
        layout.addWidget(self.history_table, 1)
        return widget

    def add_history(self, payload):
        self.history.append(payload); r = payload['result']
        row = self.history_table.rowCount(); self.history_table.insertRow(row)
        names = {'accepted':'Aceptada','rejected':'Rechazada','error':'Error'}
        values = (datetime.now().strftime('%H:%M:%S'), r['name'], names.get(r['status'],r['status']), str(r['verify_code']) if r['verify_code'] is not None else '—', yes_no(r['matches_expected']))
        for i, value in enumerate(values):
            self.history_table.setItem(row, i, QTableWidgetItem(value))

    def restore_history(self, row, _column):
        if self.worker is not None or self.lab.busy or not 0 <= row < len(self.history):
            return
        payload = self.history[row]
        self.lab.restore(payload); self.update_views(payload)
        self.navigation.setCurrentRow(1)
        self.statusBar().showMessage('Mostrando un resultado del historial; no se repite TLS.')

    # -----------------------------------------------------
    # Coordinación del worker y de la presentación
    # -----------------------------------------------------
    def start_experiment(self, scenario):
        if self.worker is not None:
            return
        # El worker de v0.1 ejecuta TLS y analiza certificados en segundo plano.
        self.worker = ExperimentWorker(scenario, self)
        self.worker.result_ready.connect(self.lab.reveal)
        self.worker.execution_error.connect(self.on_execution_error)
        self.worker.finished.connect(self.on_worker_finished)
        self.statusBar().showMessage(f'Ejecutando: {scenario.name}')
        self.worker.start()

    def on_presentation_finished(self, payload):
        # Solo ahora se actualizan las otras páginas y se agrega el historial.
        self.update_views(payload); self.add_history(payload)
        r = payload['result']
        self.statusBar().showMessage(f"Finalizado: {r['name']} · {'Coincide con teoría' if r['matches_expected'] else 'Revisar resultado'}")
        self.release_if_ready()

    def on_execution_error(self, message):
        self.lab.fail(message)
        self.statusBar().showMessage('Error de ejecución del laboratorio.')
        self.release_if_ready()

    def on_worker_finished(self):
        worker = self.worker; self.worker = None
        if worker is not None: worker.deleteLater()
        self.release_if_ready()

    def release_if_ready(self):
        # Dos condiciones: el hilo terminó Y no hay revelación visual pendiente.
        # Así no podemos iniciar otra prueba durante la animación.
        if self.worker is None and not self.lab.timer.isActive():
            self.lab.lock(False)

    def update_views(self, payload):
        r = payload['result']; a = payload['analysis']; chain = a['chain_analysis']
        context = f"ÚLTIMO RESULTADO MOSTRADO / {r['name']}"
        for item in (self.cert_context, self.chain_context, self.handshake_context):
            item.setText(context)
        self.current_certificates = list(chain['certificates']) + [chain['trusted_ca']]
        self.cert_combo.blockSignals(True); self.cert_combo.clear()
        for cert in chain['certificates']:
            self.cert_combo.addItem(f"Presentado: {cert['common_name']}")
        self.cert_combo.addItem(f"Ancla: {chain['trusted_ca']['common_name']}")
        self.cert_combo.setCurrentIndex(0); self.cert_combo.blockSignals(False)
        self.show_certificate(0); self.update_chain(a); self.update_handshake(r)

    def closeEvent(self, event):
        if self.worker is not None or self.lab.busy:
            QMessageBox.information(self, 'Experimento en curso', 'Finaliza la prueba antes de cerrar la aplicación.')
            event.ignore()
        else:
            event.accept()
