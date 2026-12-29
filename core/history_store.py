import shutil
from datetime import datetime
from pathlib import Path

from core.json_file import ler_json, salvar_json

ARQUIVOS = (
    "funcionarios.json",
    "modelos.json",
    "escala.json",
    "regras.json",
    "config.json",
)


class HistoricoStore:
    def __init__(self, diretorio_dados):
        self.diretorio_dados = Path(diretorio_dados)
        self.pasta = self.diretorio_dados / "historico"

    def salvar(self, rotulo):
        self.pasta.mkdir(parents=True, exist_ok=True)
        momento = datetime.now()
        identificador = momento.strftime("%Y%m%d-%H%M%S-%f")
        destino = self.pasta / identificador
        destino.mkdir(parents=True, exist_ok=True)
        for nome in ARQUIVOS:
            origem = self.diretorio_dados / nome
            if origem.exists():
                shutil.copy2(origem, destino / nome)
        salvar_json(
            destino / "ponto.json",
            {
                "id": identificador,
                "rotulo": str(rotulo or ""),
                "momento": momento.isoformat(),
            },
        )
        return identificador

    def listar(self):
        if not self.pasta.exists():
            return []
        pontos = []
        for entrada in self.pasta.iterdir():
            if not entrada.is_dir():
                continue
            dados = ler_json(entrada / "ponto.json", None)
            if not isinstance(dados, dict):
                continue
            pontos.append(
                {
                    "id": str(dados.get("id") or entrada.name),
                    "rotulo": str(dados.get("rotulo") or entrada.name),
                    "momento": str(dados.get("momento") or ""),
                }
            )
        pontos.sort(key=lambda ponto: ponto["momento"], reverse=True)
        return pontos

    def restaurar(self, identificador):
        validos = {ponto["id"] for ponto in self.listar()}
        if identificador not in validos:
            raise ValueError("Ponto de histórico inválido")
        origem = self.pasta / identificador
        for nome in ARQUIVOS:
            atual = self.diretorio_dados / nome
            copia = origem / nome
            if copia.exists():
                shutil.copy2(copia, atual)
            elif atual.exists():
                atual.unlink()
        return identificador
