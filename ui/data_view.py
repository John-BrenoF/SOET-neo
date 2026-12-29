from calendar import monthrange
from datetime import date, datetime
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QHeaderView,
    QMessageBox,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.excel_exporter import ExportadorExcel
from core.models import MESES_NOMES
from ui import auth
from ui.icons import aplicar_icone
from ui.widgets import botao, cartao, rotulo


class DadosView(QWidget):
    dados_importados = Signal()

    def __init__(self, contexto, ao_notificar=None, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ao_notificar = ao_notificar or (lambda texto: None)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        self.rolagem = QScrollArea()
        self.rolagem.setObjectName("rolagemDados")
        self.rolagem.setWidgetResizable(True)
        self.rolagem.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.rolagem.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        conteudo = QWidget()
        pagina = QVBoxLayout(conteudo)
        pagina.setContentsMargins(16, 14, 16, 14)
        pagina.setSpacing(12)

        pagina.addWidget(rotulo("Dados", "titulo"))

        pagina.addWidget(self._cartao_transferencia())
        pagina.addWidget(self._cartao_excel())
        pagina.addWidget(self._cartao_historico())
        pagina.addWidget(self._cartao_resumo())
        pagina.addStretch(1)
        self.rolagem.setWidget(conteudo)
        layout.addWidget(self.rolagem)
        self.atualizar_icones()
        self.refresh()

    def _cartao_transferencia(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Transferência JSON", "secao"))
        pasta = rotulo(
            f"Jogue os arquivos em: {self.contexto.diretorio_transferencia}",
            "muted",
        )
        pasta.setTextInteractionFlags(Qt.TextSelectableByMouse)
        layout.addWidget(pasta)
        botoes = QHBoxLayout()
        botoes.setSpacing(8)
        exportar = botao("Exportar dados para a pasta", "ghost")
        exportar.clicked.connect(self._exportar_dados)
        importar = botao("Importar dados da pasta", "primario")
        importar.clicked.connect(self._importar_dados)
        self.botao_exportar = exportar
        self.botao_importar = importar
        botoes.addWidget(exportar)
        botoes.addWidget(importar)
        botoes.addStretch(1)
        layout.addLayout(botoes)
        self.tabela_arquivos = QTableWidget()
        self.tabela_arquivos.setColumnCount(2)
        self.tabela_arquivos.setHorizontalHeaderLabels(["Arquivo", "Tamanho"])
        self.tabela_arquivos.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela_arquivos.verticalHeader().setVisible(False)
        cabecalho = self.tabela_arquivos.horizontalHeader()
        cabecalho.setSectionResizeMode(0, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        layout.addWidget(self.tabela_arquivos)
        return quadro

    def _cartao_excel(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Planilha Excel", "secao"))
        linha = QHBoxLayout()
        linha.setSpacing(8)
        self.campo_ano = QSpinBox()
        self.campo_ano.setRange(2000, 2100)
        self.campo_ano.setValue(date.today().year)
        self.campo_mes = QComboBox()
        for indice, nome in enumerate(MESES_NOMES, start=1):
            self.campo_mes.addItem(nome, indice)
        self.campo_mes.setCurrentIndex(date.today().month - 1)
        exportar_mes = botao("Exportar mês", "ghost")
        exportar_mes.clicked.connect(self._exportar_mes)
        exportar_ano = botao("Exportar ano", "ghost")
        exportar_ano.clicked.connect(self._exportar_ano)
        self.botao_exportar_mes = exportar_mes
        self.botao_exportar_ano = exportar_ano
        linha.addWidget(rotulo("Período:", "muted"))
        linha.addWidget(self.campo_ano)
        linha.addWidget(self.campo_mes)
        linha.addStretch(1)
        linha.addWidget(exportar_mes)
        linha.addWidget(exportar_ano)
        layout.addLayout(linha)
        return quadro

    def _cartao_historico(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Histórico", "secao"))
        self.rotulo_historico = rotulo(
            'Crie pontos com "Salvar semana" na página Escala.', "muted"
        )
        layout.addWidget(self.rotulo_historico)
        self.tabela_historico = QTableWidget(0, 2)
        self.tabela_historico.setHorizontalHeaderLabels(["Ponto", "Data e hora"])
        self.tabela_historico.verticalHeader().setVisible(False)
        self.tabela_historico.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela_historico.setSelectionBehavior(QTableWidget.SelectRows)
        self.tabela_historico.setSelectionMode(QTableWidget.SingleSelection)
        self.tabela_historico.setShowGrid(False)
        cabecalho = self.tabela_historico.horizontalHeader()
        cabecalho.setSectionResizeMode(0, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        layout.addWidget(self.tabela_historico)
        voltar = botao("Voltar para ponto antigo", "subtle")
        voltar.clicked.connect(self._voltar_historico)
        self.botao_voltar = voltar
        linha = QHBoxLayout()
        linha.setSpacing(8)
        linha.addWidget(voltar)
        linha.addStretch(1)
        layout.addLayout(linha)
        return quadro

    def _cartao_resumo(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(6)
        layout.addWidget(rotulo("Resumo", "secao"))
        self.rotulo_funcionarios = rotulo("", "muted")
        self.rotulo_modelos = rotulo("", "muted")
        self.rotulo_regras = rotulo("", "muted")
        self.rotulo_edicao = rotulo("", "muted")
        layout.addWidget(self.rotulo_funcionarios)
        layout.addWidget(self.rotulo_modelos)
        layout.addWidget(self.rotulo_regras)
        layout.addWidget(self.rotulo_edicao)
        return quadro

    def atualizar_icones(self):
        aplicar_icone(self.botao_exportar, "upload")
        aplicar_icone(self.botao_importar, "download")
        aplicar_icone(self.botao_exportar_mes, "file-text")
        aplicar_icone(self.botao_exportar_ano, "file-text")
        aplicar_icone(self.botao_voltar, "rotate-ccw")

    def refresh(self):
        disponiveis = self.contexto.transfer.disponiveis()
        self.tabela_arquivos.setRowCount(len(disponiveis))
        for linha, (arquivo, tamanho) in enumerate(sorted(disponiveis.items())):
            self.tabela_arquivos.setItem(linha, 0, QTableWidgetItem(arquivo))
            self.tabela_arquivos.setItem(
                linha, 1, QTableWidgetItem(f"{tamanho} bytes")
            )
        ativos = len(self.contexto.funcionarios.ativos())
        regras = len(self.contexto.regras.listar())
        semanas = len(self.contexto.escala.semanas())
        dias = len(self.contexto.escala.dias())
        data_inicio = self.contexto.builder.data_inicio
        self.rotulo_funcionarios.setText(f"Funcionários ativos: {ativos}")
        self.rotulo_modelos.setText(
            f"Semanas com modelo: {semanas} · dias ajustados: {dias}"
        )
        self.rotulo_regras.setText(f"Regras cadastradas: {regras}")
        self.rotulo_edicao.setText(
            f"Edição liberada a partir de {data_inicio.strftime('%d/%m/%Y')}"
        )
        pontos = self.contexto.historico.listar()
        self.tabela_historico.setRowCount(len(pontos))
        for linha, ponto in enumerate(pontos):
            item = QTableWidgetItem(ponto["rotulo"])
            item.setData(Qt.UserRole, ponto["id"])
            self.tabela_historico.setItem(linha, 0, item)
            self.tabela_historico.setItem(
                linha, 1, QTableWidgetItem(self._formatar_momento(ponto["momento"]))
            )
        self.rotulo_historico.setText(
            f"{len(pontos)} ponto(s) salvo(s) · "
            'Crie pontos com "Salvar semana" na página Escala.'
        )
        self._ajustar_altura(self.tabela_arquivos)
        self._ajustar_altura(self.tabela_historico)

    def _ajustar_altura(self, tabela):
        tabela.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        tabela.resizeRowsToContents()
        altura = (
            tabela.horizontalHeader().height()
            + tabela.verticalHeader().length()
            + 2 * tabela.frameWidth()
        )
        tabela.setFixedHeight(max(altura, 40))

    @staticmethod
    def _formatar_momento(momento):
        try:
            return datetime.fromisoformat(momento).strftime("%d/%m/%Y %H:%M")
        except (TypeError, ValueError):
            return momento or ""

    def _exportar_dados(self):
        copiados = self.contexto.transfer.exportar()
        self.refresh()
        if copiados:
            self.ao_notificar(f"{len(copiados)} arquivo(s) exportado(s)")
        else:
            self.ao_notificar("Nenhum dado para exportar")

    def _importar_dados(self):
        disponiveis = self.contexto.transfer.disponiveis()
        if not disponiveis:
            self.ao_notificar(f"Pasta vazia: {self.contexto.diretorio_transferencia}")
            return
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        resposta = QMessageBox.question(
            self,
            "SOET",
            f"Importar {len(disponiveis)} arquivo(s) e substituir os dados atuais?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resposta != QMessageBox.Yes:
            return
        try:
            importados = self.contexto.transfer.importar()
        except ValueError as erro:
            QMessageBox.warning(self, "SOET", str(erro))
            return
        self.refresh()
        self.ao_notificar(f"{len(importados)} arquivo(s) importado(s)")
        self.dados_importados.emit()

    def _voltar_historico(self):
        linha = self.tabela_historico.currentRow()
        if linha < 0:
            self.ao_notificar("Selecione um ponto no histórico")
            return
        item = self.tabela_historico.item(linha, 0)
        identificador = item.data(Qt.UserRole) if item is not None else None
        if not identificador:
            self.ao_notificar("Selecione um ponto no histórico")
            return
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        if not self._confirmar("Deseja voltar para um ponto antigo?"):
            return
        rotulo_ponto = item.text()
        try:
            self.contexto.historico.restaurar(identificador)
        except ValueError as erro:
            QMessageBox.warning(self, "SOET", str(erro))
            return
        self.refresh()
        self.ao_notificar(f"Ponto restaurado: {rotulo_ponto}")
        self.dados_importados.emit()

    def _confirmar(self, texto):
        return (
            QMessageBox.question(
                self,
                "SOET",
                texto,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        )

    def _exportar_mes(self):
        ano = int(self.campo_ano.value())
        mes = int(self.campo_mes.currentData())
        inicio = date(ano, mes, 1)
        fim = date(ano, mes, monthrange(ano, mes)[1])
        self._exportar_periodo(inicio, fim, f"escala-{ano}-{mes:02d}.xlsx")

    def _exportar_ano(self):
        ano = int(self.campo_ano.value())
        inicio = date(ano, 1, 1)
        fim = date(ano, 12, 31)
        self._exportar_periodo(inicio, fim, f"escala-{ano}.xlsx")

    def _exportar_periodo(self, inicio, fim, nome_padrao):
        if inicio < self.contexto.builder.data_inicio:
            inicio = self.contexto.builder.data_inicio
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar escala",
            str(Path.home() / nome_padrao),
            "Planilha Excel (*.xlsx)",
        )
        if not caminho:
            return
        if not caminho.lower().endswith(".xlsx"):
            caminho += ".xlsx"
        ExportadorExcel().exportar_intervalo(
            caminho,
            inicio,
            fim,
            self.contexto.funcionarios.ativos(),
            self.contexto.builder.resolver_dia,
        )
        self.ao_notificar(f"Planilha exportada: {caminho}")
