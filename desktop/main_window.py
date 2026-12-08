
"""
Ventana principal de TLS PKI Lab.

Este modulo se encarga exclusivamente de la interfaz:
navegacion, visualizacion de datos y control de eventos.

Las operaciones criptograficas pertenecen a core/.
"""

import json

from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QFrame,
    QLabel,
    QPushButton,
    QListWidget,
    QStackedWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QComboBox,
    QPlainTextEdit,
    QProgressBar,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QAbstractItemView,
    QMessageBox
)

from desktop.styles import STYLESHEET, COLORS
from desktop.worker import ExperimentWorker


# =========================================================
# 1. FUNCIONES AUXILIARES PARA COMPONENTES GRAFICOS
# =========================================================

def make_label(text="", style=None):
    """Crea una etiqueta de texto reutilizable."""

    label = QLabel(text)

    # Interpretamos el contenido exclusivamente como texto.
    label.setTextFormat(Qt.TextFormat.PlainText)

    if style:
        label.setObjectName(style)

    label.setWordWrap(True)

    return label


def make_panel():
    """Crea una tarjeta visual con su propio layout."""

    frame = QFrame()
    frame.setObjectName("panel")

    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(10)

    return frame, layout


def make_text_area(placeholder=""):
    """Crea un visor de texto que no puede editarse."""

    area = QPlainTextEdit()
    area.setReadOnly(True)
    area.setPlaceholderText(placeholder)

    return area


def set_status(label, text, color):
    """Actualiza el texto y color de un indicador."""

    label.setText(text)

    label.setStyleSheet(
        f"color: {color};"
    )


def yes_no(value):
    """Convierte valores booleanos en texto legible."""

    return "Sí" if value else "No"


# =========================================================
# 2. CLASE PRINCIPAL
# =========================================================

class MainWindow(QMainWindow):

    def __init__(self, scenarios):

        super().__init__()

        # Guardamos los escenarios preparados al iniciar.
        # No se regeneran certificados en cada prueba.
        self.scenarios = scenarios

        self.worker = None

        # Historial de experimentos de la sesion actual.
        self.history = []

        # Certificados que se muestran en el explorador.
        self.current_certificates = []

        # Ultimo resultado seleccionado.
        self.current_result = None

        # Configuracion general de la ventana.
        self.setWindowTitle("TLS PKI Lab | Desktop Edition")
        self.resize(1280, 800)
        self.setMinimumSize(1000, 680)
        self.setStyleSheet(STYLESHEET)

        self.build_interface()

        self.statusBar().showMessage(
            "Laboratorio local preparado | TLS 1.3"
        )

    # =====================================================
    # 3. ESTRUCTURA Y NAVEGACION
    # =====================================================

    def build_interface(self):
        """Construye la ventana y sus seis paginas."""

        central = QWidget()
        self.setCentralWidget(central)

        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------- BARRA LATERAL ------------------

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(205)

        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(12, 25, 12, 16)

        sidebar_layout.addWidget(
            make_label("TLS / PKI LAB", "brand")
        )

        sidebar_layout.addWidget(
            make_label("DESKTOP EDITION · v0.1", "muted")
        )

        sidebar_layout.addSpacing(25)

        self.navigation = QListWidget()

        self.navigation.addItems([
            "01   Inicio",
            "02   Laboratorio",
            "03   Certificados",
            "04   Cadena PKI",
            "05   Handshake",
            "06   Historial"
        ])

        sidebar_layout.addWidget(self.navigation, 1)

        sidebar_layout.addWidget(
            make_label("ENTORNO LOCAL", "muted")
        )

        sidebar_layout.addWidget(
            make_label("Python · Qt · OpenSSL", "muted")
        )

        root.addWidget(sidebar)

        # ---------------- CONTENIDO PRINCIPAL ------------

        # QStackedWidget permite almacenar varias paginas
        # y mostrar solamente la seleccionada.
        self.pages = QStackedWidget()

        root.addWidget(self.pages, 1)

        self.pages.addWidget(self.build_home_page())
        self.pages.addWidget(self.build_lab_page())
        self.pages.addWidget(self.build_certificates_page())
        self.pages.addWidget(self.build_chain_page())
        self.pages.addWidget(self.build_handshake_page())
        self.pages.addWidget(self.build_history_page())

        # Cada cambio del menu selecciona otra pagina.
        self.navigation.currentRowChanged.connect(
            self.pages.setCurrentIndex
        )

        self.navigation.setCurrentRow(0)

    def make_page(self, title, subtitle):
        """Crea una pagina con encabezado y layout."""

        page = QWidget()

        layout = QVBoxLayout(page)
        layout.setContentsMargins(25, 24, 25, 24)
        layout.setSpacing(16)

        layout.addWidget(make_label(title, "title"))
        layout.addWidget(make_label(subtitle, "muted"))

        return page, layout

    # =====================================================
    # 4. PAGINA DE INICIO
    # =====================================================

    def build_home_page(self):

        page, layout = self.make_page(
            "Laboratorio de confianza digital",
            "Criptografía y Seguridad Informática"
        )

        hero, hero_layout = make_panel()

        hero_layout.addWidget(
            make_label(
                "Explora cómo funciona la autenticación TLS.",
                "sectionTitle"
            )
        )

        hero_layout.addWidget(
            make_label(
                "Construye confianza, inspecciona certificados "
                "y descubre por qué una conexión segura puede "
                "ser rechazada."
            )
        )

        start_button = QPushButton("Entrar al laboratorio")

        start_button.clicked.connect(
            lambda: self.navigation.setCurrentRow(1)
        )

        hero_layout.addWidget(start_button)

        layout.addWidget(hero)

        # Tarjetas con informacion general del proyecto.
        grid = QGridLayout()

        cards = [
            ("05", "Escenarios experimentales"),
            ("03", "Niveles de certificación"),
            ("1.3", "Versión del protocolo TLS"),
            ("LOCAL", "Entorno de ejecución")
        ]

        for index, (value, title) in enumerate(cards):

            card, card_layout = make_panel()

            metric = make_label(value, "metric")

            metric.setStyleSheet(
                f"color: {COLORS['primary']};"
            )

            card_layout.addWidget(metric)
            card_layout.addWidget(make_label(title, "muted"))

            grid.addWidget(card, index // 2, index % 2)

        layout.addLayout(grid)

        info, info_layout = make_panel()

        info_layout.addWidget(
            make_label("Objetivo del proyecto", "sectionTitle")
        )

        info_layout.addWidget(make_label(
            "Demostrar que una firma digital correcta no es "
            "suficiente para aceptar un certificado. El cliente "
            "también debe comprobar la vigencia, la identidad "
            "y la ruta hacia una autoridad de confianza."
        ))

        layout.addWidget(info)
        layout.addStretch()

        return page

    # =====================================================
    # 5. PAGINA DEL LABORATORIO
    # =====================================================

    def build_lab_page(self):

        page, layout = self.make_page(
            "Laboratorio TLS",
            "Ejecuta conexiones reales y analiza su validación."
        )

        config, config_layout = make_panel()

        config_layout.addWidget(
            make_label("Seleccionar escenario", "sectionTitle")
        )

        self.scenario_combo = QComboBox()

        for scenario in self.scenarios:

            self.scenario_combo.addItem(
                scenario.name,
                scenario.id
            )

        config_layout.addWidget(self.scenario_combo)

        self.scenario_description = make_label("", "muted")

        config_layout.addWidget(self.scenario_description)

        self.run_button = QPushButton("Ejecutar experimento")
        self.run_button.clicked.connect(self.start_experiment)

        config_layout.addWidget(self.run_button)

        # Barra indeterminada: indica actividad, no un
        # porcentaje ficticio del handshake.
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.hide()

        config_layout.addWidget(self.progress)

        layout.addWidget(config)

        # Indicadores principales del resultado.
        metrics_layout = QHBoxLayout()

        self.metrics = {}

        for key, title in [
            ("tcp", "Conexión TCP"),
            ("tls", "Handshake TLS"),
            ("result", "Validación")
        ]:

            card, card_layout = make_panel()

            card_layout.addWidget(
                make_label(title, "muted")
            )

            value = make_label("Pendiente", "metric")

            card_layout.addWidget(value)
            metrics_layout.addWidget(card, 1)

            self.metrics[key] = value

        layout.addLayout(metrics_layout)

        result_panel, result_layout = make_panel()

        self.result_title = make_label(
            "Esperando experimento",
            "sectionTitle"
        )

        result_layout.addWidget(self.result_title)

        self.result_details = make_label(
            "Selecciona un escenario y pulsa Ejecutar."
        )

        result_layout.addWidget(self.result_details)

        layout.addWidget(result_panel)

        self.lab_log = make_text_area(
            "Aquí aparecerán los resultados reales de TLS."
        )

        layout.addWidget(self.lab_log, 1)

        self.scenario_combo.currentIndexChanged.connect(
            self.update_scenario_description
        )

        self.update_scenario_description()

        return page

    def update_scenario_description(self, index=0):
        """Actualiza la descripcion del escenario elegido."""

        index = self.scenario_combo.currentIndex()

        if index < 0:
            return

        scenario = self.scenarios[index]

        self.scenario_description.setText(
            f"{scenario.description}\n"
            f"Identidad esperada: {scenario.hostname}\n"
            f"Certificado: {scenario.cert_file.name}\n"
            f"CA confiable: {scenario.ca_file.name}"
        )

    # =====================================================
    # 6. PAGINA DE CERTIFICADOS
    # =====================================================

    def build_certificates_page(self):

        page, layout = self.make_page(
            "Explorador de certificados",
            "Inspecciona las propiedades reales de X.509."
        )

        self.cert_combo = QComboBox()

        layout.addWidget(self.cert_combo)

        self.cert_heading = make_label(
            "Ejecuta un experimento para comenzar.",
            "sectionTitle"
        )

        layout.addWidget(self.cert_heading)

        self.cert_summary = make_label("", "muted")

        layout.addWidget(self.cert_summary)

        self.cert_view = make_text_area(
            "Clave pública, firma, huella, extensiones y PEM."
        )

        layout.addWidget(self.cert_view, 1)

        self.cert_combo.currentIndexChanged.connect(
            self.show_certificate
        )

        return page

    def show_certificate(self, index):
        """Muestra los datos del certificado seleccionado."""

        if not 0 <= index < len(self.current_certificates):
            return

        certificate = self.current_certificates[index]

        validity = certificate["validity"]
        public_key = certificate["public_key"]

        self.cert_heading.setText(
            certificate["common_name"]
        )

        self.cert_summary.setText(
            f"Emisor: {certificate['issuer']}\n"
            f"Clave pública: {public_key['algorithm']} "
            f"{public_key.get('key_size', '')} bits\n"
            f"Vigencia: {validity['status']}\n"
            f"Desde: {validity['not_before']}\n"
            f"Hasta: {validity['not_after']}"
        )

        # El JSON permite explorar todos los campos,
        # incluidos los valores largos como n y la firma.
        self.cert_view.setPlainText(
            json.dumps(
                certificate,
                indent=4,
                ensure_ascii=False
            )
        )

    # =====================================================
    # 7. PAGINA DE CADENA DE CONFIANZA
    # =====================================================

    def build_chain_page(self):

        page, layout = self.make_page(
            "Cadena de confianza",
            "Examina los certificados presentados y sus firmas."
        )

        chain_layout = QHBoxLayout()

        self.chain_nodes = []

        # Reservamos tres tarjetas para la PKI del proyecto.
        for index, title in enumerate([
            "Certificado servidor",
            "Autoridad intermedia",
            "Autoridad raíz"
        ]):

            panel, panel_layout = make_panel()

            panel_layout.addWidget(
                make_label(title, "muted")
            )

            node = make_label("Sin analizar")

            panel_layout.addWidget(node)
            self.chain_nodes.append(node)

            chain_layout.addWidget(panel, 1)

            if index < 2:

                arrow = make_label("→", "sectionTitle")
                chain_layout.addWidget(arrow)

        layout.addLayout(chain_layout)

        anchor_panel, anchor_layout = make_panel()

        anchor_layout.addWidget(
            make_label("Ancla de confianza del cliente", "sectionTitle")
        )

        self.anchor_label = make_label("Sin analizar")

        anchor_layout.addWidget(self.anchor_label)

        layout.addWidget(anchor_panel)

        self.chain_details = make_text_area(
            "Aquí se mostrarán las verificaciones de firma."
        )

        layout.addWidget(self.chain_details, 1)

        return page

    def update_chain(self, analysis):
        """Representa los resultados del analizador PKI."""

        chain = analysis["chain_analysis"]
        certificates = chain["certificates"]

        # El orden de nuestros archivos es:
        # servidor -> intermedia -> raiz.
        for index, node in enumerate(self.chain_nodes):

            if index >= len(certificates):

                set_status(
                    node,
                    "No presentado",
                    COLORS["warning"]
                )

                continue

            cert = certificates[index]

            valid = cert["validity"]["is_valid"]

            text = (
                f"{cert['common_name']}\n"
                f"{'Vigente' if valid else 'No vigente'}"
            )

            set_status(
                node,
                text,
                COLORS["success"] if valid else COLORS["danger"]
            )

        trusted = chain["trusted_ca"]["common_name"]

        self.anchor_label.setText(
            f"{trusted}\n"
            f"Ruta alcanza el ancla: "
            f"{yes_no(chain['reaches_trust_anchor'])}"
        )

        lines = [
            "DIAGNÓSTICO DE LA CADENA",
            "",
            f"Certificados presentados: "
            f"{chain['certificate_count']}",
            "",
            "VERIFICACIÓN INDIVIDUAL DE FIRMAS",
            ""
        ]

        for link in chain["signature_links"]:

            status = (
                "CORRECTA" if link["verified"] else "INCORRECTA"
            )

            lines.append(
                f"{link['certificate']}"
                f" -> {link['issuer_candidate']}"
            )

            lines.append(f"Firma: {status}")
            lines.append("")

        if not chain["signature_links"]:

            lines.append(
                "No hay relaciones de firma disponibles "
                "para comprobar."
            )

        lines.extend([
            "",
            f"Ruta examinada alcanza el ancla: "
            f"{yes_no(chain['reaches_trust_anchor'])}",
            "",
            "Este análisis examina los archivos configurados.",
            "No sustituye la validación TLS de OpenSSL."
        ])

        self.chain_details.setPlainText(
            "\n".join(lines)
        )

    # =====================================================
    # 8. PAGINA DEL HANDSHAKE
    # =====================================================

    def build_handshake_page(self):

        page, layout = self.make_page(
            "Análisis del handshake",
            "Diferencia la teoría del protocolo "
            "de los resultados observados."
        )

        theory, theory_layout = make_panel()

        theory_layout.addWidget(
            make_label("TLS 1.3 · Flujo teórico", "sectionTitle")
        )

        theory_layout.addWidget(make_label(
            "CLIENTE                              SERVIDOR\n\n"
            "ClientHello                         →\n"
            "                         ← ServerHello\n"
            "                         ← EncryptedExtensions\n"
            "                         ← Certificate\n"
            "                         ← CertificateVerify\n"
            "                         ← Finished\n"
            "Finished                            →\n\n"
            "           Datos de aplicación"
        ))

        theory_layout.addWidget(make_label(
            "Representación simplificada. "
            "No es una captura de paquetes.",
            "muted"
        ))

        layout.addWidget(theory)

        self.handshake_view = make_text_area(
            "Los eventos observados aparecerán aquí."
        )

        layout.addWidget(self.handshake_view, 1)

        return page

    def update_handshake(self, result):
        """Muestra exclusivamente los eventos observados."""

        lines = [
            "EVENTOS OBSERVADOS POR EL PROGRAMA",
            "",
            f"TCP establecido: "
            f"{yes_no(result['tcp_connected'])}",
            "",
            f"Handshake TLS completado: "
            f"{yes_no(result['handshake_completed'])}"
        ]

        if result["handshake_completed"]:

            lines.extend([
                f"Versión: {result['tls_version']}",
                f"Cipher suite: {result['cipher_suite']}"
            ])

        if result["status"] == "rejected":

            lines.extend([
                "",
                "VALIDACIÓN RECHAZADA POR OPENSSL",
                f"Código: {result['verify_code']}",
                f"Mensaje: {result['verify_message']}"
            ])

        lines.extend([
            "",
            f"Intercambio de aplicación exitoso: "
            f"{yes_no(result['success'])}"
        ])

        if result["server_error"]:

            lines.extend([
                "",
                "MENSAJE DEL SERVIDOR",
                str(result["server_error"])
            ])

        self.handshake_view.setPlainText(
            "\n".join(lines)
        )

    # =====================================================
    # 9. PAGINA DEL HISTORIAL
    # =====================================================

    def build_history_page(self):

        page, layout = self.make_page(
            "Historial de experimentos",
            "Consulta los resultados obtenidos durante la sesión."
        )

        self.history_table = QTableWidget(0, 5)

        self.history_table.setHorizontalHeaderLabels([
            "Hora",
            "Escenario",
            "Resultado TLS",
            "Código",
            "Coincide con teoría"
        ])

        self.history_table.setAlternatingRowColors(True)

        self.history_table.setEditTriggers(
            QAbstractItemView.EditTrigger.NoEditTriggers
        )

        self.history_table.setSelectionBehavior(
            QAbstractItemView.SelectionBehavior.SelectRows
        )

        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )

        self.history_table.cellDoubleClicked.connect(
            self.restore_history
        )

        layout.addWidget(make_label(
            "Haz doble clic sobre una fila para volver "
            "a explorar sus resultados.",
            "muted"
        ))

        layout.addWidget(self.history_table, 1)

        return page

    def add_to_history(self, payload):
        """Guarda una copia de los resultados de la prueba."""

        self.history.append(payload)

        result = payload["result"]

        row = self.history_table.rowCount()

        self.history_table.insertRow(row)

        status_names = {
            "accepted": "Aceptada",
            "rejected": "Rechazada",
            "error": "Error"
        }

        values = [
            datetime.now().strftime("%H:%M:%S"),
            result["name"],
            status_names.get(result["status"], result["status"]),
            str(result["verify_code"])
            if result["verify_code"] is not None else "—",
            yes_no(result["matches_expected"])
        ]

        for column, value in enumerate(values):

            item = QTableWidgetItem(value)

            self.history_table.setItem(
                row,
                column,
                item
            )

    def restore_history(self, row, column):
        """Recupera resultados anteriores sin repetir TLS."""

        # No cambiamos el resultado seleccionado mientras
        # existe una prueba en ejecucion.
        if self.worker is not None:
            return

        payload = self.history[row]

        self.display_result(payload)

        index = self.scenario_combo.findData(
            payload["result"]["id"]
        )

        if index >= 0:
            self.scenario_combo.setCurrentIndex(index)

        self.navigation.setCurrentRow(1)

        self.statusBar().showMessage(
            "Mostrando un resultado del historial."
        )

    # =====================================================
    # 10. CONTROL DEL EXPERIMENTO
    # =====================================================

    def start_experiment(self):
        """Inicia la prueba sin bloquear la interfaz."""

        if self.worker is not None:
            return

        index = self.scenario_combo.currentIndex()
        scenario = self.scenarios[index]

        # Impedimos ejecutar dos experimentos simultaneos.
        self.run_button.setEnabled(False)
        self.scenario_combo.setEnabled(False)

        self.progress.show()

        self.result_title.setText(
            "Ejecutando conexión TLS..."
        )

        self.result_title.setStyleSheet("")

        self.result_details.setText(
            "Esperando los resultados reales del servidor."
        )

        self.lab_log.clear()

        for label in self.metrics.values():

            set_status(
                label,
                "En proceso",
                COLORS["primary"]
            )

        # Creamos el hilo que ejecutara el nucleo.
        self.worker = ExperimentWorker(scenario, self)

        # Conectamos las señales con las funciones que
        # actualizan la interfaz en el hilo principal.
        self.worker.result_ready.connect(
            self.on_experiment_result
        )

        self.worker.execution_error.connect(
            self.on_execution_error
        )

        self.worker.finished.connect(
            self.on_worker_finished
        )

        self.statusBar().showMessage(
            f"Ejecutando: {scenario.name}"
        )

        self.worker.start()

    def on_experiment_result(self, payload):
        """Recibe y registra el resultado del hilo."""

        self.display_result(payload)
        self.add_to_history(payload)

        self.statusBar().showMessage(
            "Experimento finalizado correctamente."
        )

    def on_execution_error(self, error):
        """Muestra un error de funcionamiento del programa."""

        set_status(
            self.result_title,
            "Error de ejecución",
            COLORS["danger"]
        )

        for label in self.metrics.values():

            set_status(
                label,
                "Sin resultado",
                COLORS["muted"]
            )

        self.result_details.setText(
            "No se pudo completar el experimento."
        )

        self.lab_log.setPlainText(error)

        self.statusBar().showMessage(
            "Error al ejecutar el laboratorio."
        )

        QMessageBox.warning(
            self,
            "Error de ejecución",
            error
        )

    def on_worker_finished(self):
        """Libera el hilo y vuelve a habilitar los controles."""

        self.progress.hide()

        self.run_button.setEnabled(True)
        self.scenario_combo.setEnabled(True)

        worker = self.worker
        self.worker = None

        if worker is not None:
            worker.deleteLater()

    # =====================================================
    # 11. DISTRIBUIR LOS RESULTADOS ENTRE LAS PAGINAS
    # =====================================================

    def display_result(self, payload):
        """Actualiza toda la interfaz con datos reales."""

        result = payload["result"]
        analysis = payload["analysis"]

        self.current_result = payload

        # ---------- Indicadores del laboratorio ----------

        set_status(
            self.metrics["tcp"],
            "Conectado" if result["tcp_connected"] else "Fallido",
            COLORS["success"]
            if result["tcp_connected"] else COLORS["danger"]
        )

        set_status(
            self.metrics["tls"],
            "Completado"
            if result["handshake_completed"] else "No completado",
            COLORS["success"]
            if result["handshake_completed"] else COLORS["danger"]
        )

        if result["status"] == "accepted":

            title = "Conexión aceptada"
            metric = "Aceptada"
            color = COLORS["success"]

        elif result["status"] == "rejected":

            title = (
                f"Error de validación {result['verify_code']}"
            )

            metric = "Rechazada"
            color = COLORS["danger"]

        else:

            title = "Error de ejecución"
            metric = "Error"
            color = COLORS["warning"]

        set_status(self.metrics["result"], metric, color)
        set_status(self.result_title, title, color)

        message = (
            result["verify_message"]
            or result["client_error"]
            or "Intercambio de datos completado."
        )

        self.result_details.setText(
            f"Escenario: {result['name']}\n"
            f"{message}\n"
            f"Coincide con la teoría: "
            f"{yes_no(result['matches_expected'])}"
        )

        # Mostramos el diccionario experimental completo.
        self.lab_log.setPlainText(
            json.dumps(
                result,
                indent=4,
                ensure_ascii=False
            )
        )

        # ---------- Explorador de certificados ------------

        chain = analysis["chain_analysis"]

        self.current_certificates = list(
            chain["certificates"]
        )

        # El certificado de confianza es una fuente
        # diferente de los certificados presentados.
        self.current_certificates.append(
            chain["trusted_ca"]
        )

        self.cert_combo.blockSignals(True)
        self.cert_combo.clear()

        for cert in chain["certificates"]:

            self.cert_combo.addItem(
                f"Presentado: {cert['common_name']}"
            )

        self.cert_combo.addItem(
            f"Ancla: {chain['trusted_ca']['common_name']}"
        )

        self.cert_combo.setCurrentIndex(0)
        self.cert_combo.blockSignals(False)

        self.show_certificate(0)

        # ---------- Cadena y handshake --------------------

        self.update_chain(analysis)
        self.update_handshake(result)

    # =====================================================
    # 12. CIERRE SEGURO DE LA APLICACION
    # =====================================================

    def closeEvent(self, event):
        """Evita cerrar Qt mientras existe un hilo activo."""

        if self.worker is not None:

            QMessageBox.information(
                self,
                "Experimento en ejecución",
                "Espera a que termine la prueba antes de cerrar."
            )

            event.ignore()

        else:

            event.accept()
