import shutil
from pathlib import Path

from PySide6.QtWidgets import QFileDialog

FILTRO_IMAGENS = "Imagens (*.png *.jpg *.jpeg *.bmp *.webp *.gif)"


def escolher_foto(parent=None, destino_dir=None, nome="foto"):
    arquivo, _ = QFileDialog.getOpenFileName(
        parent, "Escolher foto", "", FILTRO_IMAGENS
    )
    if not arquivo:
        return ""
    origem = Path(arquivo)
    if destino_dir is None:
        return str(origem)
    destino_dir = Path(destino_dir)
    destino_dir.mkdir(parents=True, exist_ok=True)
    destino = destino_dir / f"{nome}{origem.suffix.lower() or '.png'}"
    shutil.copyfile(origem, destino)
    return str(destino)
