import platform

from PySide6 import __version__ as VERSAO_PYSIDE
from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from core.paths import NOME_APP, VERSAO_APP, caminho_icone
from ui.widgets import cartao, rotulo


class SobreView(QWidget):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        externo = QHBoxLayout(self)
        externo.setContentsMargins(16, 14, 16, 14)
        interna = QVBoxLayout()
        interna.setSpacing(8)
        externo.addStretch(1)
        externo.addLayout(interna, 2)
        externo.addStretch(1)

        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(str(caminho_icone()))
        if not pixmap.isNull():
            logo.setPixmap(
                pixmap.scaledToHeight(150, Qt.SmoothTransformation)
            )
        interna.addWidget(logo)

        marca = rotulo(NOME_APP, "marca")
        marca.setAlignment(Qt.AlignCenter)
        interna.addWidget(marca)

        descricao = rotulo("Sistema de Organização de Escala de Trabalho", "muted")
        descricao.setAlignment(Qt.AlignCenter)
        interna.addWidget(descricao)

        interna.addSpacing(10)
        quadro = cartao()
        detalhes = QVBoxLayout(quadro)
        detalhes.setContentsMargins(14, 12, 14, 12)
        detalhes.setSpacing(6)
        detalhes.addWidget(rotulo("Aplicação", "secao"))
        detalhes.addWidget(self._linha("Versão", VERSAO_APP))
        detalhes.addWidget(self._linha("Python", platform.python_version()))
        detalhes.addWidget(self._linha("PySide6", VERSAO_PYSIDE))
        detalhes.addWidget(self._linha("Qt", qVersion()))
        interna.addWidget(quadro)
        interna.addStretch(1)

    @staticmethod
    def _linha(chave, valor):
        linha = QHBoxLayout()
        linha.setSpacing(8)
        rotulo_chave = rotulo(chave, "muted")
        rotulo_chave.setFixedWidth(90)
        linha.addWidget(rotulo_chave)
        rotulo_valor = rotulo(str(valor))
        linha.addWidget(rotulo_valor)
        linha.addStretch(1)
        conteudo = QWidget()
        conteudo.setLayout(linha)
        return conteudo
