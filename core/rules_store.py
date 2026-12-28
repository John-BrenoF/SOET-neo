import uuid

from core.json_file import ler_json, salvar_json
from core.models import PARAMETROS_OBRIGATORIOS, Regra, TIPOS_REGRA


class RegraStore:
    def __init__(self, caminho):
        self.caminho = caminho

    def listar(self):
        dados = ler_json(self.caminho, None)
        if not isinstance(dados, list):
            return []
        return [Regra.de_dict(item) for item in dados if isinstance(item, dict)]

    def obter(self, regra_id):
        for regra in self.listar():
            if regra.id == regra_id:
                return regra
        return None

    def adicionar(self, tipo, nome="", parametros=None, filtros=None, ativo=True):
        validar_regra(tipo, parametros)
        regra = Regra(
            id=uuid.uuid4().hex[:12],
            tipo=tipo,
            nome=(nome or "").strip() or tipo,
            ativo=bool(ativo),
            parametros=dict(parametros or {}),
            filtros=dict(filtros or {}),
        )
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        lista.append(regra.para_dict())
        salvar_json(self.caminho, lista)
        return regra

    def atualizar(self, regra_id, campos):
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        for item in lista:
            if isinstance(item, dict) and item.get("id") == regra_id:
                tipo = str(campos.get("tipo", item.get("tipo")))
                parametros = campos.get("parametros", item.get("parametros"))
                validar_regra(tipo, parametros)
                item["tipo"] = tipo
                if "nome" in campos:
                    item["nome"] = str(campos["nome"] or "").strip() or tipo
                if "parametros" in campos:
                    item["parametros"] = dict(parametros or {})
                if "filtros" in campos:
                    item["filtros"] = dict(campos["filtros"] or {})
                if "ativo" in campos:
                    item["ativo"] = bool(campos["ativo"])
                salvar_json(self.caminho, lista)
                return Regra.de_dict(item)
        raise KeyError(f"Regra não encontrada: {regra_id}")

    def remover(self, regra_id):
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        restante = [
            item
            for item in lista
            if not (isinstance(item, dict) and item.get("id") == regra_id)
        ]
        if len(restante) == len(lista):
            raise KeyError(f"Regra não encontrada: {regra_id}")
        salvar_json(self.caminho, restante)

    def substituir(self, regras):
        salvar_json(self.caminho, [item.para_dict() for item in regras])


def validar_regra(tipo, parametros):
    if tipo not in TIPOS_REGRA:
        raise ValueError(f"Tipo de regra inválido: {tipo}")
    parametros = parametros if isinstance(parametros, dict) else {}
    for obrigatoria in PARAMETROS_OBRIGATORIOS.get(tipo, ()):
        if obrigatoria not in parametros:
            raise ValueError(f"Parâmetro obrigatório ausente: {obrigatoria}")
    if tipo == "cobertura_minima":
        if int(parametros["minimo"]) < 0:
            raise ValueError("minimo deve ser maior ou igual a zero")
    if tipo == "folga_simultanea_maxima":
        if int(parametros["maximo_folgas"]) < 0:
            raise ValueError("maximo_folgas deve ser maior ou igual a zero")
    if tipo == "folga_semanal":
        if int(parametros["dias"]) < 0 or int(parametros["dias"]) > 7:
            raise ValueError("dias deve estar entre 0 e 7")
    if tipo == "folga_domingo_mensal":
        if int(parametros["minimo"]) < 0:
            raise ValueError("minimo deve ser maior ou igual a zero")
    if tipo == "domingo_alternado" and "dias_folga" in parametros:
        if int(parametros["dias_folga"]) < 0 or int(parametros["dias_folga"]) > 7:
            raise ValueError("dias_folga deve estar entre 0 e 7")
