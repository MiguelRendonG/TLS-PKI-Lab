"""Modo libre Sentinel Graphite.

Hereda el tablero, el registro técnico y la presentación animada del
Laboratorio. Cambia únicamente cómo seleccionamos la configuración.
"""
from PySide6.QtWidgets import QComboBox, QGridLayout, QHBoxLayout, QPushButton
from desktop.views.lab_view import LabView
from desktop.widgets.common import label, panel, status
from core.sandbox import build_sandbox_scenarios, fault_names


class SandboxView(LabView):
    """Los cuatro selectores representan 16 combinaciones independientes."""
    OPTIONS = (
        ('01 / VIGENCIA', 'Certificado vigente', 'Certificado expirado'),
        ('02 / IDENTIDAD', 'localhost', 'otro.test'),
        ('03 / CADENA', 'Servidor + intermedia + raíz', 'Solo certificado del servidor'),
        ('04 / CONFIANZA', 'CA raíz original', 'CA raíz alternativa'),
    )

    def __init__(self, scenarios, parent=None):
        # LabView conserva su API: cada combinación es un Scenario normal.
        super().__init__(build_sandbox_scenarios(scenarios), parent)

    def build(self):
        super().build()
        root = self.layout()
        root.itemAt(0).widget().setText('WORKSPACE / CUSTOM EXPERIMENT')
        root.itemAt(1).widget().setText('Modo libre · Sandbox')
        root.itemAt(2).widget().setText('Combina condiciones y observa cómo responde OpenSSL en una conexión local real.')
        # El selector interno de LabView sigue siendo el índice de la
        # configuración. Se oculta porque ahora usamos cuatro selectores.
        self.combo.hide()
        self.switches = []
        config, layout = panel()
        layout.addWidget(label('CONFIGURA TU PROPIO EXPERIMENTO', 'eyebrow'))
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(10)
        for i, (heading, correct, incorrect) in enumerate(self.OPTIONS):
            card, inner = panel()
            inner.addWidget(label(heading, 'eyebrow'))
            selector = QComboBox()
            selector.addItems([correct, incorrect])
            selector.setAccessibleName(heading)
            selector.currentIndexChanged.connect(self.update_configuration)
            inner.addWidget(selector)
            self.switches.append(selector)
            grid.addWidget(card, i // 2, i % 2)
        layout.addLayout(grid)
        self.prediction = label('', 'sectionTitle')
        self.conditions = label('', 'muted')
        layout.addWidget(self.prediction)
        layout.addWidget(self.conditions)
        layout.addWidget(label('La configuración indica qué condiciones alteramos; no predice el orden ni todos los errores que reportará OpenSSL.', 'muted'))
        buttons = QHBoxLayout()
        self.reset_button = QPushButton('Restablecer configuración')
        self.reset_button.setObjectName('secondary')
        self.reset_button.clicked.connect(lambda: self.set_mask(0))
        buttons.addWidget(self.reset_button)
        self.all_button = QPushButton('Combinar los cuatro fallos')
        self.all_button.setObjectName('secondary')
        self.all_button.clicked.connect(lambda: self.set_mask(15))
        buttons.addWidget(self.all_button)
        layout.addLayout(buttons)
        root.insertWidget(3, config)
        self.update_configuration()

    def selected_mask(self):
        # La posición 0 de cada selector es correcta; 1 es incorrecta.
        return sum((1 << i) for i, widget in enumerate(self.switches)
                   if widget.currentIndex() == 1)

    def update_configuration(self, _index=0):
        mask = self.selected_mask()
        names = fault_names(mask)
        # Al cambiar el índice, LabView actualiza su descripción y limpia
        # el resultado anterior. No se ejecuta TLS hasta pulsar el botón.
        self.combo.setCurrentIndex(mask)
        status(self.prediction, f'{len(names)}/4 condiciones alteradas · '
               + ('Se espera rechazo X.509' if names else 'Se espera aceptación'),
               'warning' if names else 'success')
        expected = self.scenarios[mask].expected_code
        policy = (f'Código de referencia: {expected}' if expected is not None else
                  'Código no predeterminado' if names else 'Sin error de certificado esperado')
        self.conditions.setText((' • '.join(names) if names else 'Configuración válida') + '\n' + policy)

    def set_mask(self, mask):
        """Sincroniza selectores y escenario con un único cambio de estado."""
        fault_names(mask)  # Valida antes de cambiar la interfaz.
        for i, widget in enumerate(self.switches):
            widget.blockSignals(True)
            widget.setCurrentIndex(int(bool(mask & (1 << i))))
            widget.blockSignals(False)
        self.update_configuration()

    def lock(self, busy):
        # También se bloquean los selectores y accesos rápidos mientras
        # el otro laboratorio utiliza el worker compartido.
        super().lock(busy)
        for widget in self.switches:
            widget.setEnabled(not busy)
        self.reset_button.setEnabled(not busy)
        self.all_button.setEnabled(not busy)

    def render(self):
        super().render()
        if self.stage >= 7 and self.payload:
            result = self.payload['result']
            policy = result.get('expected_policy', 'Consulta la configuración.')
            extra = '\nCriterio experimental: ' + policy
            if len(result.get('configured_faults', [])) > 1:
                extra += ('\nEl código mostrado es el reportado por OpenSSL; '
                          'no implica que sea el único problema de la configuración.')
            self.result_details.setText(self.result_details.text() + extra)

    def restore(self, payload):
        """Restaura la configuración y el resultado sin repetir la conexión."""
        self.set_mask(int(payload['result']['id'].split('_')[-1]))
        super().restore(payload)
