from datetime import date

from conftest import FIM_TESTE, INICIO_TESTE, montar_folgas, resolver_de
from core.rules_engine import RegrasEngine
from core.rules_store import validar_regra


def tipos(violacoes):
    return sorted({violacao.tipo for violacao in violacoes})


def test_escala_conforme_sem_ocorrencias(contexto, equipe, regras_exemplo, escala_conforme):
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(INICIO_TESTE, FIM_TESTE, escala_conforme)
    assert violacoes == []


def test_sem_regras_sem_ocorrencias(contexto, equipe, escala_conforme):
    engine = RegrasEngine([], contexto.funcionarios.listar())
    assert engine.validar_intervalo(INICIO_TESTE, FIM_TESTE, escala_conforme) == []


def test_cobertura_minima_violada(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"marcos": {"2027-01-05": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert tipos(violacoes) == ["cobertura_minima"]
    assert violacoes[0].data == "2027-01-05"
    assert "balanca" in violacoes[0].mensagem


def test_entregadores_nao_folgam_juntos(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"carlos": {"2027-01-03": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert tipos(violacoes) == ["folga_simultanea_maxima"]
    assert violacoes[0].data == "2027-01-03"
    assert "Bia" in violacoes[0].mensagem and "Carlos" in violacoes[0].mensagem


def test_folga_semanal_minima(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"john": {"2027-01-09": False}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert tipos(violacoes) == ["folga_semanal"]
    assert violacoes[0].data == "2027-01-04"
    assert "John" in violacoes[0].mensagem


def test_folga_de_domingo_mensal(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"john": {"2027-01-24": False, "2027-01-20": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert tipos(violacoes) == ["folga_domingo_mensal"]
    assert violacoes[0].data == "2027-01-03"
    assert "John" in violacoes[0].mensagem


def test_domingos_alternados_mulheres(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"ana": {"2027-01-17": False, "2027-01-16": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert tipos(violacoes) == ["domingo_alternado"]
    assert len(violacoes) == 2
    assert all(violacao.funcionario_id == equipe["ana"] for violacao in violacoes)
    assert [violacao.data for violacao in violacoes] == ["2027-01-17", "2027-01-24"]


def test_domingo_alternado_ignora_homens(contexto, equipe, regras_exemplo):
    folgas = montar_folgas({"rodrigo": {"2027-01-03": False, "2027-01-10": False}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert "domingo_alternado" not in tipos(violacoes)


def test_dias_folga_da_alternada(contexto, equipe):
    contexto.regras.adicionar(
        "domingo_alternado",
        "alternadas com 2 folgas",
        {"dias_folga": 3},
        {"sexo": "F"},
    )
    folgas = montar_folgas()
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert violacoes
    assert all(violacao.tipo == "domingo_alternado" for violacao in violacoes)
    assert any(
        violacao.funcionario_id == equipe["ana"] and "semana" in violacao.mensagem
        for violacao in violacoes
    )


def test_dias_nao_agendados_sao_ignorados(contexto, equipe, regras_exemplo):
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        date(2026, 12, 14), date(2026, 12, 20), lambda dia: None
    )
    assert violacoes == []


def test_funcionario_inativo_ignorado(contexto, equipe, regras_exemplo):
    contexto.funcionarios.atualizar(equipe["ana"], {"ativo": False})
    folgas = montar_folgas({"ana": {"2027-01-17": False, "2027-01-16": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert violacoes == []


def test_regra_inativa_ignorada(contexto, equipe, regras_exemplo):
    contexto.regras.atualizar(regras_exemplo[3].id, {"ativo": False})
    folgas = montar_folgas({"marcos": {"2027-01-05": True}})
    engine = RegrasEngine(contexto.regras.listar(), contexto.funcionarios.listar())
    violacoes = engine.validar_intervalo(
        INICIO_TESTE, FIM_TESTE, resolver_de(equipe, folgas)
    )
    assert violacoes == []


def test_validar_parametros_regra():
    import pytest

    with pytest.raises(ValueError):
        validar_regra("tipo_invalido", {})
    with pytest.raises(ValueError):
        validar_regra("cobertura_minima", {"grupo": "g"})
    with pytest.raises(ValueError):
        validar_regra("cobertura_minima", {"grupo": "g", "minimo": -1})
    with pytest.raises(ValueError):
        validar_regra("folga_semanal", {"dias": 99})
    with pytest.raises(ValueError):
        validar_regra("folga_simultanea_maxima", {"grupo": "g", "maximo_folgas": -2})
    validar_regra("cobertura_minima", {"grupo": "g", "minimo": 2})
    validar_regra("domingo_alternado", {})


def test_store_regras(contexto):
    regra = contexto.regras.adicionar(
        "cobertura_minima", "mínimo", {"grupo": "g", "minimo": 2}
    )
    assert contexto.regras.listar()[0].nome == "mínimo"
    contexto.regras.atualizar(regra.id, {"nome": "outro", "ativo": False})
    atualizada = contexto.regras.obter(regra.id)
    assert atualizada.nome == "outro"
    assert atualizada.ativo is False
    contexto.regras.remover(regra.id)
    assert contexto.regras.listar() == []
    import pytest

    with pytest.raises(ValueError):
        contexto.regras.adicionar("regra_ruim", "x", {})
    with pytest.raises(KeyError):
        contexto.regras.remover("inexistente")
