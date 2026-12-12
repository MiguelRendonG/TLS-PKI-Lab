"""Laboratorio visual: presenta resultados reales sin alterar TLS.

QTimer controla únicamente la revelación visual. El worker sigue ejecutando
el experimento y el análisis en un hilo independiente, como en la v0.1.
"""
import json
from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (QComboBox, QPushButton, QCheckBox, QHBoxLayout,
                               QProgressBar, QWidget, QVBoxLayout)
from desktop.widgets.common import label, panel, status, text_area
from desktop.widgets.topology import ConnectionBoard

# Explicaciones educativas indexadas por el código OBSERVADO de OpenSSL.
EXPLANATIONS = {
    10: 'La fecha actual supera la fecha de expiración de un certificado de la ruta.',
    62: 'La identidad solicitada por el cliente no coincide con el certificado.',
    20: 'No fue posible localizar un emisor necesario para construir la ruta de certificación.',
    19: 'La ruta contiene una raíz autofirmada que no está reconocida como confiable.',
}


def diagnostic_rows(analysis):
    """Comprobaciones independientes de los archivos, NO trazas de OpenSSL.

    Se evita afirmar que una raíz es confiable si falta información para
    construir la ruta. La raíz no necesita ser enviada en TLS normal.
    """
    chain = analysis['chain_analysis']
    certs = chain['certificates']
    dates_ok = all(c['validity']['is_valid'] for c in certs)
    dates_ok = dates_ok and chain['trusted_ca']['validity']['is_valid']
    hostname_ok = analysis['hostname_analysis']['matches']
    # Nuestra PKI tiene una intermedia; la raíz puede venir del cliente.
    issuer_present = len(certs) >= 2 and certs[1]['is_ca']
    first_link = bool(chain['signature_links']) and chain['signature_links'][0]['verified']
    # Si la intermedia está disponible, las firmas examinadas deben coincidir.
    path_ok = issuer_present and first_link and chain['all_examined_links_verified']
    if chain['reaches_trust_anchor']:
        trust = True
    elif certs[-1]['self_signed'] and path_ok:
        trust = False
    else:
        trust = None  # No podemos concluirlo con la ruta incompleta.
    return [('Vigencia temporal', dates_ok), ('Identidad DNS', hostname_ok),
            ('Intermedia y firmas examinadas', path_ok), ('Ruta hacia CA confiable', trust)]


class LabView(QWidget):
    run_requested = Signal(object)
    presentation_finished = Signal(object)
    # Cuatro diagnósticos + TCP + TLS + resultado final: 7 pasos.
    REVEAL_MS = 350

    def __init__(self, scenarios, parent=None):
        super().__init__(parent)
        self.scenarios = scenarios
        self.seen = set()  # Solo animamos la primera prueba de cada ID en la sesión.
        self.payload = None
        self.stage = 0
        self.busy = False
        self.timer = QTimer(self)
        self.timer.setInterval(self.REVEAL_MS)
        self.timer.timeout.connect(self.advance)
        self.build()
        self.describe()

    def build(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(label('WORKSPACE / VALIDATION', 'eyebrow'))
        layout.addWidget(label('Laboratorio TLS', 'title'))
        layout.addWidget(label('Conexiones reales · Diagnóstico independiente de certificados', 'muted'))
        config, cl = panel()
        cl.addWidget(label('01 / CONFIGURACIÓN DEL EXPERIMENTO', 'eyebrow'))
        self.combo = QComboBox()
        for s in self.scenarios:
            self.combo.addItem(s.name, s.id)
        self.combo.currentIndexChanged.connect(self.selection_changed)
        cl.addWidget(self.combo)
        self.description = label('', 'muted')
        cl.addWidget(self.description)
        self.board = ConnectionBoard()
        cl.addWidget(self.board)
        actions = QHBoxLayout()
        self.run_button = QPushButton('▶  Ejecutar experimento')
        self.run_button.clicked.connect(self.request_run)
        actions.addWidget(self.run_button, 1)
        self.animate = QCheckBox('Animar primeras pruebas')
        self.animate.setChecked(True)
        actions.addWidget(self.animate)
        cl.addLayout(actions)
        self.progress = QProgressBar()
        self.progress.setTextVisible(False)
        self.progress.hide()
        cl.addWidget(self.progress)
        # Saltar únicamente la presentación; nunca interrumpir TLS.
        self.skip_button = QPushButton('Mostrar resultado completo')
        self.skip_button.setObjectName('secondary')
        self.skip_button.setToolTip('Omite la animación después de finalizar la conexión real.')
        self.skip_button.clicked.connect(self.skip_presentation)
        self.skip_button.hide()
        cl.addWidget(self.skip_button)
        layout.addWidget(config)

        metrics = QHBoxLayout()
        self.metrics = []
        for title in ('TCP / TRANSPORTE', 'TLS / HANDSHAKE', 'VALIDACIÓN'):
            card, box = panel()
            box.addWidget(label(title, 'eyebrow'))
            value = label('Pendiente', 'metric')
            box.addWidget(value)
            self.metrics.append(value)
            metrics.addWidget(card, 1)
        layout.addLayout(metrics)

        diag, dl = panel()
        dl.addWidget(label('02 / DIAGNÓSTICO INDEPENDIENTE', 'eyebrow'))
        self.checks = []
        for name in ('Vigencia temporal', 'Identidad DNS', 'Intermedia y firmas examinadas', 'Ruta hacia CA confiable'):
            row = QHBoxLayout()
            row.addWidget(label(name), 1)
            value = label('—')
            row.addWidget(value)
            self.checks.append(value)
            dl.addLayout(row)
        dl.addWidget(label('Análisis de archivos configurados; no representa el orden interno de OpenSSL.', 'muted'))
        layout.addWidget(diag)

        result, rl = panel()
        rl.addWidget(label('03 / RESULTADO OBSERVADO', 'eyebrow'))
        self.result_title = label('Esperando experimento', 'sectionTitle')
        self.result_details = label('Selecciona un escenario para comenzar.', 'muted')
        rl.addWidget(self.result_title)
        rl.addWidget(self.result_details)
        layout.addWidget(result)

        self.log_toggle = QPushButton('>_  Mostrar registro técnico')
        self.log_toggle.setObjectName('secondary')
        self.log_toggle.setCheckable(True)
        self.log_toggle.toggled.connect(self.toggle_log)
        layout.addWidget(self.log_toggle)
        self.log = text_area('El resultado real aparecerá aquí.')
        self.log.setMinimumHeight(160)
        self.log.hide()
        layout.addWidget(self.log)
        layout.addStretch()

    def toggle_log(self, checked):
        self.log.setVisible(checked)
        self.log_toggle.setText('>_  Ocultar registro técnico' if checked else '>_  Mostrar registro técnico')

    def describe(self):
        index = self.combo.currentIndex()
        if index >= 0:
            s = self.scenarios[index]
            self.description.setText(f'{s.description}\nIdentidad: {s.hostname}   |   Cadena: {s.cert_file.name}   |   CA: {s.ca_file.name}')

    def selection_changed(self, _index):
        self.describe()
        # No dejar resultados de un escenario anterior junto a otra selección.
        if not self.busy:
            self.reset()

    def reset(self):
        self.payload = None
        self.stage = 0
        self.skip_button.hide()
        self.board.show_stage()
        for widget in self.metrics:
            status(widget, 'Pendiente')
        for widget in self.checks:
            status(widget, '—')
        status(self.result_title, 'Esperando experimento', 'text')
        self.result_details.setText('Selecciona un escenario para comenzar.')
        self.log.clear()

    def lock(self, busy):
        self.busy = busy
        self.combo.setEnabled(not busy)
        self.run_button.setEnabled(not busy)
        self.animate.setEnabled(not busy)
        if not busy:
            self.progress.hide()

    def request_run(self):
        if self.busy or self.combo.currentIndex() < 0:
            return
        self.reset()
        self.lock(True)
        self.progress.setRange(0, 0)  # Espera real, duración desconocida.
        self.progress.show()
        self.board.show_stage(running=True)
        status(self.result_title, 'Ejecutando conexión real…', 'primary')
        self.result_details.setText('El hilo de trabajo está realizando TLS y analizando los certificados.')
        self.run_requested.emit(self.scenarios[self.combo.currentIndex()])

    def reveal(self, payload):
        """Se invoca SOLO después de recibir el resultado real del worker."""
        self.payload = payload
        self.stage = 0
        self.board.show_stage()
        result = payload['result']
        if self.animate.isChecked() and result['id'] not in self.seen:
            self.progress.setRange(0, 7)
            self.progress.setValue(0)
            status(self.result_title, 'Presentando resultados…', 'primary')
            self.result_details.setText('La prueba real terminó. Se muestran sus resultados por etapas.')
            self.skip_button.show()
            self.timer.start()
        else:
            self.stage = 7
            self.render()
            self.finish()

    def skip_presentation(self):
        """Solo es posible cuando ya existe un resultado real para mostrar."""
        if self.payload is None or not self.timer.isActive():
            return
        self.timer.stop()
        self.stage = 7
        self.render()
        self.finish()

    def advance(self):
        self.stage += 1
        self.progress.setValue(self.stage)
        self.render()
        if self.stage >= 7:
            self.finish()

    def render(self):
        r = self.payload['result']
        a = self.payload['analysis']
        self.board.show_stage(r, self.stage)
        if self.stage >= 1:
            status(self.metrics[0], 'Conectado' if r['tcp_connected'] else 'Fallido', 'success' if r['tcp_connected'] else 'danger')
        if self.stage >= 2:
            status(self.metrics[1], 'Completado' if r['handshake_completed'] else 'No completado', 'success' if r['handshake_completed'] else 'danger')
        for i, (_, value) in enumerate(diagnostic_rows(a)):
            if self.stage >= i + 3:
                status(self.checks[i], 'PASS' if value is True else 'FAIL' if value is False else 'NO CONCLUYENTE', 'success' if value is True else 'danger' if value is False else 'warning')
        if self.stage < 7:
            return
        if r['status'] == 'accepted':
            title, metric, color = 'Conexión aceptada', 'Aceptada', 'success'
            reason = 'El cliente completó TLS y el intercambio de datos.'
        elif r['status'] == 'rejected':
            title, metric, color = f"Error {r['verify_code']} · Validación rechazada", 'Rechazada', 'danger'
            reason = EXPLANATIONS.get(r['verify_code'], 'OpenSSL rechazó el certificado; consulta el mensaje real.')
        else:
            title, metric, color = 'Error de ejecución', 'Error', 'warning'
            reason = 'No se debe confundir un fallo de ejecución con un rechazo de certificado.'
        status(self.metrics[2], metric, color)
        status(self.result_title, title, color)
        self.result_details.setText(f"{r['name']}\n{r['verify_message'] or r['client_error'] or reason}\n{reason if r['verify_message'] or r['client_error'] else ''}\nCoincide con el criterio experimental: {'Sí' if r['matches_expected'] else 'No'}")
        # Registro real del resultado; no inventamos mensajes del handshake.
        self.log.setPlainText(json.dumps(r, indent=2, ensure_ascii=False))

    def finish(self):
        self.timer.stop()
        self.skip_button.hide()
        self.seen.add(self.payload['result']['id'])
        self.progress.hide()
        self.presentation_finished.emit(self.payload)

    def fail(self, message):
        self.timer.stop()
        self.reset()
        self.progress.hide()
        status(self.result_title, 'Error de ejecución', 'danger')
        self.result_details.setText(message)
        self.log.setPlainText(message)

    def restore(self, payload):
        """El historial no vuelve a ejecutar TLS ni inicia animaciones."""
        self.combo.blockSignals(True)
        self.combo.setCurrentIndex(self.combo.findData(payload['result']['id']))
        self.combo.blockSignals(False)
        self.describe()
        self.reset()
        self.payload = payload
        self.stage = 7
        self.render()
