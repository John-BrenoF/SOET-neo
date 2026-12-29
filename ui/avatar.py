import hashlib

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPixmap

from ui.theme import PALETA


def gerar_avatar(nome, tamanho=48):
    digest = hashlib.sha256(str(nome or "").encode("utf-8")).digest()
    bits = int.from_bytes(digest[:2], "big") >> 1
    matiz = digest[2] * 360 // 256
    cor = QColor()
    cor.setHsv(matiz, 165, 230)
    imagem = QPixmap(tamanho, tamanho)
    imagem.fill(Qt.transparent)
    pintor = QPainter(imagem)
    pintor.fillRect(imagem.rect(), QColor(PALETA["CONTROLE"]))
    celula = max(1, tamanho // 5)
    for linha in range(5):
        for coluna in range(3):
            if (bits >> (linha * 3 + coluna)) & 1:
                x = coluna * celula
                y = linha * celula
                pintor.fillRect(x, y, celula, celula, cor)
                espelho = tamanho - celula - x
                if espelho != x:
                    pintor.fillRect(espelho, y, celula, celula, cor)
    pintor.end()
    return imagem


def foto_ou_avatar(caminho, nome, tamanho=48):
    if caminho:
        pix = QPixmap(str(caminho))
        if not pix.isNull():
            ajustada = pix.scaled(
                tamanho,
                tamanho,
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation,
            )
            x = max(0, (ajustada.width() - tamanho) // 2)
            y = max(0, (ajustada.height() - tamanho) // 2)
            return ajustada.copy(x, y, tamanho, tamanho)
    return gerar_avatar(nome, tamanho)
