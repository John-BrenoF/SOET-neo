import shutil
from pathlib import Path

from core.json_file import ler_json

ARQUIVOS = {
    "funcionarios": "funcionarios.json",
    "modelos": "modelos.json",
    "escala": "escala.json",
    "regras": "regras.json",
    "config": "config.json",
}


class Transferencia:
    def __init__(self, diretorio_dados, diretorio_transferencia):
        self.dados = Path(diretorio_dados)
        self.pasta = Path(diretorio_transferencia)

    def exportar(self):
        self.pasta.mkdir(parents=True, exist_ok=True)
        copiados = []
        for arquivo in ARQUIVOS.values():
            origem = self.dados / arquivo
            if origem.exists():
                ler_json(origem)
                shutil.copy2(origem, self.pasta / arquivo)
                copiados.append(arquivo)
        return copiados

    def importar(self):
        self.dados.mkdir(parents=True, exist_ok=True)
        importados = []
        for arquivo in ARQUIVOS.values():
            origem = self.pasta / arquivo
            if origem.exists():
                ler_json(origem)
                shutil.copy2(origem, self.dados / arquivo)
                importados.append(arquivo)
        return importados

    def disponiveis(self):
        resultado = {}
        for arquivo in ARQUIVOS.values():
            origem = self.pasta / arquivo
            if origem.exists():
                resultado[arquivo] = origem.stat().st_size
        return resultado
