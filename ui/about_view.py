from PySide6 import __version__ as VERSAO_PYSIDE
from PySide6.QtCore import Qt, qVersion
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget

from core.paths import NOME_APP, VERSAO_APP, caminho_icone

LINK_SOBRE = "https://github.com/John-BrenoF"

TEXTO_SOBRE = (
    "SOET (Sistema de Organização de Escala de Trabalho) é um sistema que "
    "organiza, gerencia e gera escalas de trabalho para o novo modelo de escala "
    "que foi iniciado no dia 16/12/2026 (PEC do fim da escala 6X1).\n\n"
    "O app está sob a licença LUME-MIT.\n\n"
    "O sistema foi criado e desenvolvido pelo desenvolvedor John Breno F "
    "(https://github.com/John-BrenoF) e é mantido por John Breno F pela "
    "organização Tasmasoft.\n\n"
    "Atualmente o código segue fechado e segue as regras da licença LUME-MIT "
    "(28/12/2026) e seguirá fechado até o dia 12/01/2027 por questões de "
    "privacidade e estudos de como o SOET pode se expandir para mais usuários."
)


def texto_sobre_html():
    paragrafos = "</p><p>".join(TEXTO_SOBRE.split("\n\n"))
    return "<p>" + paragrafos.replace(
        LINK_SOBRE, f'<a href="{LINK_SOBRE}">{LINK_SOBRE}</a>'
    ) + "</p>"


class SobreView(QWidget):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        layout = QVBoxLayout(self)
        layout.setContentsMargins(32, 24, 32, 24)
        layout.setSpacing(12)
        layout.addStretch(1)

        logo = QLabel()
        logo.setObjectName("logoApp")
        logo.setAlignment(Qt.AlignCenter)
        pixmap = QPixmap(str(caminho_icone()))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(96, Qt.SmoothTransformation))
        faixa_logo = QHBoxLayout()
        faixa_logo.setContentsMargins(0, 0, 0, 0)
        faixa_logo.addStretch(1)
        faixa_logo.addWidget(logo)
        faixa_logo.addStretch(1)
        layout.addLayout(faixa_logo)

        marca = QLabel(NOME_APP)
        marca.setObjectName("marca")
        marca.setAlignment(Qt.AlignCenter)
        layout.addWidget(marca)

        descricao = QLabel(
            "Sistema de Organização de Escala de Trabalho"
        )
        descricao.setObjectName("muted")
        descricao.setAlignment(Qt.AlignCenter)
        layout.addWidget(descricao)

        layout.addSpacing(16)

        texto = QLabel()
        texto.setObjectName("textoSobre")
        texto.setWordWrap(True)
        texto.setAlignment(Qt.AlignJustify)
        texto.setTextFormat(Qt.RichText)
        texto.setOpenExternalLinks(True)
        texto.setText(texto_sobre_html())
        texto.setMinimumWidth(420)
        texto.setMaximumWidth(720)
        texto.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        faixa = QWidget()
        central = QHBoxLayout(faixa)
        central.setContentsMargins(0, 0, 0, 0)
        central.addStretch(1)
        central.addWidget(texto)
        central.addStretch(1)
        layout.addWidget(faixa)

        layout.addSpacing(16)

        versao = QLabel(f"v{VERSAO_APP} · Python 3 · PySide6 {VERSAO_PYSIDE} · Qt {qVersion()}")
        versao.setObjectName("muted")
        versao.setAlignment(Qt.AlignCenter)
        layout.addWidget(versao)

        layout.addStretch(1)
