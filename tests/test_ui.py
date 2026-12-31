import os
import time
from datetime import date

from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QLabel,
    QMessageBox,
    QScrollArea,
    QWidget,
)

from main import _regras_fixas, aplicar_escala_ui
from ui.about_view import SobreView
from ui.auth import EntrarDialog, pedir_autenticacao
from ui.avatar import gerar_avatar
from ui.data_view import DadosView
from ui.dialogs import (
    AlterarPastasDialog,
    EscolherModeloDialog,
    EsquemaFuncionarioDialog,
    ExportarSemanaDialog,
)
from ui.employees_view import FuncionarioDialog, FuncionariosView
from ui.main_window import MainWindow
from ui.models_view import ModelosView
from ui.notifications_view import NotificacoesView
from ui.rules_view import RegraDialog, RestricoesView
from ui.schedule_view import AgendaView
from ui.settings_view import ESCALAS_UI, ConfiguracoesView
from ui.theme import aplicar_tema


def criar_agenda(contexto, qapp):
    return AgendaView(contexto)


def test_janela_principal(qapp, contexto):
    janela = MainWindow(contexto)
    assert "SOET" in janela.windowTitle()
    assert not janela.windowIcon().isNull()
    assert janela.paginas.count() == 8
    assert len(janela.botoes_nav) == 8
    assert [botao.text() for botao in janela.botoes_nav][3] == "Regras"
    assert [botao.text() for botao in janela.botoes_nav][4] == "Notificações"
    assert all(not botao.icon().isNull() for botao in janela.botoes_nav)
    assert janela.findChild(QLabel, "logoApp") is not None
    assert janela.findChild(QLabel, "marca") is not None
    janela.trocar_pagina(5)
    assert janela.paginas.currentIndex() == 5
    assert janela.botoes_nav[5].isChecked()
    janela.trocar_pagina(6)
    assert janela.paginas.currentIndex() == 6
    janela._atualizar_tudo()
    janela.close()


def test_escala_abre_na_semana_atual(qapp, contexto):
    janela = MainWindow(contexto)
    agenda = janela.agenda
    alvo = agenda.builder.segunda_da_semana(date.today())
    esperada = min(max(alvo, agenda._limite_inicial()), agenda._limite_final())
    assert agenda.semana == esperada
    agenda.semana = agenda._limite_final()
    agenda.atualizar()
    janela.trocar_pagina(2)
    janela.trocar_pagina(0)
    assert agenda.semana == esperada
    assert not agenda.modo_ano
    agenda.botao_ano.setChecked(True)
    assert agenda.modo_ano
    janela.trocar_pagina(0)
    assert not agenda.modo_ano
    assert agenda.semana == esperada
    janela.close()


def test_ficha_funcionario_flutuante(qapp, contexto, equipe):
    vista = FuncionariosView(contexto)
    vista.show()
    qapp.processEvents()
    assert vista.cartao_detalhe.isHidden()
    vista.tabela.itemClicked.emit(vista.tabela.item(0, 0))
    qapp.processEvents()
    quadro = vista.cartao_detalhe
    assert not quadro.isHidden()
    assert quadro.parent() is vista
    assert vista.layout().indexOf(quadro) == -1
    assert vista.detalhe_aberto
    assert abs(quadro.geometry().center().x() - vista.rect().center().x()) <= 1
    assert abs(quadro.geometry().center().y() - vista.rect().center().y()) <= 1
    vista.resize(1100, 760)
    qapp.processEvents()
    assert abs(quadro.geometry().center().x() - vista.rect().center().x()) <= 1
    assert not vista.overlay.isHidden()
    assert vista.overlay_fundo.graphicsEffect() is not None
    assert not vista.overlay_fundo.pixmap().isNull()
    vista.overlay.mousePressEvent(None)
    assert quadro.isHidden()
    assert vista.overlay.isHidden()
    assert not vista.detalhe_aberto
    vista.tabela.itemClicked.emit(vista.tabela.item(1, 0))
    assert not vista.overlay.isHidden()
    vista.close()
    assert vista.overlay.isHidden()


def test_indicador_modelo_na_tabela(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    assert vista.rotulo_modelo_semana.parent() is vista.tabela
    assert vista.rotulo_modelo_semana.text() == "vazia"
    contexto.escala.definir_dia(date(2026, 12, 14), [equipe["ana"]])
    vista.atualizar()
    assert vista.rotulo_modelo_semana.text() == "livre"
    contexto.escala.definir_modelo_semana(date(2026, 12, 14), "b")
    vista.atualizar()
    assert vista.rotulo_modelo_semana.text() == "mod B"


def test_agenda_grade_semanal(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    assert vista.tabela.rowCount() == 6
    assert vista.tabela.columnCount() == 7
    assert vista.tabela.verticalHeaderItem(0).text() == "John"
    assert vista.tabela.horizontalHeaderItem(0).text() == "14/12\nSeg"
    assert vista.tabela.horizontalHeaderItem(6).text() == "20/12\nDom"
    assert "Semana de 14/12/2026" in vista.rotulo_semana.text()
    assert not vista.botao_sem_ant.isEnabled()
    assert vista.botao_sem_prox.isEnabled()
    assert not vista.tabela.isHidden()
    menu = vista._menu_modelos()
    assert len(menu.actions()) == 5
    assert "14/12 – 20/12" in menu.actions()[2].text()
    assert not vista.botao_modelos.icon().isNull()
    assert not vista.botao_gerar.icon().isNull()
    assert not vista.botao_exportar.icon().isNull()


def test_dialogo_exportar_semana(qapp):
    semanas = [date(2026, 12, 14), date(2026, 12, 21), date(2026, 12, 28)]
    dialogo = ExportarSemanaDialog(semanas, 1)
    assert dialogo.combo.count() == 3
    assert dialogo.combo.currentIndex() == 1
    assert dialogo.semana() == date(2026, 12, 21)
    assert dialogo.combo.itemText(0) == "Semana 1 · 14/12/2026 a 20/12/2026"
    botoes = dialogo.findChild(QDialogButtonBox)
    assert botoes.button(QDialogButtonBox.Ok).text() == "Baixar"
    assert botoes.button(QDialogButtonBox.Cancel).text() == "Cancelar"
    vazio = ExportarSemanaDialog([], 0)
    assert vazio.combo.count() == 0


def test_exportar_pergunta_semana(qapp, contexto, equipe, tmp_path, monkeypatch):
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    vista = criar_agenda(contexto, qapp)
    captura = {}

    class DialogoFalso:
        def __init__(self, semanas, indice, parent=None):
            captura["semanas"] = semanas
            captura["indice"] = indice

        def exec(self):
            return True

        def semana(self):
            return captura["semanas"][captura["indice"]]

    monkeypatch.setattr("ui.schedule_view.ExportarSemanaDialog", DialogoFalso)
    monkeypatch.setattr(
        AgendaView, "_pedir_caminho", lambda self, nome: str(tmp_path / nome)
    )
    mensagens = []
    vista.mensagem.connect(mensagens.append)
    vista._exportar()
    assert captura["semanas"][0] == date(2026, 12, 14)
    assert captura["indice"] == 0
    assert (tmp_path / "semana-20261214.xlsx").exists()
    assert any("Planilha exportada" in texto for texto in mensagens)
    vista._semana_proxima()
    vista._exportar()
    assert captura["indice"] == 1
    assert (tmp_path / "semana-20261221.xlsx").exists()


def test_exportar_cancela_semana(qapp, contexto, equipe, monkeypatch):
    vista = criar_agenda(contexto, qapp)

    class DialogoFalso:
        def __init__(self, semanas, indice, parent=None):
            pass

        def exec(self):
            return False

    monkeypatch.setattr("ui.schedule_view.ExportarSemanaDialog", DialogoFalso)
    chamados = []
    monkeypatch.setattr(
        AgendaView, "_pedir_caminho", lambda self, nome: chamados.append(nome)
    )
    vista._exportar()
    assert not chamados


def test_salvar_semana(qapp, contexto, equipe, monkeypatch):
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    vista = criar_agenda(contexto, qapp)
    confirmacoes = []
    monkeypatch.setattr(
        AgendaView,
        "_confirmar",
        lambda self, texto: confirmacoes.append(texto) or True,
    )
    monkeypatch.setattr(AgendaView, "_pedir_modelo", lambda self, pergunta: "b")
    mensagens = []
    vista.mensagem.connect(mensagens.append)
    vista._salvar_semana()
    assert confirmacoes == ["Tem certeza?"]
    pontos = contexto.historico.listar()
    assert len(pontos) == 1
    assert pontos[0]["rotulo"] == "Semana 14/12/2026 a 20/12/2026 · modelo B"
    assert contexto.escala.modelo_da_semana(date(2026, 12, 14)) == "b"
    assert any("Ponto salvo" in texto for texto in mensagens)
    assert vista.rotulo_modelo_semana.text() == "mod B"
    monkeypatch.setattr(AgendaView, "_confirmar", lambda self, texto: False)
    vista._semana_proxima()
    vista._salvar_semana()
    assert len(contexto.historico.listar()) == 1
    monkeypatch.setattr(AgendaView, "_confirmar", lambda self, texto: True)
    monkeypatch.setattr(AgendaView, "_pedir_modelo", lambda self, pergunta: None)
    vista._salvar_semana()
    assert len(contexto.historico.listar()) == 1


def test_salvar_semana_vira_o_modelo(qapp, contexto, equipe, monkeypatch):
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    contexto.escala.definir_dia(date(2026, 12, 14), [equipe["ana"]])
    contexto.escala.definir_dia(date(2026, 12, 19), [equipe["bia"]])
    vista = criar_agenda(contexto, qapp)
    monkeypatch.setattr(AgendaView, "_confirmar", lambda self, texto: True)
    monkeypatch.setattr(AgendaView, "_pedir_modelo", lambda self, pergunta: "c")
    vista._salvar_semana()
    modelo = contexto.modelos.obter("c")
    assert modelo.dias[0] == [equipe["ana"]]
    assert modelo.dias[4] == []
    assert modelo.dias[5] == [equipe["bia"]]
    assert modelo.dias[1] == []
    assert contexto.escala.obter_dia(date(2026, 12, 14)) is None
    assert contexto.escala.modelo_da_semana(date(2026, 12, 14)) == "c"
    assert vista.builder.resolver_dia(date(2026, 12, 19)) == [equipe["bia"]]


def test_dialogo_escolher_modelo(qapp):
    dialogo = EscolherModeloDialog("Qual é esse modelo? A, B, C ou D")
    assert dialogo.sigla() == "a"
    dialogo._radios["c"].setChecked(True)
    assert dialogo.sigla() == "c"


def test_aplicar_modelo_na_semana(qapp, contexto, equipe, monkeypatch):
    contexto.escala.definir_dia(date(2026, 12, 14), [equipe["ana"]])
    contexto.escala.definir_dia(date(2026, 12, 15), [equipe["bia"]])
    contexto.modelos.definir_dia("d", 0, [equipe["john"]])
    vista = criar_agenda(contexto, qapp)
    monkeypatch.setattr(AgendaView, "_pedir_modelo", lambda self, pergunta: "d")
    mensagens = []
    vista.mensagem.connect(mensagens.append)
    vista._aplicar_modelo()
    assert contexto.escala.modelo_da_semana(date(2026, 12, 14)) == "d"
    assert contexto.escala.obter_dia(date(2026, 12, 14)) is None
    assert contexto.escala.obter_dia(date(2026, 12, 15)) is None
    assert vista.builder.resolver_dia(date(2026, 12, 14)) == [equipe["john"]]
    assert vista.rotulo_modelo_semana.text() == "mod D"
    assert any("Modelo D aplicado" in texto for texto in mensagens)
    monkeypatch.setattr(AgendaView, "_pedir_modelo", lambda self, pergunta: None)
    vista._aplicar_modelo()
    assert len(mensagens) == 1


def test_rotulo_estado_semana(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    assert vista.rotulo_modelo_semana.text() == "vazia"
    contexto.escala.definir_dia(date(2026, 12, 14), [equipe["ana"]])
    vista.atualizar()
    assert vista.rotulo_modelo_semana.text() == "livre"
    contexto.escala.definir_modelo_semana(date(2026, 12, 14), "a")
    vista.atualizar()
    assert vista.rotulo_modelo_semana.text() == "mod A"


def test_agenda_clique_altera_funcionario(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    mensagens = []
    vista.mensagem.connect(mensagens.append)
    item = vista.tabela.item(0, 0)
    vista._celula_clicada(item)
    assert contexto.escala.obter_dia(date(2026, 12, 14)) == {
        "trabalham": [equipe["john"]]
    }
    assert any("John" in texto for texto in mensagens)
    vista._celula_clicada(vista.tabela.item(0, 0))
    assert contexto.escala.obter_dia(date(2026, 12, 14)) == {"trabalham": []}


def test_agenda_bloqueia_periodo_anterior(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    assert vista.tabela.columnCount() == 7
    assert vista.semana == date(2026, 12, 14)
    vista.botao_sem_ant.click()
    assert vista.semana == date(2026, 12, 14)
    assert not vista.tabela.isHidden()
    assert contexto.escala.obter_dia(date(2026, 12, 1)) is None


def test_agenda_navega_semanas(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    vista._semana_proxima()
    assert vista.semana == date(2026, 12, 21)
    assert "21/12/2026" in vista.rotulo_semana.text()
    assert vista.tabela.horizontalHeaderItem(0).text() == "21/12\nSeg"
    assert vista.botao_sem_ant.isEnabled()
    vista._semana_anterior()
    assert vista.semana == date(2026, 12, 14)
    vista.semana = date(2030, 12, 23)
    vista.atualizar()
    vista._semana_proxima()
    assert vista.semana == date(2030, 12, 30)
    assert not vista.botao_sem_prox.isEnabled()
    assert "31/12/2030" in vista.rotulo_semana.text()
    assert vista.tabela.columnCount() == 2
    vista.semana = date(2026, 12, 21)
    vista.atualizar()
    vista._semana_anterior()
    assert vista.semana == date(2026, 12, 14)
    assert not vista.botao_sem_ant.isEnabled()


def test_agenda_comeca_na_data_configurada(qapp, contexto):
    dados = contexto.config.ler()
    dados["data_inicio"] = "2026-12-17"
    contexto.config.salvar(dados)
    vista = AgendaView(contexto)
    assert vista.semana == date(2026, 12, 14)
    assert vista.tabela.columnCount() == 4
    assert vista.tabela.horizontalHeaderItem(0).text() == "17/12\nQui"
    assert vista.tabela.horizontalHeaderItem(3).text() == "20/12\nDom"


def test_busca_funcionario(qapp, contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    vista = criar_agenda(contexto, qapp)
    assert vista.quadro_busca.isHidden()
    vista.campo_busca.setText("an")
    assert not vista.quadro_busca.isHidden()
    assert vista.tabela_busca.rowCount() == 1
    assert vista.tabela_busca.item(0, 0).text() == "Ana"
    assert "14/12" in vista.tabela_busca.item(0, 1).text()
    assert "15/12" in vista.tabela_busca.item(0, 2).text()
    assert "de 14/12/2026" in vista.rotulo_busca.text()
    vista._semana_proxima()
    assert "21/12" in vista.rotulo_busca.text()
    vista.campo_busca.setText("")
    assert vista.quadro_busca.isHidden()
    vista.campo_busca.setText("xyz")
    assert vista.tabela_busca.rowCount() == 0
    assert "Nenhum" in vista.rotulo_busca.text()


def test_configuracoes_tema(qapp, contexto):
    mensagens = []
    vista = ConfiguracoesView(contexto, ao_notificar=mensagens.append)
    temas = []
    vista.tema_alterado.connect(temas.append)
    vista.campo_tema.setCurrentIndex(1)
    assert temas == ["claro"]
    assert contexto.config.ler().get("tema") == "claro"
    assert any("claro" in texto for texto in mensagens)
    vista.campo_tema.setCurrentIndex(0)
    assert contexto.config.ler().get("tema") == "escuro"


def test_sobre_minimalista(qapp, contexto):
    vista = SobreView(contexto)
    quadros = [
        filho
        for filho in vista.findChildren(QWidget)
        if isinstance(filho, QFrame) and not isinstance(filho, QLabel)
    ]
    assert quadros == []
    assert vista.findChildren(QWidget, "card") == []
    assert vista.findChild(QLabel, "logoApp") is not None
    assert vista.findChild(QLabel, "marca") is not None
    textos = [rotulo.text() for rotulo in vista.findChildren(QLabel)]
    assert any("LUME-MIT" in texto for texto in textos)
    assert any("John Breno F" in texto for texto in textos)
    assert any("12/01/2027" in texto for texto in textos)
    assert any("Tasmasoft" in texto for texto in textos)


def test_sobre_texto_centralizado(qapp, contexto):
    vista = SobreView(contexto)
    vista.resize(1090, 820)
    vista.show()
    qapp.processEvents()
    marca = next(r for r in vista.findChildren(QLabel) if r.text() == "SOET")
    texto = next(r for r in vista.findChildren(QLabel) if "LUME-MIT" in r.text())
    centro_marca = marca.mapTo(vista, QPoint(0, 0)).x() + marca.width() / 2
    centro_texto = texto.mapTo(vista, QPoint(0, 0)).x() + texto.width() / 2
    assert abs(centro_marca - centro_texto) < 8
    assert texto.height() >= texto.sizeHint().height() - 2


def test_sobre_alinhamento_harmonico(qapp, contexto):
    vista = SobreView(contexto)
    vista.resize(1090, 820)
    vista.show()
    qapp.processEvents()
    marca = next(r for r in vista.findChildren(QLabel) if r.text() == "SOET")
    texto = next(r for r in vista.findChildren(QLabel) if "LUME-MIT" in r.text())
    logo = vista.findChild(QLabel, "logoApp")
    assert marca.alignment() & Qt.AlignCenter
    assert logo.alignment() & Qt.AlignCenter
    assert texto.alignment() == Qt.AlignJustify
    assert texto.maximumWidth() == 720
    assert texto.minimumWidth() == 420
    assert texto.width() <= 720
    versao = next(
        r for r in vista.findChildren(QLabel) if r.text().startswith("v1.0.0")
    )
    topo_bloco = logo.mapTo(vista, QPoint(0, 0)).y()
    base_bloco = versao.mapTo(vista, QPoint(0, 0)).y() + versao.height()
    centro_bloco = (topo_bloco + base_bloco) / 2
    assert abs(centro_bloco - vista.height() / 2) < 40
    assert texto.height() >= texto.sizeHint().height() - 2
    vista.close()


def test_agenda_visao_anual(qapp, contexto, equipe):
    vista = criar_agenda(contexto, qapp)
    vista.botao_ano.setChecked(True)
    assert vista.modo_ano is True
    assert vista.paginas.currentIndex() == 1
    assert vista.grade_ano.count() == 12
    vista.botao_ano.setChecked(False)
    assert vista.paginas.currentIndex() == 0


def test_agenda_modelo_da_semana(qapp, contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    vista = criar_agenda(contexto, qapp)
    menu = vista._menu_modelos()
    submenu = next(acao.menu() for acao in menu.actions() if "14/12" in acao.text())
    acao = next(a for a in submenu.actions() if a.text() == "Modelo a")
    acao.trigger()
    assert contexto.escala.modelo_da_semana(date(2026, 12, 14)) == "a"
    assert vista.builder.resolver_dia(date(2026, 12, 14)) == [equipe["ana"]]


def test_modelos_view_blocos(qapp, contexto, equipe):
    vista = ModelosView(contexto)
    assert list(vista.blocos) == ["a", "b", "c", "d"]
    assert vista.selecionado == "a"
    assert vista.blocos["a"].isChecked()
    assert vista.tabela.rowCount() == 6
    assert vista.tabela.columnCount() == 7
    assert vista.tabela.horizontalHeaderItem(0).text() == "Seg"
    assert vista.tabela.item(0, 0).text() == "F"
    vista.blocos["b"].click()
    assert vista.selecionado == "b"
    assert vista.blocos["b"].isChecked()
    assert not vista.blocos["a"].isChecked()
    vista.tabela.cellClicked.emit(0, 0)
    assert contexto.modelos.obter("b").dias[0] == [equipe["john"]]
    assert vista.tabela.item(0, 0).text() == "T"
    vista.tabela.cellClicked.emit(0, 0)
    assert contexto.modelos.obter("b").dias[0] == []
    assert vista.tabela.item(0, 0).text() == "F"


def test_excluir_modelo(qapp, contexto, equipe, monkeypatch):
    mensagens = []
    vista = ModelosView(contexto, ao_notificar=mensagens.append)
    assert not vista.botao_excluir.icon().isNull()
    funcionario_id = vista.funcionarios_visiveis[0].id
    contexto.modelos.definir_dia("a", 0, [funcionario_id])
    vista.refresh()
    assert vista.tabela.item(0, 0).text() == "T"
    respostas = []
    monkeypatch.setattr(
        "ui.models_view.QMessageBox.question",
        lambda *args, **kwargs: respostas.append(1) or QMessageBox.No,
    )
    vista.botao_excluir.click()
    assert respostas
    assert contexto.modelos.obter("a").dias[0] == [funcionario_id]
    monkeypatch.setattr(
        "ui.models_view.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )
    vista.botao_excluir.click()
    assert contexto.modelos.obter("a").dias == [[] for _ in range(7)]
    assert vista.tabela.item(0, 0).text() == "F"
    assert any("excluído" in texto for texto in mensagens)
    vista.botao_excluir.click()
    assert any("já está vazio" in texto for texto in mensagens)


def test_notificacoes_github_abre_link(qapp, contexto, monkeypatch):
    contexto.github.adicionar_novos(
        [
            {
                "id": "release-1",
                "tipo": "Lançamento",
                "titulo": "Nova versão v2.0.0",
                "url": "https://github.com/a/b/releases/tag/v2.0.0",
                "data": "2026-12-29T18:00:51Z",
            },
            {
                "id": "run-2",
                "tipo": "Deploy",
                "titulo": "build-windows #1 · success",
                "url": "https://github.com/a/b/actions/runs/2",
                "data": "2026-12-29T17:58:52Z",
            },
        ]
    )
    vista = NotificacoesView(contexto)
    assert vista.tabela_github.rowCount() == 2
    assert vista.tabela_github.item(0, 0).text() == "Lançamento"
    assert "v2.0.0" in vista.tabela_github.item(0, 1).text()
    assert vista.tabela_github.item(0, 2).text().startswith("29/12/2026")
    assert "novidade" in vista.resumo_github.text()
    abertas = []
    monkeypatch.setattr(
        "ui.notifications_view.QDesktopServices.openUrl",
        lambda url: abertas.append(url.toString()),
    )
    vista.tabela_github.cellClicked.emit(0, 1)
    assert abertas == ["https://github.com/a/b/releases/tag/v2.0.0"]
    vista.tabela_github.cellClicked.emit(1, 1)
    assert abertas[-1] == "https://github.com/a/b/actions/runs/2"
    contexto.github.limpar()
    vista.refresh()
    assert vista.tabela_github.rowCount() == 0
    assert "Nenhuma novidade" in vista.resumo_github.text()


def test_mainwindow_recebe_novidades_github(qapp, contexto):
    janela = MainWindow(contexto)
    itens = [
        {
            "id": "run-5",
            "tipo": "Deploy",
            "titulo": "build-windows #5 · success",
            "url": "https://github.com/a/b/actions/runs/5",
            "data": "2026-12-29T18:00:51Z",
        }
    ]
    janela._receber_github(itens)
    assert contexto.github.listar()[0]["id"] == "run-5"
    assert janela.notificacoes.tabela_github.rowCount() == 1
    assert "GitHub" in janela.statusBar().currentMessage()
    janela._receber_github(itens)
    assert len(contexto.github.listar()) == 1
    janela.close()


def test_notificacoes_view(qapp, contexto, equipe):
    vista = NotificacoesView(contexto)
    assert vista.tabela.rowCount() == 0
    assert "Nenhum" in vista.resumo.text()
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 27), ["a", "a"])
    vista.refresh()
    assert vista.tabela.rowCount() > 0
    tipos = {
        vista.tabela.item(linha, 0).text()
        for linha in range(vista.tabela.rowCount())
    }
    assert tipos == {"Folgas", "Domingos"}
    avisos = [
        vista.tabela.item(linha, 1).text()
        for linha in range(vista.tabela.rowCount())
    ]
    assert any("Ana" in texto for texto in avisos)
    assert any("esperado 2" in texto for texto in avisos)
    assert "aviso(s)" in vista.resumo.text()


def test_limpar_notificacoes(qapp, contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 27), ["a", "a"])
    vista = NotificacoesView(contexto)
    assert vista.tabela.rowCount() > 0
    limpezas = []
    vista.limpo.connect(limpezas.append)
    vista._limpar()
    assert vista.tabela.rowCount() == 0
    assert "Nenhum" in vista.resumo.text()
    assert limpezas and "limpo" in limpezas[0]
    assert contexto.config.ler().get("notificacoes_ignoradas")
    vista.refresh()
    assert vista.tabela.rowCount() == 0
    contexto.builder.gerar_intervalo(date(2027, 1, 4), date(2027, 1, 10), ["a"])
    vista.refresh()
    assert vista.tabela.rowCount() > 0
    vista._limpar()
    assert vista.tabela.rowCount() == 0


def test_funcionarios_view(qapp, contexto, equipe):
    vista = FuncionariosView(contexto)
    assert vista.tabela.rowCount() == 6
    contexto.funcionarios.adicionar("Novo", "M", ["caixa"])
    vista.refresh()
    assert vista.tabela.rowCount() == 7
    assert vista.tabela.item(4, 0).text() == "Novo"


def test_funcionarios_ordenacao(qapp, contexto, equipe):
    vista = FuncionariosView(contexto)
    nomes_cargo = [
        vista.tabela.item(linha, 0).text()
        for linha in range(vista.tabela.rowCount())
    ]
    assert nomes_cargo == ["John", "Marcos", "Rodrigo", "Ana", "Bia", "Carlos"]
    mudancas = []
    vista.ordenacao_alterada.connect(lambda: mudancas.append(True))
    vista.combo_ordem.setCurrentIndex(1)
    nomes_nome = [
        vista.tabela.item(linha, 0).text()
        for linha in range(vista.tabela.rowCount())
    ]
    assert nomes_nome == ["Ana", "Bia", "Carlos", "John", "Marcos", "Rodrigo"]
    assert contexto.config.ordenacao() == "nome"
    assert contexto.funcionarios.ordem == "nome"
    assert mudancas
    vista.combo_ordem.setCurrentIndex(0)
    assert contexto.config.ordenacao() == "cargo"
    assert contexto.funcionarios.ordem == "cargo"
    assert vista.combo_ordem.currentText() == "Cargo + alfabética"


def test_funcionarios_ficha(qapp, contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2027, 1, 3), ["a"] * 3)
    vista = FuncionariosView(contexto)
    assert vista.cartao_detalhe.isHidden()
    item = vista.tabela.item(0, 0)
    vista.tabela.itemClicked.emit(item)
    assert not vista.cartao_detalhe.isHidden()
    assert vista.rotulo_detalhe_nome.text() == item.text()
    assert vista.rotulo_detalhe_grupo_titulo.text() == "Grupo:"
    assert vista.rotulo_detalhe_sexo_titulo.text() == "Sexo:"
    assert vista.rotulo_detalhe_grupo.text() in (
        "balanca",
        "caixa",
        "entregadores",
    )
    assert vista.rotulo_detalhe_sexo.text() in ("Masculino", "Feminino")
    assert vista.rotulo_detalhe_esquema.text().startswith("semana de ")
    assert len(vista.rotulos_dias) == 7
    assert all(marca.text() in ("T", "F", "—") for marca in vista.rotulos_dias)


def test_esquema_anual_funcionario(qapp, contexto, equipe, monkeypatch):
    for dia in range(7):
        contexto.modelos.definir_dia("a", dia, [equipe["ana"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2026, 12, 20), ["a"])
    vista = criar_agenda(contexto, qapp)
    assert vista.combo_esquema.isHidden()
    assert vista.botao_esquema.isHidden()
    vista.botao_ano.setChecked(True)
    assert not vista.combo_esquema.isHidden()
    assert not vista.botao_esquema.isHidden()
    assert vista.combo_esquema.count() == 6
    dialogo = EsquemaFuncionarioDialog(contexto, equipe["ana"], 2026)
    assert dialogo.tabela.item(11, 13).text() == "T"
    assert dialogo.tabela.item(11, 14).text() == "T"
    assert dialogo.tabela.item(11, 21).text() == "—"
    assert "7" in dialogo.resumo.text()
    chamados = []

    class Falso:
        def __init__(self, ctx, func_id, ano, parent=None):
            chamados.append((func_id, ano))

        def exec(self):
            return True

    monkeypatch.setattr("ui.schedule_view.EsquemaFuncionarioDialog", Falso)
    vista._abrir_esquema()
    assert chamados and chamados[0][1] == 2026
    vista.botao_ano.setChecked(False)
    assert vista.combo_esquema.isHidden()
    assert vista.botao_esquema.isHidden()


def test_dialogo_funcionario(qapp):
    dialogo = FuncionarioDialog()
    dialogo.campo_nome.setText("  ")
    dialogo._aceitar()
    assert dialogo.result() != QDialog.Accepted
    dialogo.campo_nome.setText("Maria")
    dialogo.campo_sexo.setCurrentIndex(2)
    dialogo.campo_grupos.setText("caixa, folga")
    dialogo._aceitar()
    assert dialogo.result() == QDialog.Accepted
    assert dialogo.dados() == {
        "nome": "Maria",
        "sexo": "F",
        "grupos": ["caixa", "folga"],
        "ativo": True,
    }


def test_restricoes_view(qapp, contexto, regras_exemplo):
    vista = RestricoesView(contexto)
    assert vista.tabela.rowCount() == 5
    assert "Folgas por semana" in vista.tabela.item(1, 1).text()
    vista.campo_ano.setValue(2027)
    vista.campo_mes.setCurrentIndex(0)
    vista._validar()
    assert vista.resultados.rowCount() == 0


def test_dialogo_regra(qapp, contexto, regras_exemplo):
    regra = next(
        item for item in contexto.regras.listar() if item.tipo == "cobertura_minima"
    )
    dialogo = RegraDialog(regra)
    assert dialogo.campo_nome.text() == regra.nome
    assert dialogo.campo_grupos.text() == "balanca"
    assert dialogo.spin_minimo.value() == 2
    dialogo.campo_grupos.setText("   ")
    dialogo._aceitar()
    assert dialogo.result() != QDialog.Accepted
    assert "grupo" in dialogo.rotulo_erro.text()
    dialogo.campo_grupos.setText("balanca, caixa, balanca")
    dialogo.spin_minimo.setValue(3)
    dialogo._aceitar()
    assert dialogo.result() == QDialog.Accepted
    assert dialogo.dados()["parametros"] == {
        "grupos": ["balanca", "caixa"],
        "minimo": 3,
    }
    assert dialogo.dados()["tipo"] == "cobertura_minima"


def test_dialogo_minimo_por_grupo_simples(qapp, contexto):
    dialogo = RegraDialog(grupos_sugeridos=["balanca", "caixa"])
    assert dialogo.campo_grupos.completer() is not None
    dialogo.campo_grupos.setText("balanca, caixa")
    dialogo.spin_minimo.setValue(2)
    dialogo._aceitar()
    assert dialogo.result() == QDialog.Accepted
    dados = dialogo.dados()
    assert dados["tipo"] == "cobertura_minima"
    assert dados["parametros"] == {"grupos": ["balanca", "caixa"], "minimo": 2}
    assert dados["nome"] == "Mínimo 2 trabalhando"
    assert dados["ativo"] is True
    assert dados["filtros"] == {}


def test_regras_fixas_semeadas_na_abertura(qapp, contexto):
    _regras_fixas(contexto)
    _regras_fixas(contexto)
    regras = contexto.regras.listar()
    assert len(regras) == 3
    por_tipo = {item.tipo: item for item in regras}
    assert por_tipo["folga_semanal"].parametros == {"dias": 2}
    assert por_tipo["folga_domingo_mensal"].parametros == {"minimo": 1}
    assert por_tipo["domingo_alternado"].filtros == {"sexo": "F"}


def test_regras_fixas_nao_editaveis_nem_removiveis(
    qapp, contexto, regras_exemplo, monkeypatch
):
    chamadas = []
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao",
        lambda *args, **kwargs: chamadas.append(1) or True,
    )
    mensagens = []
    vista = RestricoesView(contexto, ao_notificar=mensagens.append)
    linha_fixa = next(
        linha
        for linha in range(vista.tabela.rowCount())
        if "Folgas por semana" in vista.tabela.item(linha, 1).text()
    )
    vista.tabela.selectRow(linha_fixa)
    vista._editar()
    vista._remover()
    assert chamadas == []
    assert any("fixa" in texto and "editada" in texto for texto in mensagens)
    assert any("fixa" in texto and "removida" in texto for texto in mensagens)
    assert len(contexto.regras.listar()) == 5
    linha_maxima = next(
        linha
        for linha in range(vista.tabela.rowCount())
        if "Máximo folgando" in vista.tabela.item(linha, 1).text()
    )
    vista.tabela.selectRow(linha_maxima)
    vista._editar()
    assert any("Somente o mínimo" in texto for texto in mensagens)
    assert chamadas == []


def test_adicionar_regra_varios_grupos(qapp, contexto, monkeypatch):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )

    class DialogoFalso:
        def __init__(self, regra=None, parent=None, grupos_sugeridos=None):
            pass

        def exec(self):
            return True

        def dados(self):
            return {
                "nome": "Cobertura",
                "tipo": "cobertura_minima",
                "ativo": True,
                "parametros": {"grupos": ["balanca", "caixa"], "minimo": 2},
                "filtros": {},
            }

    monkeypatch.setattr("ui.rules_view.RegraDialog", DialogoFalso)
    mensagens = []
    vista = RestricoesView(contexto, ao_notificar=mensagens.append)
    vista._adicionar()
    regras = contexto.regras.listar()
    assert len(regras) == 2
    assert {item.parametros["grupo"] for item in regras} == {"balanca", "caixa"}
    assert all(item.parametros["minimo"] == 2 for item in regras)
    assert {item.nome for item in regras} == {
        "Cobertura (balanca)",
        "Cobertura (caixa)",
    }
    assert any("2 regras" in texto for texto in mensagens)
    cru = (contexto.diretorio_dados / "regras.json").read_text(encoding="utf-8")
    assert "balanca" in cru and "caixa" in cru


def test_dados_view(qapp, contexto, equipe):
    mensagens = []
    vista = DadosView(contexto, ao_notificar=mensagens.append)
    assert "Funcionários ativos: 6" in vista.rotulo_funcionarios.text()
    vista._exportar_dados()
    assert "funcionarios.json" in contexto.transfer.disponiveis()
    assert any("exportado" in texto for texto in mensagens)


def test_dados_historico(qapp, contexto, equipe, monkeypatch):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    contexto.historico.salvar("Semana 14/12/2026 a 20/12/2026")
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Ana Alterada"})
    mensagens = []
    vista = DadosView(contexto, ao_notificar=mensagens.append)
    assert vista.tabela_historico.rowCount() == 1
    assert "Semana 14/12/2026" in vista.tabela_historico.item(0, 0).text()
    vista.tabela_historico.selectRow(0)
    confirmacoes = []
    monkeypatch.setattr(
        DadosView,
        "_confirmar",
        lambda self, texto: confirmacoes.append(texto) or True,
    )
    emitidos = []
    vista.dados_importados.connect(lambda: emitidos.append(True))
    vista._voltar_historico()
    assert confirmacoes == ["Deseja voltar para um ponto antigo?"]
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana"
    assert emitidos
    assert any("restaurado" in texto for texto in mensagens)
    monkeypatch.setattr(DadosView, "_confirmar", lambda self, texto: False)
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Outro Nome"})
    vista._voltar_historico()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Outro Nome"


def test_pagina_dados_sem_rolagem_desnecessaria(qapp, contexto):
    contexto.funcionarios.adicionar("Ana Castro", "F", ["caixa"])
    contexto.transfer.exportar()
    for i in range(6):
        contexto.historico.salvar(f"Semana {i + 1} de um ponto bem longo para forcar")
    vista = DadosView(contexto)
    vista.resize(980, 620)
    vista.show()
    qapp.processEvents()
    assert isinstance(vista.rolagem, QScrollArea)
    assert vista.rolagem.widgetResizable()
    for tabela in (vista.tabela_arquivos, vista.tabela_historico):
        assert not tabela.horizontalScrollBar().isVisible()
        assert tabela.horizontalHeader().length() <= tabela.viewport().width()
        necessaria = (
            tabela.horizontalHeader().height()
            + tabela.verticalHeader().length()
            + 2 * tabela.frameWidth()
        )
        assert tabela.geometry().height() == necessaria
    vista.close()


def test_criar_conta_offline(qapp, contexto, monkeypatch):
    monkeypatch.setattr("core.auth.time.sleep", lambda segundos: None)
    mensagens = []
    vista = ConfiguracoesView(contexto, ao_notificar=mensagens.append)
    assert "Nenhuma conta" in vista.rotulo_conta.text()
    assert vista.campo_conta_nome.isHidden() is False
    assert vista.botao_conta.isHidden() is False
    assert vista.botao_trocar_senha.isHidden()
    vista._salvar_conta()
    assert "Informe" in vista.rotulo_conta_erro.text()
    assert not contexto.conta.criada()
    vista.campo_conta_nome.setText("joao")
    vista.campo_conta_senha.setText("senha-secreta")
    vista._salvar_conta()
    assert contexto.conta.criada()
    assert contexto.conta.usuario() == "joao"
    assert "joao" in vista.rotulo_conta.text()
    assert vista.campo_conta_nome.isHidden()
    assert vista.campo_conta_senha.isHidden()
    assert vista.botao_conta.isHidden()
    assert vista.botao_trocar_senha.isHidden() is False
    assert any("Conta criada" in texto for texto in mensagens)
    cru = (contexto.diretorio_dados / "conta.json").read_text(encoding="utf-8")
    assert "senha-secreta" not in cru
    vista.refresh()
    assert "joao" in vista.rotulo_conta.text()


def _esperar_barra(dialogo, limite=8.0):
    inicio = time.time()
    while not dialogo.progresso.isHidden() and time.time() - inicio < limite:
        QTest.qWait(20)
    assert dialogo.progresso.isHidden()


def test_dialogo_entrada_valida_senha(qapp, contexto, monkeypatch):
    sleeps = []
    monkeypatch.setattr("core.auth.time.sleep", sleeps.append)
    monkeypatch.setattr("core.auth.ITERACOES", 1000)
    contexto.conta.criar("joao", "senha-secreta")
    dialogo = EntrarDialog(contexto)
    assert dialogo.campo_usuario.text() == "joao"
    assert dialogo.progresso.isHidden()
    dialogo.campo_senha.setText("errada")
    dialogo._aceitar()
    assert not dialogo.progresso.isHidden()
    assert not dialogo.botao_entrar.isEnabled()
    assert not dialogo.botao_cancelar.isEnabled()
    assert not dialogo.campo_senha.isEnabled()
    assert dialogo.botao_entrar.text() == "Verificando..."
    _esperar_barra(dialogo)
    assert sleeps == [2.0]
    assert "incorretos" in dialogo.rotulo_erro.text()
    assert dialogo.botao_entrar.isEnabled()
    assert dialogo.botao_cancelar.isEnabled()
    assert dialogo.result() != QDialog.Accepted
    dialogo.campo_senha.setText("senha-secreta")
    dialogo._aceitar()
    assert not dialogo.progresso.isHidden()
    _esperar_barra(dialogo)
    assert sleeps == [2.0, 2.0]
    assert dialogo.result() == QDialog.Accepted


def test_barra_de_carregamento_no_trocar_senha(qapp, contexto, monkeypatch):
    sleeps = []
    monkeypatch.setattr("core.auth.time.sleep", sleeps.append)
    monkeypatch.setattr("core.auth.ITERACOES", 1000)
    contexto.conta.criar("joao", "senha-antiga")
    from ui.auth import TrocarSenhaDialog

    dialogo = TrocarSenhaDialog(contexto)
    dialogo.campo_nova.setText("")
    dialogo._salvar()
    assert "Informe a nova senha" in dialogo.rotulo_erro.text()
    assert dialogo.progresso.isHidden()
    dialogo.campo_atual.setText("senha-antiga")
    dialogo.campo_nova.setText("senha-nova")
    dialogo.campo_confirmar.setText("diferente")
    dialogo._salvar()
    assert "não confere" in dialogo.rotulo_erro.text()
    assert dialogo.progresso.isHidden()
    dialogo.campo_confirmar.setText("senha-nova")
    dialogo._salvar()
    assert not dialogo.progresso.isHidden()
    assert not dialogo.botao_salvar.isEnabled()
    assert dialogo.botao_salvar.text() == "Verificando..."
    _esperar_barra(dialogo)
    assert sleeps == [2.0]
    assert dialogo.result() == QDialog.Accepted
    assert contexto.conta.verificar("joao", "senha-nova")
    assert sleeps == [2.0, 2.0]


def test_acao_sem_conta_mostra_aviso(qapp, contexto, monkeypatch):
    avisos = []
    monkeypatch.setattr(
        "ui.auth.QMessageBox.warning", lambda *args: avisos.append(args[1:])
    )
    assert pedir_autenticacao(contexto) is False
    assert avisos and "Configurações" in avisos[0][1]


def test_acoes_sensiveis_exigem_login(qapp, contexto, equipe, monkeypatch):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: False
    )
    funcionarios = FuncionariosView(contexto)
    funcionarios.tabela.selectRow(0)
    funcionarios._remover()
    assert len(contexto.funcionarios.listar()) == 6
    restricoes = RestricoesView(contexto)
    restricoes._adicionar()
    assert contexto.regras.listar() == []
    contexto.historico.salvar("Ponto de teste")
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Ana Mudou"})
    dados = DadosView(contexto)
    dados.tabela_historico.selectRow(0)
    dados._voltar_historico()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana Mudou"
    contexto.transfer.exportar()
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Ana Import"})
    dados._importar_dados()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana Import"


def test_acoes_sensiveis_com_login_executam(qapp, contexto, equipe, monkeypatch):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    monkeypatch.setattr(
        "ui.data_view.QMessageBox.question", lambda *args, **kwargs: QMessageBox.Yes
    )

    class RegraFalsa:
        def __init__(self, regra=None, parent=None, grupos_sugeridos=None):
            pass

        def exec(self):
            return True

        def dados(self):
            return {
                "nome": "Nova regra",
                "tipo": "folga_semanal",
                "ativo": True,
                "parametros": {"dias": 2},
                "filtros": {},
            }

    monkeypatch.setattr("ui.rules_view.RegraDialog", RegraFalsa)
    funcionarios = FuncionariosView(contexto)
    funcionarios.tabela.selectRow(0)
    alvo = contexto.funcionarios.listar()[0]
    funcionarios._remover()
    assert alvo.id not in [item.id for item in contexto.funcionarios.listar()]
    restricoes = RestricoesView(contexto)
    restricoes._adicionar()
    assert len(contexto.regras.listar()) == 1
    contexto.historico.salvar("Ponto de teste")
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Ana Depois"})
    dados = DadosView(contexto)
    dados.tabela_historico.selectRow(0)
    dados._voltar_historico()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana"
    contexto.transfer.exportar()
    contexto.funcionarios.atualizar(equipe["ana"], {"nome": "Ana Export"})
    dados._importar_dados()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana"


def test_alterar_pastas_pede_login(qapp, contexto, monkeypatch):
    mensagens = []
    vista = ConfiguracoesView(contexto, ao_notificar=mensagens.append)
    chamados = []
    monkeypatch.setattr(
        "ui.settings_view.salvar_pastas", lambda *args: chamados.append(args)
    )
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: False
    )
    vista._alterar_pastas()
    assert chamados == []

    class DialogoFalso:
        def __init__(self, *args, **kwargs):
            pass

        def exec(self):
            return True

        def pastas(self):
            return ("/novo/dados", "/novo/transfer")

    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    monkeypatch.setattr(
        "ui.settings_view.AlterarPastasDialog", DialogoFalso
    )
    vista._alterar_pastas()
    assert chamados == [("/novo/dados", "/novo/transfer")]
    assert any("reinicie" in texto for texto in mensagens)


def test_dialogo_alterar_pastas(qapp, contexto):
    dialogo = AlterarPastasDialog(
        contexto.diretorio_dados, contexto.diretorio_transferencia
    )
    assert dialogo.campo_dados.text() == str(contexto.diretorio_dados)
    assert dialogo.campo_transferencia.text() == str(
        contexto.diretorio_transferencia
    )
    dialogo.campo_dados.setText("/tmp/novos-dados")
    dialogo.campo_transferencia.setText("/tmp/nova-transfer")
    assert dialogo.pastas() == ("/tmp/novos-dados", "/tmp/nova-transfer")


def test_avatar_gerado_pelo_nome(qapp):
    primeiro = gerar_avatar("Ana Castro", 48)
    repetido = gerar_avatar("Ana Castro", 48)
    outro = gerar_avatar("Joao Souza", 48)
    assert not primeiro.isNull()
    assert primeiro.width() == 48
    assert primeiro.height() == 48
    assert primeiro.toImage() == repetido.toImage()
    assert primeiro.toImage() != outro.toImage()
    assert gerar_avatar("", 48).width() == 48


def _foto_temporaria(tmp_path, nome="origem"):
    caminho = tmp_path / f"{nome}.png"
    gerar_avatar(nome, 40).save(str(caminho))
    return caminho


def test_foto_da_conta_no_dialogo_de_entrada(qapp, contexto, tmp_path):
    contexto.conta.criar("joao", "senha-secreta")
    sem_foto = EntrarDialog(contexto)
    assert not sem_foto.foto_login.pixmap().isNull()
    assert (
        sem_foto.foto_login.pixmap().toImage()
        == gerar_avatar("joao", 64).toImage()
    )
    origem = _foto_temporaria(tmp_path, "foto-escolhida")
    contexto.conta.definir_foto(str(origem))
    com_foto = EntrarDialog(contexto)
    assert com_foto.foto_login.pixmap().width() == 64
    assert (
        com_foto.foto_login.pixmap().toImage()
        != gerar_avatar("joao", 64).toImage()
    )


def test_botao_foto_da_conta(qapp, contexto, tmp_path, monkeypatch):
    monkeypatch.setattr("core.auth.time.sleep", lambda segundos: None)
    contexto.conta.criar("joao", "senha-secreta")
    origem = _foto_temporaria(tmp_path, "conta-foto")
    monkeypatch.setattr(
        "ui.photo.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(origem), "Imagens"),
    )
    mensagens = []
    vista = ConfiguracoesView(contexto, ao_notificar=mensagens.append)
    vista._trocar_foto()
    assert contexto.conta.foto().endswith("foto_conta.png")
    assert (contexto.diretorio_dados / "foto_conta.png").exists()
    assert (
        vista.foto_conta.pixmap().toImage() != gerar_avatar("joao", 48).toImage()
    )
    assert any("Foto" in texto for texto in mensagens)


def test_botao_foto_do_funcionario(qapp, contexto, equipe, tmp_path, monkeypatch):
    vista = FuncionariosView(contexto)
    vista.show()
    qapp.processEvents()
    vista.tabela.itemClicked.emit(vista.tabela.item(0, 0))
    qapp.processEvents()
    id_ficha = vista._detalhe_id
    antes = vista.foto_detalhe.pixmap().toImage()
    origem = _foto_temporaria(tmp_path, "func-foto")
    monkeypatch.setattr(
        "ui.photo.QFileDialog.getOpenFileName",
        lambda *args, **kwargs: (str(origem), "Imagens"),
    )
    chamadas = []
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao",
        lambda *args, **kwargs: chamadas.append(1) or False,
    )
    vista.botao_foto_detalhe.click()
    assert chamadas
    assert contexto.funcionarios.obter(id_ficha).foto == ""
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    vista.botao_foto_detalhe.click()
    funcionario = contexto.funcionarios.obter(id_ficha)
    assert funcionario.foto.endswith(f"{id_ficha}.png")
    assert os.path.exists(funcionario.foto)
    assert vista.foto_detalhe.pixmap().toImage() != antes
    assert not vista.foto_detalhe.pixmap().isNull()
    vista.close()


def test_cartao_conta_sem_texto_vazado(qapp, contexto, monkeypatch):
    monkeypatch.setattr("core.auth.time.sleep", lambda segundos: None)
    vista = ConfiguracoesView(contexto)
    vista.resize(700, 500)
    vista.show()
    qapp.processEvents()
    assert vista.rotulo_conta.wordWrap()
    canto = vista.rotulo_conta.mapTo(vista, QPoint(0, 0)).x()
    assert canto + vista.rotulo_conta.width() <= vista.width()
    assert vista.foto_conta.isHidden()
    assert vista.botao_foto_conta.isHidden()
    contexto.conta.criar("joao", "senha-secreta")
    vista._atualizar_conta()
    assert not vista.foto_conta.isHidden()
    assert not vista.foto_conta.pixmap().isNull()
    assert vista.foto_conta.pixmap().width() == 48
    assert not vista.botao_foto_conta.isHidden()
    assert vista.rotulo_conta.text() == "Conta: joao"
    vista.close()


def test_ficha_com_editar_e_remover(qapp, contexto, equipe, monkeypatch):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    vista = FuncionariosView(contexto)
    vista.show()
    qapp.processEvents()
    vista.tabela.itemClicked.emit(vista.tabela.item(0, 0))
    qapp.processEvents()
    assert not vista.cartao_detalhe.isHidden()
    assert not vista.botao_editar_detalhe.isHidden()
    assert not vista.botao_remover_detalhe.isHidden()
    assert not vista.botao_foto_detalhe.isHidden()
    assert not vista.botao_editar_detalhe.icon().isNull()
    assert not vista.botao_remover_detalhe.icon().isNull()
    assert not vista.botao_foto_detalhe.icon().isNull()
    assert not vista.foto_detalhe.pixmap().isNull()

    class DialogoFalso:
        def __init__(self, funcionario=None, parent=None):
            self.funcionario = funcionario

        def exec(self):
            return True

        def dados(self):
            return {
                "nome": "Ana Editada" if self.funcionario else "Novo Nome",
                "sexo": "F",
                "grupos": ["caixa"],
                "ativo": True,
            }

    monkeypatch.setattr("ui.employees_view.FuncionarioDialog", DialogoFalso)
    monkeypatch.setattr(
        "ui.employees_view.QMessageBox.question",
        lambda *args, **kwargs: QMessageBox.Yes,
    )
    id_ficha = vista._detalhe_id
    vista.botao_editar_detalhe.click()
    assert contexto.funcionarios.obter(id_ficha).nome == "Ana Editada"
    assert not vista.cartao_detalhe.isHidden()
    assert vista.rotulo_detalhe_nome.text() == "Ana Editada"
    total = len(contexto.funcionarios.listar())
    vista.botao_remover_detalhe.click()
    assert len(contexto.funcionarios.listar()) == total - 1
    assert contexto.funcionarios.obter(id_ficha) is None
    assert vista.cartao_detalhe.isHidden()
    vista.close()


def test_adicionar_e_editar_funcionario_pedem_login(
    qapp, contexto, equipe, monkeypatch
):
    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: False
    )
    vista = FuncionariosView(contexto)
    vista._adicionar()
    assert len(contexto.funcionarios.listar()) == 6
    vista.tabela.selectRow(0)
    vista._editar()
    assert contexto.funcionarios.obter(equipe["ana"]).nome == "Ana"

    class DialogoFalso:
        def __init__(self, funcionario=None, parent=None):
            self.funcionario = funcionario

        def exec(self):
            return True

        def dados(self):
            return {
                "nome": "Ana Editada" if self.funcionario else "Novo Nome",
                "sexo": "F",
                "grupos": ["caixa"],
                "ativo": True,
            }

    monkeypatch.setattr(
        "ui.auth.pedir_autenticacao", lambda *args, **kwargs: True
    )
    monkeypatch.setattr("ui.employees_view.FuncionarioDialog", DialogoFalso)
    vista._adicionar()
    nomes = [item.nome for item in contexto.funcionarios.listar()]
    assert "Novo Nome" in nomes
    assert len(contexto.funcionarios.listar()) == 7
    linha_ana = next(
        linha
        for linha in range(vista.tabela.rowCount())
        if vista.tabela.item(linha, 0).text() == "Ana"
    )
    vista.tabela.selectRow(linha_ana)
    vista._editar()
    nomes = [item.nome for item in contexto.funcionarios.listar()]
    assert "Ana Editada" in nomes
    assert "Ana" not in nomes


def test_configuracoes_no_fundo_da_barra(qapp, contexto):
    janela = MainWindow(contexto)
    lateral = janela.findChild(QFrame, "sidebar").layout()
    indice_config = lateral.indexOf(janela.botoes_nav[6])
    assert indice_config >= 0
    for indice, botao_nav in enumerate(janela.botoes_nav):
        if indice != 6:
            assert lateral.indexOf(botao_nav) < indice_config
    assert indice_config == lateral.count() - 2
    janela.trocar_pagina(6)
    assert janela.paginas.currentIndex() == 6
    assert janela.botoes_nav[6].isChecked()
    janela.close()


def test_sobre_link_clicavel(qapp, contexto):
    vista = SobreView(contexto)
    texto = next(r for r in vista.findChildren(QLabel) if "LUME-MIT" in r.text())
    assert texto.textFormat() == Qt.RichText
    assert texto.openExternalLinks()
    assert '<a href="https://github.com/John-BrenoF">' in texto.text()
    assert texto.text().count("<p>") >= 4


def test_icone_nos_cards_de_modelo(qapp, contexto, equipe):
    vista = ModelosView(contexto)
    assert set(vista.icones_bloco) == {"a", "b", "c", "d"}
    for bloco_icone in vista.icones_bloco.values():
        assert not bloco_icone.pixmap().isNull()
    antes = vista.icones_bloco["a"].pixmap().toImage()
    aplicar_tema(qapp, "claro")
    try:
        vista.atualizar_icones()
        assert vista.icones_bloco["a"].pixmap().toImage() != antes
    finally:
        aplicar_tema(qapp, "escuro")


def test_escala_da_interface(qapp, contexto):
    mensagens = []
    vista = ConfiguracoesView(contexto, ao_notificar=mensagens.append)
    assert vista.campo_escala.count() == len(ESCALAS_UI)
    assert vista.campo_escala.currentData() == 1.0
    vista.campo_escala.setCurrentIndex(ESCALAS_UI.index(1.25))
    assert contexto.config.ler().get("escala_ui") == 1.25
    assert any("125%" in texto for texto in mensagens)
    contexto.config.salvar({**contexto.config.ler(), "escala_ui": 0.9})
    vista.refresh()
    assert vista.campo_escala.currentData() == 0.9


def test_escala_ui_no_ambiente():
    aplicar_escala_ui({"escala_ui": 1.25})
    assert os.environ.get("QT_SCALE_FACTOR") == "1.25"
    aplicar_escala_ui({})
    assert "QT_SCALE_FACTOR" not in os.environ
    aplicar_escala_ui({"escala_ui": "invalida"})
    assert "QT_SCALE_FACTOR" not in os.environ


def test_nav_ativa_tem_texto_e_icone_verdes(qapp, contexto):
    from ui.theme import aplicar_tema

    janela = MainWindow(contexto)
    janela.show()
    qapp.processEvents()
    aplicar_tema(qapp, "claro")
    janela._trocar_tema("claro")
    janela.trocar_pagina(0)
    folha = qapp.styleSheet()
    assert "#d6e4da" in folha
    assert "#1a5c32" in folha
    assert "border-left" not in folha
    cabecalho = janela.agenda.tabela.verticalHeader().styleSheet()
    assert "#f3f4f6" in cabecalho
    assert "#d1d5db" not in cabecalho
    icone_ativo = janela.botoes_nav[0].icon().pixmap(18, 18).toImage()
    janela.trocar_pagina(1)
    icone_inativo = janela.botoes_nav[0].icon().pixmap(18, 18).toImage()
    assert icone_ativo != icone_inativo
    janela._trocar_tema("escuro")
    janela.close()


def test_intervalo_github_um_minuto():
    from ui.main_window import INTERVALO_GITHUB_MS

    assert INTERVALO_GITHUB_MS == 60_000


def test_icone_notificacoes_vermelho_e_verde(qapp, contexto, monkeypatch):
    from ui.main_window import ITENS_NAVEGACAO

    indice = next(
        i for i, item in enumerate(ITENS_NAVEGACAO) if item[1] == "notificacoes"
    )
    janela = MainWindow(contexto)
    janela.show()
    qapp.processEvents()
    botao = janela.botoes_nav[indice]
    padrao = botao.icon().pixmap(18, 18).toImage()
    janela._receber_github(
        [
            {
                "id": "release-9",
                "tipo": "Lançamento",
                "titulo": "Nova versão v9.0.0",
                "url": "https://github.com/a/b/releases/tag/v9.0.0",
                "data": "2026-12-29T18:00:51Z",
            }
        ]
    )
    verde = botao.icon().pixmap(18, 18).toImage()
    assert verde != padrao
    monkeypatch.setattr(
        "ui.main_window.NotificacoesEngine.verificar",
        lambda self: [{"tipo": "folga_semanal", "mensagem": "aviso"}],
    )
    janela._atualizar_nav()
    vermelho = botao.icon().pixmap(18, 18).toImage()
    assert vermelho != verde
    assert vermelho != padrao
    monkeypatch.setattr(
        "ui.main_window.NotificacoesEngine.verificar", lambda self: []
    )
    contexto.github.limpar()
    janela._atualizar_nav()
    assert botao.icon().pixmap(18, 18).toImage() == padrao
    janela.close()


def test_icones_dos_botoes(qapp, contexto, equipe):
    janela = MainWindow(contexto)
    botoes = (
        janela.agenda.botao_salvar,
        janela.agenda.botao_gerar,
        janela.agenda.botao_sem_ant,
        janela.funcionarios.botao_adicionar,
        janela.restricoes.botao_remover,
        janela.notificacoes.botao_limpar,
        janela.dados.botao_importar,
        janela.configuracoes.botoes_abrir[0],
    )
    assert all(not botao.icon().isNull() for botao in botoes)
    aplicar_tema(qapp, "claro")
    try:
        janela._trocar_tema("claro")
        assert all(not botao.icon().isNull() for botao in botoes)
    finally:
        janela._trocar_tema("escuro")
    janela.close()
