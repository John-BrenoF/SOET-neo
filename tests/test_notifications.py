from datetime import date

from core.notifications import NotificacoesEngine


def montar_modelo(contexto, equipe, sigla, dias_trabalho):
    for dia in range(7):
        nomes = dias_trabalho.get(dia, [])
        contexto.modelos.definir_dia(
            sigla, dia, [equipe[nome] for nome in nomes]
        )


TODOS = ["rodrigo", "marcos", "john", "ana", "bia", "carlos"]
SEG_A_SEX = {0: TODOS, 1: TODOS, 2: TODOS, 3: TODOS, 4: TODOS}
SEM_TER_SAB = {0: TODOS, 2: TODOS, 3: TODOS, 4: TODOS, 6: TODOS}


def test_sem_avisos_com_escala_correta(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    montar_modelo(contexto, equipe, "b", SEM_TER_SAB)
    contexto.builder.gerar_intervalo(
        date(2026, 12, 14), date(2027, 1, 3), ["a", "b", "a"]
    )
    assert NotificacoesEngine(contexto).verificar() == []


def test_aviso_domingos_seguidos_para_feminino(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    contexto.builder.gerar_intervalo(
        date(2026, 12, 14), date(2026, 12, 27), ["a", "a"]
    )
    avisos = NotificacoesEngine(contexto).verificar()
    domingos = [item for item in avisos if item["tipo"] == "Domingos"]
    assert len(domingos) == 2
    assert any("Ana" in item["mensagem"] for item in domingos)
    assert any("Bia" in item["mensagem"] for item in domingos)
    assert not any(
        nome in item["mensagem"]
        for item in domingos
        for nome in ("John", "Marcos", "Rodrigo", "Carlos")
    )
    assert all("20/12" in item["mensagem"] for item in domingos)
    assert all("27/12" in item["mensagem"] for item in domingos)
    assert not any(item["tipo"] == "Folgas" for item in avisos)


def test_aviso_folgas_diferentes_do_esperado(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    montar_modelo(contexto, equipe, "c", {3: TODOS, 4: TODOS, 5: TODOS, 6: TODOS})
    contexto.builder.gerar_intervalo(
        date(2026, 12, 14), date(2026, 12, 27), ["a", "c"]
    )
    avisos = NotificacoesEngine(contexto).verificar()
    folgas = [item for item in avisos if item["tipo"] == "Folgas"]
    assert len(folgas) == 6
    assert all("3 dia(s)" in item["mensagem"] for item in folgas)
    assert all("esperado 2" in item["mensagem"] for item in folgas)
    assert all("21/12/2026" in item["mensagem"] for item in folgas)
    assert not any(item["tipo"] == "Domingos" for item in avisos)


def test_parametros_vem_do_config(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    contexto.config.salvar({"notificacoes": {"folgas_semana": 3}})
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    avisos = NotificacoesEngine(contexto).verificar()
    folgas = [item for item in avisos if item["tipo"] == "Folgas"]
    assert len(folgas) == 6
    assert all("esperado 3" in item["mensagem"] for item in folgas)


def test_domingos_alternados_pode_ser_desativado(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    contexto.config.salvar({"notificacoes": {"domingos_alternados": False}})
    contexto.builder.gerar_intervalo(
        date(2026, 12, 14), date(2026, 12, 27), ["a", "a"]
    )
    avisos = NotificacoesEngine(contexto).verificar()
    assert not any(item["tipo"] == "Domingos" for item in avisos)
    assert not any(item["tipo"] == "Folgas" for item in avisos)


def test_sem_escala_sem_avisos(contexto, equipe):
    assert NotificacoesEngine(contexto).verificar() == []


def test_ignorar_avisos(contexto, equipe):
    montar_modelo(contexto, equipe, "a", SEG_A_SEX)
    contexto.builder.gerar_intervalo(
        date(2026, 12, 14), date(2026, 12, 27), ["a", "a"]
    )
    engine = NotificacoesEngine(contexto)
    avisos = engine.verificar()
    assert avisos
    engine.ignorar([item["mensagem"] for item in avisos])
    assert NotificacoesEngine(contexto).verificar() == []
    contexto.builder.gerar_intervalo(date(2027, 1, 4), date(2027, 1, 10), ["a"])
    anteriores = {item["mensagem"] for item in avisos}
    novos = NotificacoesEngine(contexto).verificar()
    assert novos
    assert all(item["mensagem"] not in anteriores for item in novos)
