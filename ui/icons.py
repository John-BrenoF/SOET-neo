from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from core.paths import diretorio_base
from ui.theme import PALETA


def caminho_svg(nome):
    return diretorio_base() / "assets" / "icons_svg" / f"{nome}.svg"


def icone(nome, tamanho=18):
    origem = caminho_svg(nome)
    if not origem.exists():
        return QIcon()
    texto = origem.read_text(encoding="utf-8").replace("currentColor", PALETA["ICONE"])
    renderizador = QSvgRenderer(QByteArray(texto.encode("utf-8")))
    imagem = QPixmap(tamanho, tamanho)
    imagem.fill(Qt.transparent)
    pintor = QPainter(imagem)
    renderizador.render(pintor)
    pintor.end()
    return QIcon(imagem)


def aplicar_icone(widget, nome, tamanho=18):
    widget.setIcon(icone(nome, tamanho))
    widget.setIconSize(QSize(tamanho, tamanho))
    return widget
