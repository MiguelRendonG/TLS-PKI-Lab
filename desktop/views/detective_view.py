"""Modo detective: investiga evidencia real sin revelar la respuesta antes de tiempo."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QComboBox, QPushButton, QCheckBox, QTabWidget, QProgressBar)
from desktop.widgets.common import label, panel, status, text_area
from core.sandbox import build_sandbox_scenarios, fault_names, FAULTS
from core.detective import choose_case, evidence, grade


class DetectiveView(QWidget):
    run_requested = Signal(object)
    presentation_finished = Signal(object)

    def __init__(self, scenarios, parent=None):
        super().__init__(parent)
        self.scenarios = build_sandbox_scenarios(scenarios)
        self.busy = False
        self.mask = None
        self.payload = None
        self.attempts = 0
        self.resolved = False
        self.correcting = False
        self.corrected = False
        self.case_number = 0
        self.solved_count = 0
        self.build()
        self.refresh_controls()

    def build(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(24,20,24,20)
        root.setSpacing(12)
        root.addWidget(label('WORKSPACE / CASE FILE', 'eyebrow'))
        root.addWidget(label('TLS Detective', 'title'))
        root.addWidget(label('Investiga una conexión rechazada. Examina las evidencias, formula una hipótesis y comprueba la reparación.', 'muted'))
        case, cl = panel()
        self.heading = label('Sin expediente activo', 'sectionTitle')
        cl.addWidget(self.heading)
        self.counter = label('EXPEDIENTES RESUELTOS: 0', 'eyebrow')
        cl.addWidget(self.counter)
        row = QHBoxLayout()
        self.level = QComboBox()
        for name, key in [('Básico · 1 fallo','basic'), ('Avanzado · 2 fallos','advanced'), ('Experto · 3–4 fallos','expert')]:
            self.level.addItem(name, key)
        row.addWidget(self.level, 1)
        self.new_button = QPushButton('Abrir nuevo expediente')
        self.new_button.clicked.connect(self.new_case)
        row.addWidget(self.new_button)
        cl.addLayout(row)
        self.progress = QProgressBar(); self.progress.setRange(0,0); self.progress.hide()
        cl.addWidget(self.progress)
        self.case_status = label('Selecciona una dificultad para comenzar.', 'muted')
        cl.addWidget(self.case_status)
        root.addWidget(case)

        ep, el = panel()
        el.addWidget(label('01 / EVIDENCIAS DEL EXPEDIENTE', 'eyebrow'))
        el.addWidget(label('Los datos provienen de los archivos X.509 y la conexión real; no son una captura de paquetes.', 'muted'))
        self.tabs = QTabWidget()
        self.areas = {}
        for name in ('Conexión','Certificado','Identidad','Cadena','Confianza'):
            area = text_area('Abre un expediente para consultar sus evidencias.')
            area.setMinimumHeight(205)
            self.tabs.addTab(area,name)
            self.areas[name] = area
        el.addWidget(self.tabs)
        root.addWidget(ep)

        hp, hl = panel()
        hl.addWidget(label('02 / FORMULA TU HIPÓTESIS', 'eyebrow'))
        hl.addWidget(label('Selecciona todas las condiciones incorrectas que hayas identificado.', 'muted'))
        grid = QGridLayout(); self.guesses = []
        for i,(bit,name) in enumerate(FAULTS):
            check = QCheckBox(name); self.guesses.append(check)
            grid.addWidget(check,i//2,i%2)
        hl.addLayout(grid)
        actions = QHBoxLayout()
        self.submit = QPushButton('Comprobar hipótesis'); self.submit.clicked.connect(self.check_guess)
        self.hint = QPushButton('Pista'); self.hint.setObjectName('secondary'); self.hint.clicked.connect(self.show_hint)
        self.reveal_button = QPushButton('Revelar solución'); self.reveal_button.setObjectName('secondary'); self.reveal_button.clicked.connect(self.reveal_solution)
        for button in (self.submit,self.hint,self.reveal_button): actions.addWidget(button)
        hl.addLayout(actions)
        self.feedback = label('Todavía no hay una hipótesis.', 'muted'); hl.addWidget(self.feedback)
        root.addWidget(hp)

        rp, rl = panel()
        rl.addWidget(label('03 / RESULTADO Y REPARACIÓN', 'eyebrow'))
        self.solution = label('El código de OpenSSL permanece oculto hasta resolver el caso.', 'muted')
        rl.addWidget(self.solution)
        self.repair = QPushButton('Aplicar correcciones y volver a probar TLS')
        self.repair.clicked.connect(self.repair_case); rl.addWidget(self.repair)
        self.repair_result = label('', 'muted'); rl.addWidget(self.repair_result)
        root.addWidget(rp)
        root.addStretch()
        # Estilo local para las pestañas, manteniendo Sentinel Graphite.
        self.tabs.setStyleSheet('QTabWidget::pane { border: 1px solid #304B49; } QTabBar::tab { background: #152021; color: #A0B6B2; padding: 8px 12px; } QTabBar::tab:selected { background: #284640; color: #EBF3F1; }')

    def refresh_controls(self):
        ready = not self.busy and self.payload is not None and not self.resolved
        self.level.setEnabled(not self.busy); self.new_button.setEnabled(not self.busy)
        for check in self.guesses: check.setEnabled(ready)
        for button in (self.submit,self.hint,self.reveal_button): button.setEnabled(ready)
        self.repair.setEnabled(not self.busy and self.resolved and not self.corrected)

    def lock(self,busy):
        self.busy = busy
        self.refresh_controls()
        if not busy: self.progress.hide()

    def new_case(self):
        if self.busy: return
        self.mask = choose_case(self.level.currentData(),self.mask)
        self.case_number += 1; self.attempts = 0
        self.resolved = self.correcting = self.corrected = False
        self.payload = None
        self.heading.setText(f'EXPEDIENTE {self.case_number:03d} / Investigación TLS')
        for check in self.guesses: check.setChecked(False)
        for area in self.areas.values(): area.clear()
        self.tabs.setCurrentIndex(0)
        self.feedback.setText('Examina las evidencias antes de responder.')
        self.solution.setText('El código de OpenSSL está reservado.')
        self.repair_result.clear()
        status(self.case_status,'Ejecutando una conexión TLS real…','primary')
        self.lock(True); self.progress.show()
        self.run_requested.emit(self.scenarios[self.mask])

    def reveal(self,payload):
        """Recibe el worker compartido. No publica pistas en otras páginas."""
        r = payload['result']
        self.progress.hide()
        if self.correcting:
            self.correcting = False
            self.corrected = r['status'] == 'accepted' and r['success']
            status(self.repair_result,
                   'Reparación confirmada: handshake y datos de aplicación exitosos.' if self.corrected else
                   f"La reparación no fue confirmada: {r['verify_message'] or r['client_error'] or r['status']}",
                   'success' if self.corrected else 'danger')
        elif r['status'] != 'rejected' or r['verify_code'] is None:
            status(self.case_status,'Caso no disponible: no se obtuvo el rechazo X.509 esperado. Abre otro expediente.','warning')
        else:
            self.payload = payload
            self.heading.setText(f'EXPEDIENTE {self.case_number:03d} / Conexión rechazada')
            for name, text in evidence(payload).items(): self.areas[name].setPlainText(text)
            status(self.case_status,'Evidencias disponibles · Código reservado','success')
        # La ventana principal libera el worker, pero no envía este resultado
        # al historial general ni a otras vistas: evitar revelar el misterio.
        self.presentation_finished.emit(payload)

    def fail(self,message):
        self.correcting = False
        status(self.case_status,'Error de ejecución: '+message,'danger')
        self.progress.hide()

    def check_guess(self):
        if self.busy or self.resolved or self.payload is None: return
        guess = sum(bit for (bit,_),check in zip(FAULTS,self.guesses) if check.isChecked())
        self.attempts += 1
        if grade(self.mask,guess):
            self.solved_count += 1
            self.counter.setText(f'EXPEDIENTES RESUELTOS: {self.solved_count}')
            status(self.feedback,f'Hipótesis correcta en {self.attempts} intento(s).','success')
            self.finish_case()
        else:
            status(self.feedback,f'Intento {self.attempts}: la hipótesis no coincide. Revisa las evidencias.','warning')

    def show_hint(self):
        if self.payload is None or self.resolved: return
        status(self.feedback,'Pista: compara las fechas con el instante de comprobación, el SAN con la identidad esperada, y el emisor con la cadena y el ancla.','primary')

    def reveal_solution(self):
        if self.payload is None or self.resolved: return
        status(self.feedback,'Solución consultada. Este caso no suma al contador de resueltos.','muted')
        self.finish_case()

    def finish_case(self):
        self.resolved = True
        r = self.payload['result']
        self.solution.setText('Condiciones alteradas: '+', '.join(fault_names(self.mask))+
            f"\nOpenSSL: error {r['verify_code']} — {r['verify_message']}\n"
            'El código observado no implica que sea el único problema. '
            'La reparación utiliza la configuración válida original, sin desactivar verificaciones.')
        self.refresh_controls()

    def repair_case(self):
        if self.busy or not self.resolved or self.corrected: return
        self.correcting = True
        status(self.repair_result,'Comprobando todas las correcciones mediante TLS real…','primary')
        self.lock(True); self.progress.show()
        self.run_requested.emit(self.scenarios[0])
