from datetime import date

from core.json_file import ler_json, salvar_json
from core.models import PADRAO_DATA_INICIO


class ConfigStore:
    def __init__(self, caminho):
        self.caminho = caminho

    def ler(self):
        dados = ler_json(self.caminho, None)
        return dados if isinstance(dados, dict) else {}

    def data_inicio(self):
        texto = self.ler().get("data_inicio")
        if isinstance(texto, str):
            try:
                return date.fromisoformat(texto)
            except ValueError:
                return PADRAO_DATA_INICIO
        return PADRAO_DATA_INICIO

    def ordenacao(self):
        valor = self.ler().get("ordenacao")
        return valor if valor in ("cargo", "nome") else "cargo"

    def salvar(self, dados):
        salvar_json(self.caminho, dados)
