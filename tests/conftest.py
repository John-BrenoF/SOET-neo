import os
from datetime import date

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from core.context import AppContext

INICIO_TESTE = date(2026, 12, 28)
FIM_TESTE = date(2027, 1, 31)


@pytest.fixture
def contexto(tmp_path):
    return AppContext(tmp_path / "data", tmp_path / "data_configs_model")


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])


@pytest.fixture
def equipe(contexto):
    equipe = {
        "rodrigo": contexto.funcionarios.adicionar("Rodrigo", "M", ["balanca"]),
        "marcos": contexto.funcionarios.adicionar("Marcos", "M", ["balanca"]),
        "john": contexto.funcionarios.adicionar("John", "M", ["balanca"]),
        "ana": contexto.funcionarios.adicionar("Ana", "F", ["caixa"]),
        "bia": contexto.funcionarios.adicionar("Bia", "F", ["entregadores"]),
        "carlos": contexto.funcionarios.adicionar("Carlos", "M", ["entregadores"]),
    }
    return {chave: valor.id for chave, valor in equipe.items()}


@pytest.fixture
def regras_exemplo(contexto):
    regras = [
        contexto.regras.adicionar(
            "folga_domingo_mensal",
            "1 domingo de folga por mês",
            {"minimo": 1},
        ),
        contexto.regras.adicionar(
            "folga_semanal",
            "2 folgas por semana",
            {"dias": 2},
        ),
        contexto.regras.adicionar(
            "domingo_alternado",
            "Domingos alternados para mulheres",
            {},
            {"sexo": "F"},
        ),
        contexto.regras.adicionar(
            "cobertura_minima",
            "Mínimo 2 na balança",
            {"grupo": "balanca", "minimo": 2},
        ),
        contexto.regras.adicionar(
            "folga_simultanea_maxima",
            "Entregadores não folgam juntos",
            {"grupo": "entregadores", "maximo_folgas": 1},
        ),
    ]
    return regras


FOLGAS_CONFORMES = {
    "rodrigo": [
        "2026-12-28", "2027-01-03", "2027-01-05", "2027-01-07", "2027-01-11",
        "2027-01-15", "2027-01-19", "2027-01-23", "2027-01-27", "2027-01-29",
    ],
    "marcos": [
        "2026-12-29", "2026-12-31", "2027-01-04", "2027-01-10", "2027-01-13",
        "2027-01-16", "2027-01-18", "2027-01-21", "2027-01-26", "2027-01-30",
    ],
    "john": [
        "2026-12-30", "2027-01-01", "2027-01-06", "2027-01-09", "2027-01-12",
        "2027-01-14", "2027-01-22", "2027-01-24", "2027-01-25", "2027-01-28",
    ],
    "ana": [
        "2026-12-31", "2027-01-03", "2027-01-04", "2027-01-08", "2027-01-12",
        "2027-01-17", "2027-01-20", "2027-01-23", "2027-01-25", "2027-01-31",
    ],
    "bia": [
        "2026-12-29", "2027-01-03", "2027-01-06", "2027-01-09", "2027-01-15",
        "2027-01-17", "2027-01-18", "2027-01-21", "2027-01-27", "2027-01-31",
    ],
    "carlos": [
        "2026-12-28", "2026-12-30", "2027-01-05", "2027-01-08", "2027-01-11",
        "2027-01-14", "2027-01-19", "2027-01-24", "2027-01-26", "2027-01-28",
    ],
}


def montar_folgas(mutacoes=None):
    folgas = {chave: set(valores) for chave, valores in FOLGAS_CONFORMES.items()}
    for chave, valores in (mutacoes or {}).items():
        for data, presente in valores.items():
            if presente:
                folgas[chave].add(data)
            else:
                folgas[chave].discard(data)
    return folgas


def resolver_de(equipe, folgas):
    def resolver(dia):
        chave = dia.isoformat()
        trabalhando = [
            funcionario_id
            for nome, funcionario_id in equipe.items()
            if chave not in folgas[nome]
        ]
        return trabalhando

    return resolver


@pytest.fixture
def escala_conforme(equipe):
    return resolver_de(equipe, montar_folgas())
