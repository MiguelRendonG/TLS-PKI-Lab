"""Componentes comunes: evitan repetir la creación de tarjetas y etiquetas."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QFrame, QVBoxLayout, QPlainTextEdit, QWidget, QScrollArea
from desktop.styles import COLORS


def label(text='', style=None):
    widget = QLabel(text)
    widget.setTextFormat(Qt.TextFormat.PlainText)
    widget.setWordWrap(True)
    if style:
        widget.setObjectName(style)
    return widget


def panel():
    frame = QFrame()
    frame.setObjectName('panel')
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(15, 13, 15, 13)
    layout.setSpacing(8)
    return frame, layout


def text_area(placeholder=''):
    widget = QPlainTextEdit()
    widget.setReadOnly(True)
    widget.setPlaceholderText(placeholder)
    return widget


def status(widget, text, color='muted'):
    widget.setText(text)
    widget.setStyleSheet(f"color: {COLORS[color]};")


def page(title, subtitle):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(24, 20, 24, 20)
    layout.setSpacing(13)
    layout.addWidget(label(title, 'title'))
    layout.addWidget(label(subtitle, 'muted'))
    return widget, layout


def scroll_page(widget):
    # Permite utilizar pantallas pequeñas sin recortar los controles.
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setWidget(widget)
    return scroll
