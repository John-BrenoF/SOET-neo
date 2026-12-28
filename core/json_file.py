import json
import os
from pathlib import Path


def ler_json(caminho, padrao=None):
    arquivo = Path(caminho)
    if not arquivo.exists():
        return padrao
    with arquivo.open("r", encoding="utf-8") as fluxo:
        try:
            return json.load(fluxo)
        except json.JSONDecodeError as erro:
            raise ValueError(f"Arquivo JSON inválido: {arquivo}") from erro


def salvar_json(caminho, dados):
    arquivo = Path(caminho)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    temporario = arquivo.with_name(arquivo.name + ".tmp")
    with temporario.open("w", encoding="utf-8") as fluxo:
        json.dump(dados, fluxo, ensure_ascii=False, indent=2)
    os.replace(temporario, arquivo)
