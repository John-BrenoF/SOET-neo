from datetime import date, timedelta

import pytest

from core.schedule_builder import ForaDoPeriodoError


def test_resolver_por_modelo(contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"], equipe["john"]])
    contexto.builder.definir_modelo_semana(date(2026, 12, 14), "a")
    segunda = date(2026, 12, 14)
    assert contexto.builder.resolver_dia(segunda) == [equipe["ana"], equipe["john"]]
    terca = segunda + timedelta(days=1)
    assert contexto.builder.resolver_dia(terca) == []
    assert contexto.builder.resolver_dia(segunda - timedelta(days=7)) is None


def test_edicao_dia_e_override(contexto, equipe):
    dia = date(2026, 12, 15)
    contexto.builder.editar_dia(dia, [equipe["marcos"]])
    assert contexto.builder.trabalhando(dia) == [equipe["marcos"]]
    assert set(contexto.builder.folgando(dia)) == {
        equipe["ana"],
        equipe["bia"],
        equipe["carlos"],
        equipe["john"],
        equipe["rodrigo"],
    }
    contexto.builder.usar_modelo_da_semana(dia)
    assert contexto.builder.resolver_dia(dia) is None


def test_edicao_fora_do_periodo(contexto, equipe):
    with pytest.raises(ForaDoPeriodoError):
        contexto.builder.editar_dia(date(2026, 12, 13), [equipe["ana"]])
    with pytest.raises(ForaDoPeriodoError):
        contexto.builder.usar_modelo_da_semana(date(2026, 12, 1))
    with pytest.raises(ForaDoPeriodoError):
        contexto.builder.definir_modelo_semana(date(2026, 12, 7), "a")
    assert contexto.builder.resolver_dia(date(2026, 12, 13)) is None


def test_funcionario_desconhecido(contexto):
    with pytest.raises(ValueError):
        contexto.builder.editar_dia(date(2026, 12, 20), ["nao_existe"])


def test_gerar_intervalo_ciclo(contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.modelos.definir_dia("b", 0, [equipe["bia"]])
    inicio = date(2026, 12, 14)
    fim = date(2027, 1, 3)
    contexto.builder.gerar_intervalo(inicio, fim, ["a", "b"])
    semanas = contexto.builder.semanas_do_intervalo(inicio, fim)
    esperados = ["a", "b", "a"]
    assert len(semanas) == len(esperados)
    for segunda, esperado in zip(semanas, esperados):
        assert contexto.escala.modelo_da_semana(segunda) == esperado
    assert contexto.builder.resolver_dia(date(2026, 12, 14)) == [equipe["ana"]]
    assert contexto.builder.resolver_dia(date(2026, 12, 21)) == [equipe["bia"]]


def test_gerar_substitui_edicoes(contexto, equipe):
    contexto.builder.editar_dia(date(2026, 12, 16), [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), "a")
    assert contexto.escala.obter_dia(date(2026, 12, 16)) is None
    assert contexto.escala.modelo_da_semana(date(2026, 12, 14)) == "a"


def test_gerar_modelo_invalido(contexto):
    with pytest.raises(ValueError):
        contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["z"])
    with pytest.raises(ValueError):
        contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), [])


def test_dias_editaveis(contexto):
    editaveis = contexto.builder.dias_editaveis(date(2026, 12, 10), date(2026, 12, 20))
    assert editaveis[0] == date(2026, 12, 14)
    assert len(editaveis) == 7
