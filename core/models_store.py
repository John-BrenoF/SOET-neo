from core.json_file import ler_json, salvar_json
from core.models import ModeloSemana, SIGLAS_MODELO


class ModeloStore:
    def __init__(self, caminho):
        self.caminho = caminho

    def listar(self):
        dados = ler_json(self.caminho, None)
        dados = dados if isinstance(dados, dict) else {}
        return {
            sigla: ModeloSemana.de_dict(sigla, dados.get(sigla))
            for sigla in SIGLAS_MODELO
        }

    def obter(self, sigla):
        self.validar_sigla(sigla)
        return self.listar()[sigla]

    def definir_dia(self, sigla, dia_indice, funcionario_ids):
        self.validar_sigla(sigla)
        if not 0 <= dia_indice <= 6:
            raise ValueError("Dia da semana inválido")
        modelo = self.obter(sigla)
        modelo.dias[dia_indice] = _unicos(funcionario_ids)
        self.definir_modelo(modelo)

    def definir_modelo(self, modelo):
        self.validar_sigla(modelo.sigla)
        dados = ler_json(self.caminho, None)
        dados = dados if isinstance(dados, dict) else {}
        dados[modelo.sigla] = modelo.para_dict()
        salvar_json(self.caminho, dados)

    def remover(self, sigla):
        self.validar_sigla(sigla)
        dados = ler_json(self.caminho, None)
        dados = dados if isinstance(dados, dict) else {}
        if sigla not in dados:
            raise KeyError(f"Modelo não encontrado: {sigla}")
        del dados[sigla]
        salvar_json(self.caminho, dados)

    @staticmethod
    def validar_sigla(sigla):
        if sigla not in SIGLAS_MODELO:
            raise ValueError(f"Modelo inválido: {sigla}")


def _unicos(valores):
    resultado = []
    for item in valores:
        texto = str(item)
        if texto not in resultado:
            resultado.append(texto)
    return resultado
