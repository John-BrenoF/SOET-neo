import uuid

from core.json_file import ler_json, salvar_json
from core.models import Funcionario

CAMPOS_EDITAVEIS = ("nome", "sexo", "grupos", "ativo", "foto")


class FuncionarioStore:
    def __init__(self, caminho):
        self.caminho = caminho
        self.ordem = "cargo"

    def listar(self):
        dados = ler_json(self.caminho, None)
        if not isinstance(dados, list):
            return []
        funcionarios = [
            Funcionario.de_dict(item) for item in dados if isinstance(item, dict)
        ]
        if self.ordem == "nome":
            return sorted(funcionarios, key=lambda item: item.nome.casefold())
        return sorted(
            funcionarios,
            key=lambda item: (
                tuple(grupo.casefold() for grupo in item.grupos),
                item.nome.casefold(),
            ),
        )

    def ativos(self):
        return [funcionario for funcionario in self.listar() if funcionario.ativo]

    def obter(self, funcionario_id):
        for funcionario in self.listar():
            if funcionario.id == funcionario_id:
                return funcionario
        return None

    def por_grupo(self, grupo, apenas_ativos=True):
        base = self.ativos() if apenas_ativos else self.listar()
        return [funcionario for funcionario in base if grupo in funcionario.grupos]

    def adicionar(self, nome, sexo="", grupos=None, ativo=True, foto=""):
        nome = (nome or "").strip()
        if not nome:
            raise ValueError("Nome do funcionário é obrigatório")
        funcionario = Funcionario(
            id=uuid.uuid4().hex[:12],
            nome=nome,
            sexo=sexo or "",
            grupos=_limpar_grupos(grupos),
            ativo=bool(ativo),
            foto=str(foto or ""),
        )
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        lista.append(funcionario.para_dict())
        salvar_json(self.caminho, lista)
        return funcionario

    def atualizar(self, funcionario_id, campos):
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        for item in lista:
            if isinstance(item, dict) and item.get("id") == funcionario_id:
                if "nome" in campos:
                    nome = str(campos["nome"] or "").strip()
                    if not nome:
                        raise ValueError("Nome do funcionário é obrigatório")
                    item["nome"] = nome
                if "sexo" in campos:
                    item["sexo"] = str(campos["sexo"] or "")
                if "grupos" in campos:
                    item["grupos"] = _limpar_grupos(campos["grupos"])
                if "ativo" in campos:
                    item["ativo"] = bool(campos["ativo"])
                if "foto" in campos:
                    item["foto"] = str(campos["foto"] or "")
                salvar_json(self.caminho, lista)
                return Funcionario.de_dict(item)
        raise KeyError(f"Funcionário não encontrado: {funcionario_id}")

    def remover(self, funcionario_id):
        dados = ler_json(self.caminho, None)
        lista = dados if isinstance(dados, list) else []
        restante = [
            item
            for item in lista
            if not (isinstance(item, dict) and item.get("id") == funcionario_id)
        ]
        if len(restante) == len(lista):
            raise KeyError(f"Funcionário não encontrado: {funcionario_id}")
        salvar_json(self.caminho, restante)

    def substituir(self, funcionarios):
        salvar_json(self.caminho, [item.para_dict() for item in funcionarios])


def _limpar_grupos(grupos):
    if isinstance(grupos, str):
        grupos = [item for item in grupos.split(",")]
    resultado = []
    for item in grupos or []:
        texto = str(item).strip()
        if texto and texto not in resultado:
            resultado.append(texto)
    return resultado
