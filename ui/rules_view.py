import json
from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import MESES_NOMES, TIPOS_REGRA
from ui import auth
from ui.icons import aplicar_icone
from core.rules_engine import RegrasEngine
from core.rules_store import validar_regra
from ui.theme import PALETA
from ui.widgets import botao, rotulo

ROTULOS_TIPOS = {
    "folga_semanal": "Folgas semanais",
    "folga_domingo_mensal": "Folga de domingo no mês",
    "domingo_alternado": "Domingos alternados",
    "cobertura_minima": "Cobertura mínima por grupo",
    "folga_simultanea_maxima": "Folgas simultâneas do grupo",
}


class RegraDialog(QDialog):
    def __init__(self, regra=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Regra")
        self.setMinimumWidth(480)
        self.setMinimumHeight(360)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)
        self.campo_nome = QLineEdit()
        self.campo_nome.setPlaceholderText("ex.: mínimo na balança")
        self.campo_tipo = QComboBox()
        for tipo in TIPOS_REGRA:
            self.campo_tipo.addItem(ROTULOS_TIPOS.get(tipo, tipo), tipo)
        self.campo_ativo = QCheckBox("Ativa")
        self.campo_ativo.setChecked(True)
        form.addRow("Nome", self.campo_nome)
        form.addRow("Tipo", self.campo_tipo)
        form.addRow("", self.campo_ativo)
        layout.addLayout(form)
        layout.addWidget(rotulo("Parâmetros (JSON)", "muted"))
        self.campo_parametros = QPlainTextEdit()
        self.campo_parametros.setPlaceholderText('{ "dias": 2 }')
        self.campo_parametros.setFixedHeight(90)
        layout.addWidget(self.campo_parametros)
        layout.addWidget(rotulo("Filtros (JSON, opcional)", "muted"))
        self.campo_filtros = QPlainTextEdit()
        self.campo_filtros.setPlaceholderText('{ "sexo": "F", "grupos": ["balanca"] }')
        self.campo_filtros.setFixedHeight(70)
        layout.addWidget(self.campo_filtros)
        self.rotulo_erro = rotulo("", "muted")
        self.rotulo_erro.setStyleSheet(f"color: {PALETA['ERRO']};")
        layout.addWidget(self.rotulo_erro)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Salvar")
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self._aceitar)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)
        if regra is not None:
            self.setWindowTitle("Editar regra")
            self.campo_nome.setText(regra.nome)
            indice = TIPOS_REGRA.index(regra.tipo) if regra.tipo in TIPOS_REGRA else 0
            self.campo_tipo.setCurrentIndex(indice)
            self.campo_ativo.setChecked(regra.ativo)
            self.campo_parametros.setPlainText(
                json.dumps(regra.parametros, ensure_ascii=False, indent=2)
            )
            self.campo_filtros.setPlainText(
                json.dumps(regra.filtros, ensure_ascii=False, indent=2)
            )

    def _aceitar(self):
        try:
            parametros = json.loads(self.campo_parametros.toPlainText() or "{}")
            filtros = json.loads(self.campo_filtros.toPlainText() or "{}")
        except json.JSONDecodeError:
            self.rotulo_erro.setText("JSON inválido.")
            return
        if not isinstance(parametros, dict) or not isinstance(filtros, dict):
            self.rotulo_erro.setText("Os campos devem ser objetos JSON.")
            return
        tipo = self.campo_tipo.currentData()
        try:
            validar_regra(tipo, parametros)
        except (ValueError, TypeError) as erro:
            self.rotulo_erro.setText(str(erro))
            return
        self._dados = {
            "nome": self.campo_nome.text().strip() or tipo,
            "tipo": tipo,
            "ativo": self.campo_ativo.isChecked(),
            "parametros": parametros,
            "filtros": filtros,
        }
        self.accept()

    def dados(self):
        return getattr(self, "_dados", None)


class RestricoesView(QWidget):
    def __init__(self, contexto, ao_notificar=None, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ao_notificar = ao_notificar or (lambda texto: None)
        self._funcionarios_cache = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Regras", "titulo"))
        topo.addStretch(1)
        adicionar = botao("Adicionar", "primario")
        adicionar.clicked.connect(self._adicionar)
        editar = botao("Editar", "ghost")
        editar.clicked.connect(self._editar)
        remover = botao("Remover", "perigo")
        remover.clicked.connect(self._remover)
        self.botao_adicionar = adicionar
        self.botao_editar = editar
        self.botao_remover = remover
        topo.addWidget(adicionar)
        topo.addWidget(editar)
        topo.addWidget(remover)
        layout.addLayout(topo)

        self.tabela = QTableWidget()
        self.tabela.setColumnCount(5)
        self.tabela.setHorizontalHeaderLabels(
            ["Nome", "Tipo", "Parâmetros", "Filtros", "Ativa"]
        )
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        cabecalho = self.tabela.horizontalHeader()
        cabecalho.setSectionResizeMode(0, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        cabecalho.setSectionResizeMode(2, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(3, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.tabela.itemDoubleClicked.connect(self._editar)
        layout.addWidget(self.tabela, 2)

        separador = QFrame()
        separador.setObjectName("sep")
        separador.setFixedHeight(1)
        layout.addWidget(separador)

        conferencia = QHBoxLayout()
        conferencia.setSpacing(8)
        conferencia.addWidget(rotulo("Conferência", "secao"))
        self.campo_ano = QSpinBox()
        self.campo_ano.setRange(2000, 2100)
        self.campo_ano.setValue(2026)
        conferencia.addWidget(self.campo_ano)
        self.campo_mes = QComboBox()
        for indice, nome in enumerate(MESES_NOMES, start=1):
            self.campo_mes.addItem(nome, indice)
        conferencia.addWidget(self.campo_mes)
        validar = botao("Validar período", "ghost")
        validar.clicked.connect(self._validar)
        self.botao_validar = validar
        conferencia.addWidget(validar)
        conferencia.addStretch(1)
        layout.addLayout(conferencia)

        self.resultados = QTableWidget()
        self.resultados.setColumnCount(3)
        self.resultados.setHorizontalHeaderLabels(["Data", "Regra", "Ocorrência"])
        self.resultados.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.resultados.verticalHeader().setVisible(False)
        cabecalho_resultado = self.resultados.horizontalHeader()
        cabecalho_resultado.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cabecalho_resultado.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        cabecalho_resultado.setSectionResizeMode(2, QHeaderView.Stretch)
        layout.addWidget(self.resultados, 2)
        self.atualizar_icones()
        self.refresh()

    def atualizar_icones(self):
        aplicar_icone(self.botao_adicionar, "plus")
        aplicar_icone(self.botao_editar, "edit-2")
        aplicar_icone(self.botao_remover, "trash-2")
        aplicar_icone(self.botao_validar, "check-circle")

    def refresh(self):
        regras = self.contexto.regras.listar()
        self.tabela.setRowCount(len(regras))
        for linha, regra in enumerate(regras):
            valores = [
                regra.nome,
                ROTULOS_TIPOS.get(regra.tipo, regra.tipo),
                json.dumps(regra.parametros, ensure_ascii=False),
                json.dumps(regra.filtros, ensure_ascii=False),
                "Sim" if regra.ativo else "Não",
            ]
            for coluna, texto in enumerate(valores):
                self.tabela.setItem(linha, coluna, QTableWidgetItem(texto))
            self.tabela.item(linha, 0).setData(Qt.UserRole, regra.id)

    def _selecionado(self):
        linha = self.tabela.currentRow()
        if linha < 0:
            return None
        item = self.tabela.item(linha, 0)
        return item.data(Qt.UserRole) if item is not None else None

    def _adicionar(self):
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        dialogo = RegraDialog(parent=self)
        if not dialogo.exec():
            return
        dados = dialogo.dados()
        self.contexto.regras.adicionar(**dados)
        self.refresh()
        self.ao_notificar(f"Regra {dados['nome']} adicionada")

    def _editar(self, *_):
        regra_id = self._selecionado()
        if regra_id is None:
            self.ao_notificar("Selecione uma regra para editar")
            return
        regra = self.contexto.regras.obter(regra_id)
        if regra is None:
            return
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        dialogo = RegraDialog(regra, parent=self)
        if not dialogo.exec():
            return
        self.contexto.regras.atualizar(regra_id, dialogo.dados())
        self.refresh()
        self.ao_notificar(f"Regra {regra.nome} atualizada")

    def _remover(self):
        regra_id = self._selecionado()
        if regra_id is None:
            self.ao_notificar("Selecione uma regra para remover")
            return
        regra = self.contexto.regras.obter(regra_id)
        if regra is None:
            return
        resposta = QMessageBox.question(
            self,
            "SOET",
            f"Remover {regra.nome}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resposta != QMessageBox.Yes:
            return
        self.contexto.regras.remover(regra_id)
        self.refresh()
        self.ao_notificar(f"Regra {regra.nome} removida")

    def _validar(self):
        ano = int(self.campo_ano.value())
        mes = int(self.campo_mes.currentData())
        inicio = date(ano, mes, 1)
        if mes == 12:
            fim = date(ano + 1, 1, 1) - timedelta(days=1)
        else:
            fim = date(ano, mes + 1, 1) - timedelta(days=1)
        if inicio < self.contexto.builder.data_inicio:
            inicio = self.contexto.builder.data_inicio
        engine = RegrasEngine(
            self.contexto.regras.listar(), self.contexto.funcionarios.listar()
        )
        violacoes = engine.validar_intervalo(
            inicio, fim, self.contexto.builder.resolver_dia
        )
        self.resultados.setRowCount(len(violacoes))
        for linha, violacao in enumerate(violacoes):
            data_texto = violacao.data
            try:
                data_texto = date.fromisoformat(violacao.data).strftime("%d/%m/%Y")
            except ValueError:
                pass
            valores = [data_texto, violacao.regra or violacao.tipo, violacao.mensagem]
            for coluna, texto in enumerate(valores):
                self.resultados.setItem(linha, coluna, QTableWidgetItem(texto))
        if violacoes:
            self.ao_notificar(f"{len(violacoes)} ocorrência(s) encontrada(s)")
        else:
            self.ao_notificar("Nenhuma ocorrência no período")
