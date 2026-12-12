"""Ventana principal v0.2: coordina las vistas y el worker existente.

El núcleo core/ no cambia. El laboratorio vive en views/lab_view.py;
Inicio, Certificados, Cadena PKI y Handshake tienen módulos propios.
"""
from datetime import datetime
from PySide6.QtCore import Qt, QSettings
from PySide6.QtGui import QIcon, QPixmap, QPainter, QPen, QColor, QBrush
from PySide6.QtWidgets import (QMainWindow, QWidget, QFrame, QHBoxLayout,
    QVBoxLayout, QListWidget, QListWidgetItem, QStackedWidget,
    QPushButton, QTableWidget, QTableWidgetItem, QHeaderView,
    QAbstractItemView, QMessageBox, QDialog, QDialogButtonBox, QCheckBox)
from desktop.styles import STYLESHEET, COLORS
from desktop.widgets.common import label, panel, page, scroll_page, text_area, status
from desktop.views.lab_view import LabView
from desktop.views.home_view import HomeView
from desktop.views.certificates_view import CertificatesView
from desktop.views.chain_view import ChainView
from desktop.views.handshake_view import HandshakeView
from desktop.views.sandbox_view import SandboxView
from desktop.views.detective_view import DetectiveView
from core.sandbox import annotate_sandbox_payload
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
    elif index == 6:  # Controles de configuración del Sandbox
        for y, x in ((5, 8), (12, 16), (19, 10)):
            p.drawLine(3, y, 21, y)
            p.setBrush(QColor(COLORS['sidebar']))
            p.drawEllipse(x-2, y-2, 4, 4)
    elif index == 7:  # Lupa del modo detective
        p.drawEllipse(3, 3, 13, 13); p.drawLine(14, 14, 21, 21)
    else:  # Reloj de historial
        p.drawEllipse(3, 3, 18, 18); p.drawLine(12, 6, 12, 12); p.drawLine(12, 12, 16, 15)
    p.end()
    return QIcon(pixmap)


class MainWindow(QMainWindow):
    def __init__(self, scenarios):
        super().__init__()
        self.scenarios = scenarios
        self.worker = None
        self.active_view = None  # Vista que posee la prueba y su animación.
        self.history = []
        self.analysis_source = None
        # Preferencias locales persistentes; no modifican archivos ni la PKI.
        self.settings = QSettings("TLS PKI Lab", "Sentinel Graphite")
        self.optional = {6: self.settings.value("modules/sandbox", True, type=bool),
                         7: self.settings.value("modules/detective", True, type=bool)}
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
        for i, title in enumerate(('Inicio', 'Laboratorio', 'Certificados', 'Cadena PKI', 'Handshake', 'Historial', 'Modo libre', 'Modo detective')):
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
        self.settings_button = QPushButton("⚙  Configuración")
        self.settings_button.setObjectName("secondary")
        self.settings_button.clicked.connect(self.open_settings)
        tools.addWidget(self.settings_button)
        work_layout.addWidget(toolbar)
        # Contexto persistente de las vistas de análisis: no confundir la
        # selección actual del laboratorio con el último resultado cargado.
        self.analysis_context = label('', 'analysisContext')
        self.analysis_context.hide()
        work_layout.addWidget(self.analysis_context)
        self.pages = QStackedWidget()
        work_layout.addWidget(self.pages, 1)
        root.addWidget(workspace, 1)
        self.lab = LabView(self.scenarios)
        self.sandbox = SandboxView(self.scenarios)
        self.detective = DetectiveView(self.scenarios)
        # Un solo worker para ambas vistas, manteniendo su origen.
        for view in (self.lab, self.sandbox, self.detective):
            view.run_requested.connect(lambda scenario, v=view: self.start_experiment(scenario, v))
            view.presentation_finished.connect(self.on_presentation_finished)
        # Las vistas de contenido largo tienen desplazamiento vertical.
        for widget in (self.build_home(), self.lab, self.build_certificates(),
                       self.build_chain(), self.build_handshake(), self.build_history(), self.sandbox, self.detective):
            self.pages.addWidget(scroll_page(widget))
        self.navigation.currentRowChanged.connect(self.change_page)
        self.navigation.setCurrentRow(0)
        # Inicio tiene el menú oculto de forma predeterminada.
        self.change_page(0)
        self.apply_module_visibility()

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
        if not self.optional.get(index, True):
            self.navigation.setCurrentRow(0)
            return
        # Pausar la reproducción cuando se abandona el inspector.
        if index != 4:
            self.handshake_page.pause()
        self.pages.setCurrentIndex(index)
        self.set_sidebar_visible(index != 0)
        self.home_button.setVisible(index != 0)
        self.refresh_analysis_context()

    def refresh_analysis_context(self):
        """Identifica la procedencia de los datos sin repetir el experimento."""
        self.analysis_context.setVisible(self.pages.currentIndex() in (2, 3, 4))
        if self.analysis_source is None:
            text = 'Sin resultado experimental cargado · Ejecuta una prueba en Laboratorio.'
        else:
            r = self.analysis_source['result']
            source = 'Modo libre' if r['id'].startswith('sandbox_') else 'Laboratorio'
            time = self.analysis_source.get('session_time', '—')
            text = f"Datos del último resultado consultado: {r['name']} · {source} · {time}"
            if source == 'Modo libre' and not self.optional[6]:
                text += ' · Módulo oculto: ejecuta una prueba base para sustituir estos datos.'
        self.analysis_context.setText(text)

    def build_home(self):
        """La portada vive en su propio módulo, como el laboratorio."""
        self.home = HomeView(nav_icon)
        self.home.navigate.connect(self.navigation.setCurrentRow)
        return self.home

    def open_settings(self):
        """Oculta módulos opcionales sin desinstalarlos ni borrar datos."""
        if self.active_view is not None:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Configuración · módulos visibles")
        dialog.setMinimumWidth(450)
        layout = QVBoxLayout(dialog)
        layout.addWidget(label("Modo de presentación", "sectionTitle"))
        layout.addWidget(label("Desmarca las funciones opcionales para ocultarlas de Inicio y del menú. Puedes volver a activarlas en cualquier momento.", "muted"))
        sandbox = QCheckBox("Mostrar modo libre (Sandbox)")
        detective = QCheckBox("Mostrar modo detective")
        sandbox.setChecked(self.optional[6]); detective.setChecked(self.optional[7])
        layout.addWidget(sandbox); layout.addWidget(detective)
        layout.addWidget(label("Los registros Sandbox se ocultan del historial mientras el módulo esté oculto. Las preferencias se guardan en este equipo.", "muted"))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.optional = {6: sandbox.isChecked(), 7: detective.isChecked()}
            self.settings.setValue("modules/sandbox", self.optional[6])
            self.settings.setValue("modules/detective", self.optional[7])
            self.settings.sync()
            self.apply_module_visibility()

    def apply_module_visibility(self):
        # Los índices de las páginas permanecen estables aunque se oculten.
        if not self.optional.get(self.pages.currentIndex(), True):
            self.navigation.setCurrentRow(0)
        for index, visible in self.optional.items():
            self.navigation.item(index).setHidden(not visible)
        self.home.board.set_modules_visible(self.optional)
        self.refresh_analysis_context()
        for row, payload in enumerate(self.history):
            hidden = payload["result"]["id"].startswith("sandbox_") and not self.optional[6]
            self.history_table.setRowHidden(row, hidden)
        self.refresh_history_count()

    # -----------------------------------------------------
    # Explorador avanzado (fase 6.7.2)
    # -----------------------------------------------------
    def build_certificates(self):
        # La vista administra sus propios controles y el comparador.
        self.certificates_view = CertificatesView()
        return self.certificates_view

    # -----------------------------------------------------
    # Cadena PKI interactiva (fase 6.7.3)
    # -----------------------------------------------------
    def build_chain(self):
        self.chain_page = ChainView()
        self.chain_page.open_certificate.connect(self.open_chain_certificate)
        return self.chain_page

    def open_chain_certificate(self, index):
        """Selecciona el certificado del nodo en el explorador existente."""
        if 0 <= index < self.certificates_view.cert_list.count():
            self.certificates_view.cert_list.setCurrentRow(index)
            self.navigation.setCurrentRow(2)

    # -----------------------------------------------------
    # Handshake: teoría separada de observaciones
    # -----------------------------------------------------
    def build_handshake(self):
        self.handshake_page = HandshakeView()
        return self.handshake_page

    # -----------------------------------------------------
    # Historial en memoria
    # -----------------------------------------------------
    def build_history(self):
        widget, layout = page('Historial de sesión', 'Doble clic en un resultado para volver a explorarlo.')
        self.history_table = QTableWidget(0, 5)
        self.history_table.setHorizontalHeaderLabels(['Hora','Escenario','Resultado TLS','Código','Coincide con criterio'])
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.history_table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.history_table.setWordWrap(True)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.history_table.setMinimumHeight(260)
        self.history_table.cellDoubleClicked.connect(self.restore_history)
        layout.addWidget(self.history_table, 1)
        self.history_hint = label('0 resultados visibles · Historial de esta sesión.', 'muted')
        layout.addWidget(self.history_hint)
        return widget

    def refresh_history_count(self):
        visible = sum(not self.history_table.isRowHidden(i)
                      for i in range(self.history_table.rowCount()))
        self.history_hint.setText(f'{visible} resultados visibles · {len(self.history)} en esta sesión. Doble clic para recuperar.')

    def add_history(self, payload):
        self.history.append(payload); r = payload['result']
        row = self.history_table.rowCount(); self.history_table.insertRow(row)
        names = {'accepted':'Aceptada','rejected':'Rechazada','error':'Error'}
        values = (payload.get('session_time', '—'), r['name'], names.get(r['status'],r['status']), str(r['verify_code']) if r['verify_code'] is not None else '—', yes_no(r['matches_expected']))
        for i, value in enumerate(values):
            item = QTableWidgetItem(value)
            item.setToolTip(value)
            if i == 2:
                key = {'accepted': 'success', 'rejected': 'danger'}.get(r['status'], 'warning')
                item.setForeground(QBrush(QColor(COLORS[key])))
            elif i == 4:
                item.setForeground(QBrush(QColor(COLORS['success' if r['matches_expected'] else 'warning'])))
            self.history_table.setItem(row, i, item)
        self.history_table.setRowHidden(row, r['id'].startswith('sandbox_') and not self.optional[6])
        self.history_table.resizeRowToContents(row)
        self.refresh_history_count()

    def restore_history(self, row, _column):
        if self.active_view is not None or not 0 <= row < len(self.history):
            return
        payload = self.history[row]
        # Los IDs personalizados no existen en el combo del laboratorio normal.
        is_sandbox = payload['result']['id'].startswith('sandbox_')
        if is_sandbox and not self.optional[6]:
            return
        view = self.sandbox if is_sandbox else self.lab
        view.restore(payload)
        self.update_views(payload)
        self.navigation.setCurrentRow(6 if is_sandbox else 1)
        self.statusBar().showMessage('Mostrando un resultado del historial; no se repite TLS.')

    # -----------------------------------------------------
    # Coordinación del worker y de la presentación
    # -----------------------------------------------------
    def start_experiment(self, scenario, view):
        """Impide pruebas simultáneas, incluso mientras se anima el resultado."""
        if self.active_view is not None:
            return
        self.active_view = view
        self.settings_button.setEnabled(False)
        self.settings_button.setToolTip("Disponible al finalizar la prueba en curso.")
        # El botón activo ya se bloqueó en request_run. Bloqueamos también
        # la otra vista para impedir una segunda conexión durante la prueba.
        self.lab.lock(True)
        self.sandbox.lock(True)
        self.detective.lock(True)
        self.worker = ExperimentWorker(scenario, self)
        self.worker.result_ready.connect(self.on_worker_result)
        self.worker.execution_error.connect(self.on_execution_error)
        self.worker.finished.connect(self.on_worker_finished)
        self.statusBar().showMessage('Ejecutando expediente de investigación' if view is self.detective else f'Ejecutando: {scenario.name}')
        self.worker.start()

    def on_worker_result(self, payload):
        """Entrega resultados reales a la vista que solicitó la prueba."""
        if self.active_view in (self.sandbox, self.detective):
            annotate_sandbox_payload(payload)
        if self.active_view is not None:
            self.active_view.reveal(payload)

    def on_presentation_finished(self, payload):
        if self.active_view is self.detective:
            # Mantener el expediente privado evita que el historial o las
            # pantallas de análisis revelen automáticamente su solución.
            self.statusBar().showMessage("Expediente actualizado")
            self.release_if_ready()
            return
        payload['session_time'] = datetime.now().strftime('%H:%M:%S')
        self.update_views(payload)
        self.add_history(payload)
        r = payload['result']
        self.statusBar().showMessage(f"Finalizado: {r['name']} · {'Coincide con criterio' if r['matches_expected'] else 'Revisar resultado'}")
        self.release_if_ready()

    def on_execution_error(self, message):
        if self.active_view is not None:
            self.active_view.fail(message)
        self.statusBar().showMessage('Error de ejecución del laboratorio.')
        self.release_if_ready()

    def on_worker_finished(self):
        worker = self.worker
        self.worker = None
        if worker is not None:
            worker.deleteLater()
        self.release_if_ready()

    def release_if_ready(self):
        # Liberar las tres vistas solo al terminar el hilo Y la animación.
        if (self.worker is None and self.active_view is not None
                and (self.active_view is self.detective or not self.active_view.timer.isActive())):
            self.active_view = None
            self.lab.lock(False)
            self.sandbox.lock(False)
            self.detective.lock(False)
            self.settings_button.setEnabled(True)
            self.settings_button.setToolTip("Mostrar u ocultar módulos opcionales.")

    def update_views(self, payload):
        # Tanto un experimento nuevo como uno recuperado del historial
        # pasan por este método y actualizan las tres vistas de análisis.
        self.certificates_view.load_payload(payload)
        self.chain_page.load_payload(payload)
        self.handshake_page.load_payload(payload)
        self.analysis_source = payload
        self.refresh_analysis_context()

    def closeEvent(self, event):
        if self.active_view is not None:
            QMessageBox.information(self, 'Experimento en curso', 'Finaliza la prueba antes de cerrar la aplicación.')
            event.ignore()
        else:
            self.handshake_page.pause()
            event.accept()
