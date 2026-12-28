import os
import sys
from pathlib import Path

NOME_APP = "SOET"
VERSAO_APP = "1.0.0"

_BASE_ESCRITAVEL = None


def empacotado():
    return bool(getattr(sys, "frozen", False))


def diretorio_base():
    if empacotado():
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def base_escritavel():
    global _BASE_ESCRITAVEL
    if _BASE_ESCRITAVEL is None:
        base = diretorio_base()
        try:
            base.mkdir(parents=True, exist_ok=True)
            probe = base / ".soet_probe"
            probe.write_text("ok", encoding="utf-8")
            probe.unlink()
            _BASE_ESCRITAVEL = True
        except OSError:
            _BASE_ESCRITAVEL = False
    return _BASE_ESCRITAVEL


def diretorio_usuario():
    if base_escritavel():
        return diretorio_base()
    if sys.platform == "win32":
        raiz = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return raiz / NOME_APP
    raiz = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
    return raiz / NOME_APP


def diretorio_dados():
    personalizado = os.environ.get("SOET_DATA_DIR")
    if personalizado:
        return Path(personalizado).expanduser()
    return diretorio_usuario() / "data"


def diretorio_transferencia():
    personalizado = os.environ.get("SOET_TRANSFER_DIR")
    if personalizado:
        return Path(personalizado).expanduser()
    if base_escritavel():
        return diretorio_base() / "data_configs_model"
    return Path.home() / "data_configs_model"


def caminho_icone():
    return diretorio_base() / "assets" / "logo.png"


def preparar_diretorios():
    diretorio_dados().mkdir(parents=True, exist_ok=True)
    diretorio_transferencia().mkdir(parents=True, exist_ok=True)
