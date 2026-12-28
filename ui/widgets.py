from PySide6.QtWidgets import QFrame, QLabel, QPushButton


def cartao():
    quadro = QFrame()
    quadro.setObjectName("card")
    return quadro


def rotulo(texto, objeto=""):
    label = QLabel(texto)
    if objeto:
        label.setObjectName(objeto)
    return label


def botao(texto, objeto=""):
    button = QPushButton(texto)
    if objeto:
        button.setObjectName(objeto)
    return button
