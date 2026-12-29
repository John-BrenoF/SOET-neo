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
