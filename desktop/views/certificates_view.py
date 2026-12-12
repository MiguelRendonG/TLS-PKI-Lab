"""
Vista avanzada de certificados.

Esta pantalla muestra los certificados reales analizados
por certificate_analyzer.py de una forma mas amigable.

Incluye:
- lista de certificados disponibles,
- resumen general,
- pestanas de informacion,
- visor PEM,
- comparador visual entre dos certificados.
"""

import json

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QTabWidget,
    QPlainTextEdit,
    QGridLayout,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView
)

from desktop.styles import COLORS


def make_panel():
    frame = QFrame()
    frame.setObjectName("panel")

    layout = QVBoxLayout(frame)
    layout.setContentsMargins(16, 16, 16, 16)
    layout.setSpacing(10)

    return frame, layout


def make_label(text="", object_name=None):
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)

    if object_name:
        label.setObjectName(object_name)

    return label


def make_text_area():
    area = QPlainTextEdit()
    area.setReadOnly(True)
    return area


class CertificatesView(QWidget):
    def __init__(self):
        super().__init__()

        self.current_payload = None
        self.certificates = []

        self.build_ui()

    # =====================================================
    # UI
    # =====================================================

    def build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(25, 24, 25, 24)
        root.setSpacing(16)

        root.addWidget(make_label("Explorador de certificados", "title"))
        root.addWidget(
            make_label(
                "Inspecciona las propiedades reales de los certificados X.509 utilizados por el laboratorio.",
                "muted"
            )
        )

        content = QHBoxLayout()
        content.setSpacing(16)

        # -------------------------------------------------
        # COLUMNA IZQUIERDA: lista de certificados
        # -------------------------------------------------

        left_panel, left_layout = make_panel()
        left_panel.setMinimumWidth(260)
        left_panel.setMaximumWidth(320)

        left_layout.addWidget(make_label("Certificados cargados", "sectionTitle"))

        self.cert_list = QListWidget()
        self.cert_list.currentRowChanged.connect(self.on_certificate_selected)
        left_layout.addWidget(self.cert_list, 1)

        self.explain_box = make_text_area()
        self.explain_box.setPlainText(
            "Selecciona un certificado para ver su explicación."
        )
        left_layout.addWidget(self.explain_box)

        content.addWidget(left_panel, 0)

        # -------------------------------------------------
        # COLUMNA DERECHA: resumen + pestañas
        # -------------------------------------------------

        right_column = QVBoxLayout()
        right_column.setSpacing(16)

        # resumen superior
        summary_panel, summary_layout = make_panel()
        summary_layout.addWidget(make_label("Resumen del certificado", "sectionTitle"))

        metrics = QGridLayout()
        metrics.setHorizontalSpacing(14)
        metrics.setVerticalSpacing(10)

        self.metric_name = make_label("—", "metric")
        self.metric_issuer = make_label("—")
        self.metric_validity = make_label("—")
        self.metric_key = make_label("—")

        metrics.addWidget(make_label("Nombre común", "muted"), 0, 0)
        metrics.addWidget(self.metric_name, 1, 0)

        metrics.addWidget(make_label("Emisor", "muted"), 0, 1)
        metrics.addWidget(self.metric_issuer, 1, 1)

        metrics.addWidget(make_label("Vigencia", "muted"), 2, 0)
        metrics.addWidget(self.metric_validity, 3, 0)

        metrics.addWidget(make_label("Clave pública", "muted"), 2, 1)
        metrics.addWidget(self.metric_key, 3, 1)

        summary_layout.addLayout(metrics)
        right_column.addWidget(summary_panel)

        # tabs
        self.tabs = QTabWidget()

        self.tab_overview = make_text_area()
        self.tab_public_key = make_text_area()
        self.tab_signature = make_text_area()
        self.tab_extensions = make_text_area()
        self.tab_pem = make_text_area()

        self.tabs.addTab(self.tab_overview, "General")
        self.tabs.addTab(self.tab_public_key, "Clave pública")
        self.tabs.addTab(self.tab_signature, "Firma")
        self.tabs.addTab(self.tab_extensions, "Extensiones")
        self.tabs.addTab(self.tab_pem, "PEM")

        right_column.addWidget(self.tabs, 1)

        # -------------------------------------------------
        # COMPARADOR
        # -------------------------------------------------

        compare_panel, compare_layout = make_panel()
        compare_layout.addWidget(make_label("Comparador de certificados", "sectionTitle"))

        combo_row = QHBoxLayout()

        self.compare_a = QComboBox()
        self.compare_b = QComboBox()

        self.compare_a.currentIndexChanged.connect(self.refresh_comparison)
        self.compare_b.currentIndexChanged.connect(self.refresh_comparison)

        combo_row.addWidget(self.compare_a)
        combo_row.addWidget(self.compare_b)

        compare_layout.addLayout(combo_row)

        self.compare_table = QTableWidget(0, 4)
        self.compare_table.setHorizontalHeaderLabels([
            "Campo",
            "A",
            "B",
            "¿Iguales?"
        ])
        self.compare_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.compare_table.verticalHeader().setVisible(False)

        compare_layout.addWidget(self.compare_table)

        right_column.addWidget(compare_panel, 1)

        content.addLayout(right_column, 1)

        root.addLayout(content, 1)

        self.load_empty_state()

    # =====================================================
    # ESTADOS
    # =====================================================

    def load_empty_state(self):
        self.cert_list.clear()
        self.compare_a.clear()
        self.compare_b.clear()
        self.certificates = []

        self.metric_name.setText("Sin datos")
        self.metric_issuer.setText("Ejecuta un experimento primero.")
        self.metric_validity.setText("—")
        self.metric_key.setText("—")

        self.tab_overview.setPlainText("Todavía no hay certificados cargados.")
        self.tab_public_key.setPlainText("Todavía no hay certificados cargados.")
        self.tab_signature.setPlainText("Todavía no hay certificados cargados.")
        self.tab_extensions.setPlainText("Todavía no hay certificados cargados.")
        self.tab_pem.setPlainText("Todavía no hay certificados cargados.")

        self.explain_box.setPlainText(
            "Esta vista se alimenta con los resultados del laboratorio o del historial."
        )

        self.compare_table.setRowCount(0)

    # =====================================================
    # CARGA DE DATOS
    # =====================================================

    def load_payload(self, payload):
        """
        Recibe el payload completo del laboratorio:
        {
            "result": ...,
            "analysis": ...
        }
        """

        self.current_payload = payload

        analysis = payload["analysis"]
        chain = analysis["chain_analysis"]

        self.certificates = list(chain["certificates"])
        self.certificates.append(chain["trusted_ca"])

        self.cert_list.clear()
        self.compare_a.clear()
        self.compare_b.clear()

        for index, cert in enumerate(self.certificates):
            role = "Ancla" if index == len(self.certificates) - 1 else "Presentado"
            item = QListWidgetItem(f"{role}: {cert['common_name']}")
            self.cert_list.addItem(item)

            self.compare_a.addItem(cert["common_name"], index)
            self.compare_b.addItem(cert["common_name"], index)

        if len(self.certificates) >= 2:
            self.compare_b.setCurrentIndex(1)

        self.cert_list.setCurrentRow(0)
        self.refresh_comparison()

    # =====================================================
    # SELECCION DE CERTIFICADO
    # =====================================================

    def on_certificate_selected(self, row):
        if row < 0 or row >= len(self.certificates):
            return

        cert = self.certificates[row]

        validity = cert["validity"]
        public_key = cert["public_key"]
        signature = cert["signature"]
        extensions = cert["extensions"]

        # ---------------- resumen ----------------

        self.metric_name.setText(cert["common_name"])
        self.metric_issuer.setText(cert["issuer"])

        validity_status = validity["status"]
        self.metric_validity.setText(validity_status)

        if validity_status == "valid":
            self.metric_validity.setStyleSheet(f"color: {COLORS['success']}; font-weight: 700;")
        elif validity_status == "expired":
            self.metric_validity.setStyleSheet(f"color: {COLORS['danger']}; font-weight: 700;")
        else:
            self.metric_validity.setStyleSheet(f"color: {COLORS['warning']}; font-weight: 700;")

        key_text = public_key["algorithm"]
        if "key_size" in public_key:
            key_text += f" {public_key['key_size']} bits"
        self.metric_key.setText(key_text)

        # ---------------- explicacion ----------------

        self.explain_box.setPlainText(
            self.build_explanation(cert)
        )

        # ---------------- tabs ----------------

        self.tab_overview.setPlainText(
            json.dumps({
                "common_name": cert["common_name"],
                "subject": cert["subject"],
                "issuer": cert["issuer"],
                "serial_number": cert["serial_number"],
                "serial_number_hex": cert["serial_number_hex"],
                "version": cert["version"],
                "is_ca": cert["is_ca"],
                "self_issued": cert["self_issued"],
                "self_signed": cert["self_signed"],
                "validity": cert["validity"],
                "fingerprint_sha256": cert["fingerprint_sha256"]
            }, indent=4, ensure_ascii=False)
        )

        self.tab_public_key.setPlainText(
            json.dumps(public_key, indent=4, ensure_ascii=False)
        )

        self.tab_signature.setPlainText(
            json.dumps(signature, indent=4, ensure_ascii=False)
        )

        self.tab_extensions.setPlainText(
            json.dumps(extensions, indent=4, ensure_ascii=False)
        )

        self.tab_pem.setPlainText(cert["pem"])

    def build_explanation(self, cert):
        validity = cert["validity"]["status"]
        is_ca = cert["is_ca"]

        lines = [
            f"Certificado: {cert['common_name']}",
            "",
            "¿Qué estás viendo?",
            "Este certificado forma parte de la cadena utilizada en el experimento actual.",
            ""
        ]

        if is_ca:
            lines.append("Este certificado actúa como autoridad certificadora (CA).")
        else:
            lines.append("Este certificado representa una identidad final, como un servidor TLS.")

        if validity == "valid":
            lines.append("Su periodo de validez incluye la fecha actual.")
        elif validity == "expired":
            lines.append("Su periodo de validez ya terminó; por eso puede causar rechazo.")
        else:
            lines.append("Todavía no ha comenzado su periodo de validez.")

        lines.extend([
            "",
            "Campos importantes:",
            "- Subject: identidad del titular.",
            "- Issuer: autoridad que lo emitió.",
            "- SAN: nombres DNS/IP acreditados.",
            "- Fingerprint: huella SHA-256 del certificado.",
            "- Signature: firma digital del emisor."
        ])

        return "\n".join(lines)

    # =====================================================
    # COMPARADOR
    # =====================================================

    def refresh_comparison(self):
        a_index = self.compare_a.currentData()
        b_index = self.compare_b.currentData()

        if a_index is None or b_index is None:
            return

        if not (0 <= a_index < len(self.certificates)):
            return

        if not (0 <= b_index < len(self.certificates)):
            return

        cert_a = self.certificates[a_index]
        cert_b = self.certificates[b_index]

        rows = [
            ("Nombre común", cert_a["common_name"], cert_b["common_name"]),
            ("Emisor", cert_a["issuer"], cert_b["issuer"]),
            ("Vigencia", cert_a["validity"]["status"], cert_b["validity"]["status"]),
            (
                "Clave pública",
                f"{cert_a['public_key']['algorithm']} {cert_a['public_key'].get('key_size', '')}",
                f"{cert_b['public_key']['algorithm']} {cert_b['public_key'].get('key_size', '')}"
            ),
            (
                "Hash de firma",
                cert_a["signature"]["hash_algorithm"],
                cert_b["signature"]["hash_algorithm"]
            ),
            (
                "Fingerprint SHA-256",
                cert_a["fingerprint_sha256"],
                cert_b["fingerprint_sha256"]
            ),
            (
                "SAN DNS",
                ", ".join(cert_a["extensions"]["san_dns"]),
                ", ".join(cert_b["extensions"]["san_dns"])
            ),
        ]

        self.compare_table.setRowCount(len(rows))

        for row, (field, a_value, b_value) in enumerate(rows):
            equal = a_value == b_value

            self.compare_table.setItem(row, 0, QTableWidgetItem(str(field)))
            self.compare_table.setItem(row, 1, QTableWidgetItem(str(a_value)))
            self.compare_table.setItem(row, 2, QTableWidgetItem(str(b_value)))
            self.compare_table.setItem(row, 3, QTableWidgetItem("Sí" if equal else "No"))

            if equal:
                for col in range(4):
                    item = self.compare_table.item(row, col)
                    item.setBackground(Qt.GlobalColor.transparent)
            else:
                self.compare_table.item(row, 3).setForeground(Qt.GlobalColor.red)