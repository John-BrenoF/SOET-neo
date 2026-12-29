from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import SEXOS
from ui.theme import PALETA
from ui.widgets import botao, rotulo


class FuncionarioDialog(QDialog):
    def __init__(self, funcionario=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Funcionário")
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        form.setSpacing(10)
        self.campo_nome = QLineEdit()
        self.campo_nome.setPlaceholderText("Nome completo")
        self.campo_sexo = QComboBox()
        self.campo_sexo.addItem("Não informado", "")
        self.campo_sexo.addItem("Masculino", "M")
        self.campo_sexo.addItem("Feminino", "F")
        self.campo_grupos = QLineEdit()
        self.campo_grupos.setPlaceholderText("ex.: balanca, entregadores")
        self.campo_ativo = QCheckBox("Ativo")
        self.campo_ativo.setChecked(True)
        form.addRow("Nome", self.campo_nome)
        form.addRow("Sexo", self.campo_sexo)
        form.addRow("Grupos", self.campo_grupos)
        form.addRow("", self.campo_ativo)
        layout.addLayout(form)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Salvar")
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self._aceitar)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)
        if funcionario is not None:
            self.setWindowTitle("Editar funcionário")
            self.campo_nome.setText(funcionario.nome)
            indice = SEXOS.index(funcionario.sexo) + 1 if funcionario.sexo in SEXOS else 0
            self.campo_sexo.setCurrentIndex(indice)
            self.campo_grupos.setText(", ".join(funcionario.grupos))
            self.campo_ativo.setChecked(funcionario.ativo)

    def _aceitar(self):
        if not self.campo_nome.text().strip():
            self.campo_nome.setStyleSheet(f"border-color: {PALETA['ERRO']};")
            return
        self.accept()

    def dados(self):
        return {
            "nome": self.campo_nome.text().strip(),
            "sexo": self.campo_sexo.currentData(),
            "grupos": [
                item.strip()
                for item in self.campo_grupos.text().split(",")
                if item.strip()
            ],
            "ativo": self.campo_ativo.isChecked(),
        }


class FuncionariosView(QWidget):
    ordenacao_alterada = Signal()

    def __init__(self, contexto, ao_notificar=None, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ao_notificar = ao_notificar or (lambda texto: None)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Funcionários", "titulo"))
        topo.addStretch(1)
        topo.addWidget(rotulo("Ordenar por:", "muted"))
        self.combo_ordem = QComboBox()
        self.combo_ordem.addItem("Cargo + alfabética", "cargo")
        self.combo_ordem.addItem("Alfabética (nome)", "nome")
        indice = 1 if self.contexto.funcionarios.ordem == "nome" else 0
        self.combo_ordem.setCurrentIndex(indice)
        self.combo_ordem.currentIndexChanged.connect(self._ao_alterar_ordem)
        topo.addWidget(self.combo_ordem)
        adicionar = botao("Adicionar", "primario")
        adicionar.clicked.connect(self._adicionar)
        editar = botao("Editar", "ghost")
        editar.clicked.connect(self._editar)
        remover = botao("Remover", "perigo")
        remover.clicked.connect(self._remover)
        topo.addWidget(adicionar)
        topo.addWidget(editar)
        topo.addWidget(remover)
        layout.addLayout(topo)

        self.tabela = QTableWidget()
        self.tabela.setColumnCount(4)
        self.tabela.setHorizontalHeaderLabels(["Nome", "Sexo", "Grupos", "Situação"])
        self.tabela.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tabela.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.verticalHeader().setVisible(False)
        cabecalho = self.tabela.horizontalHeader()
        cabecalho.setSectionResizeMode(0, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        cabecalho.setSectionResizeMode(2, QHeaderView.Stretch)
        cabecalho.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.tabela.itemDoubleClicked.connect(self._editar)
        layout.addWidget(self.tabela, 1)
        self.refresh()

    def refresh(self):
        funcionarios = self.contexto.funcionarios.listar()
        self.tabela.setRowCount(len(funcionarios))
        for linha, funcionario in enumerate(funcionarios):
            itens = [
                funcionario.nome,
                {"M": "Masculino", "F": "Feminino"}.get(funcionario.sexo, "—"),
                ", ".join(funcionario.grupos) or "—",
                "Ativo" if funcionario.ativo else "Inativo",
            ]
            for coluna, texto in enumerate(itens):
                item = QTableWidgetItem(texto)
                if coluna == 3 and not funcionario.ativo:
                    item.setForeground(Qt.gray)
                self.tabela.setItem(linha, coluna, item)
            self.tabela.item(linha, 0).setData(Qt.UserRole, funcionario.id)

    def _selecionado(self):
        linha = self.tabela.currentRow()
        if linha < 0:
            return None
        item = self.tabela.item(linha, 0)
        if item is None:
            return None
        return item.data(Qt.UserRole)

    def _ao_alterar_ordem(self):
        ordem = self.combo_ordem.currentData()
        dados = self.contexto.config.ler()
        dados["ordenacao"] = ordem
        self.contexto.config.salvar(dados)
        self.contexto.funcionarios.ordem = ordem
        self.refresh()
        self.ordenacao_alterada.emit()
        self.ao_notificar(
            "Ordenação: " + ("cargo + alfabética" if ordem == "cargo" else "alfabética (nome)")
        )

    def _adicionar(self):
        dialogo = FuncionarioDialog(parent=self)
        if not dialogo.exec():
            return
        dados = dialogo.dados()
        try:
            self.contexto.funcionarios.adicionar(**dados)
        except ValueError as erro:
            QMessageBox.warning(self, "SOET", str(erro))
            return
        self.refresh()
        self.ao_notificar(f"Funcionário {dados['nome']} adicionado")

    def _editar(self, *_):
        funcionario_id = self._selecionado()
        if funcionario_id is None:
            self.ao_notificar("Selecione um funcionário para editar")
            return
        funcionario = self.contexto.funcionarios.obter(funcionario_id)
        if funcionario is None:
            return
        dialogo = FuncionarioDialog(funcionario, parent=self)
        if not dialogo.exec():
            return
        try:
            self.contexto.funcionarios.atualizar(funcionario_id, dialogo.dados())
        except ValueError as erro:
            QMessageBox.warning(self, "SOET", str(erro))
            return
        self.refresh()
        self.ao_notificar(f"Funcionário {funcionario.nome} atualizado")

    def _remover(self):
        funcionario_id = self._selecionado()
        if funcionario_id is None:
            self.ao_notificar("Selecione um funcionário para remover")
            return
        funcionario = self.contexto.funcionarios.obter(funcionario_id)
        if funcionario is None:
            return
        resposta = QMessageBox.question(
            self,
            "SOET",
            f"Remover {funcionario.nome}?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resposta != QMessageBox.Yes:
            return
        self.contexto.funcionarios.remover(funcionario_id)
        self.refresh()
        self.ao_notificar(f"Funcionário {funcionario.nome} removido")
