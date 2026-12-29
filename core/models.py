from dataclasses import dataclass, field
from datetime import date

DIAS_SIGLAS = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sab", "Dom")
DIAS_NOMES = (
    "Segunda-feira",
    "Terça-feira",
    "Quarta-feira",
    "Quinta-feira",
    "Sexta-feira",
    "Sábado",
    "Domingo",
)
MESES_NOMES = (
    "Janeiro",
    "Fevereiro",
    "Março",
    "Abril",
    "Maio",
    "Junho",
    "Julho",
    "Agosto",
    "Setembro",
    "Outubro",
    "Novembro",
    "Dezembro",
)
SIGLAS_MODELO = ("a", "b", "c", "d")
SEXOS = ("M", "F")
SITUACAO_TRABALHO = "T"
SITUACAO_FOLGA = "F"
PADRAO_DATA_INICIO = date(2026, 12, 14)
PADRAO_DATA_FIM = date(2030, 12, 31)

TIPOS_REGRA = (
    "folga_semanal",
    "folga_domingo_mensal",
    "domingo_alternado",
    "cobertura_minima",
    "folga_simultanea_maxima",
)

PARAMETROS_OBRIGATORIOS = {
    "folga_semanal": ("dias",),
    "folga_domingo_mensal": ("minimo",),
    "domingo_alternado": (),
    "cobertura_minima": ("grupo", "minimo"),
    "folga_simultanea_maxima": ("grupo", "maximo_folgas"),
}


@dataclass
class Funcionario:
    id: str
    nome: str
    sexo: str = ""
    grupos: list = field(default_factory=list)
    ativo: bool = True
    foto: str = ""

    @classmethod
    def de_dict(cls, dados):
        grupos = dados.get("grupos") or []
        return cls(
            id=str(dados.get("id") or ""),
            nome=str(dados.get("nome") or ""),
            sexo=str(dados.get("sexo") or ""),
            grupos=[str(item) for item in grupos],
            ativo=bool(dados.get("ativo", True)),
            foto=str(dados.get("foto") or ""),
        )

    def para_dict(self):
        return {
            "id": self.id,
            "nome": self.nome,
            "sexo": self.sexo,
            "grupos": list(self.grupos),
            "ativo": self.ativo,
            "foto": self.foto,
        }


@dataclass
class ModeloSemana:
    sigla: str
    dias: list = field(default_factory=lambda: [[] for _ in range(7)])

    @classmethod
    def de_dict(cls, sigla, dados):
        dados = dados or {}
        bruto = dados.get("dias") or []
        dias = []
        for indice in range(7):
            item = bruto[indice] if indice < len(bruto) else []
            if isinstance(item, list):
                dias.append([str(valor) for valor in item])
            else:
                dias.append([])
        return cls(sigla=sigla, dias=dias)

    def para_dict(self):
        return {"sigla": self.sigla, "dias": [list(dia) for dia in self.dias]}


@dataclass
class Regra:
    id: str
    tipo: str
    nome: str = ""
    ativo: bool = True
    parametros: dict = field(default_factory=dict)
    filtros: dict = field(default_factory=dict)

    @classmethod
    def de_dict(cls, dados):
        parametros = dados.get("parametros")
        filtros = dados.get("filtros")
        return cls(
            id=str(dados.get("id") or ""),
            tipo=str(dados.get("tipo") or ""),
            nome=str(dados.get("nome") or ""),
            ativo=bool(dados.get("ativo", True)),
            parametros=dict(parametros) if isinstance(parametros, dict) else {},
            filtros=dict(filtros) if isinstance(filtros, dict) else {},
        )

    def para_dict(self):
        return {
            "id": self.id,
            "tipo": self.tipo,
            "nome": self.nome,
            "ativo": self.ativo,
            "parametros": dict(self.parametros),
            "filtros": dict(self.filtros),
        }


@dataclass
class Violacao:
    data: str
    tipo: str
    mensagem: str
    regra: str = ""
    funcionario_id: str = ""

    def para_dict(self):
        return {
            "data": self.data,
            "tipo": self.tipo,
            "mensagem": self.mensagem,
            "regra": self.regra,
            "funcionario_id": self.funcionario_id,
        }
