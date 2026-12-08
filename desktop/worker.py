
"""
Ejecutor de experimentos en un hilo independiente.

La interfaz grafica debe permanecer disponible mientras
el cliente y el servidor realizan una conexion TLS.
"""

from PySide6.QtCore import QThread, Signal

from core.experiments import run_experiment
from core.certificate_analyzer import analyze_scenario


class ExperimentWorker(QThread):

    # Las señales permiten comunicar los resultados
    # del hilo secundario a la interfaz grafica.
    result_ready = Signal(object)
    execution_error = Signal(str)

    def __init__(self, scenario, parent=None):
        super().__init__(parent)

        # Guardamos el escenario que vamos a ejecutar.
        self.scenario = scenario

    def run(self):
        """
        Este metodo se ejecuta en el hilo secundario.

        No debemos modificar directamente los componentes
        graficos desde este hilo.
        """

        try:

            # 1. Ejecutar una conexion TLS REAL.
            result = run_experiment(self.scenario)

            # 2. Analizar los mismos archivos utilizados
            # durante el experimento.
            analysis = analyze_scenario(self.scenario)

            # 3. Enviar ambos resultados a la interfaz.
            self.result_ready.emit({
                "result": result,
                "analysis": analysis
            })

        except Exception as error:

            # Un error de ejecucion del programa no debe
            # confundirse con un rechazo TLS esperado.
            self.execution_error.emit(
                f"{type(error).__name__}: {error}"
            )
