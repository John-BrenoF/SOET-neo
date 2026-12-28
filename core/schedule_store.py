from datetime import date, timedelta

from core.json_file import ler_json, salvar_json
from core.models import SIGLAS_MODELO


class EscalaStore:
    def __init__(self, caminho):
        self.caminho = caminho

    def ler(self):
        dados = ler_json(self.caminho, None)
        dados = dados if isinstance(dados, dict) else {}
        semanas = dados.get("semanas")
        dias = dados.get("dias")
        return {
            "semanas": dict(semanas) if isinstance(semanas, dict) else {},
            "dias": dict(dias) if isinstance(dias, dict) else {},
        }

    def salvar(self, dados):
        salvar_json(self.caminho, dados)

    def semanas(self):
        return dict(self.ler()["semanas"])

    def modelo_da_semana(self, segunda):
        return self.semanas().get(segunda.isoformat())

    def definir_modelo_semana(self, segunda, sigla):
        if sigla is not None and sigla not in SIGLAS_MODELO:
            raise ValueError(f"Modelo inválido: {sigla}")
        dados = self.ler()
        chave = segunda.isoformat()
        if sigla is None:
            dados["semanas"].pop(chave, None)
        else:
            dados["semanas"][chave] = sigla
        self.salvar(dados)

    def dias(self):
        return dict(self.ler()["dias"])

    def obter_dia(self, dia):
        return self.ler()["dias"].get(dia.isoformat())

    def definir_dia(self, dia, funcionario_ids):
        dados = self.ler()
        dados["dias"][dia.isoformat()] = {"trabalham": _unicos(funcionario_ids)}
        self.salvar(dados)

    def limpar_dia(self, dia):
        dados = self.ler()
        if dados["dias"].pop(dia.isoformat(), None) is not None:
            self.salvar(dados)

    def limpar_intervalo(self, de, ate):
        dados = self.ler()
        for chave in list(dados["dias"]):
            valor = _data(chave)
            if valor is not None and de <= valor <= ate:
                del dados["dias"][chave]
        for chave in list(dados["semanas"]):
            valor = _data(chave)
            if valor is not None and valor <= ate and valor + timedelta(days=6) >= de:
                del dados["semanas"][chave]
        self.salvar(dados)


def _unicos(valores):
    resultado = []
    for item in valores:
        texto = str(item)
        if texto not in resultado:
            resultado.append(texto)
    return resultado


def _data(chave):
    try:
        return date.fromisoformat(chave)
    except (ValueError, AttributeError, TypeError):
        return None
