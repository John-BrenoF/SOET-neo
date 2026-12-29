from datetime import date, timedelta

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

from core.models import DIAS_SIGLAS, SEXOS
from ui.theme import PALETA
from ui.widgets import botao, cartao, rotulo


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
        self.tabela.itemClicked.connect(self._mostrar_detalhe)
        layout.addWidget(self.tabela, 1)

        self.cartao_detalhe = cartao()
        detalhe = QVBoxLayout(self.cartao_detalhe)
        detalhe.setContentsMargins(14, 12, 14, 14)
        detalhe.setSpacing(6)
        self.rotulo_detalhe_titulo = rotulo("Ficha do funcionário", "secao")
        detalhe.addWidget(self.rotulo_detalhe_titulo)
        self.rotulo_detalhe_nome = rotulo("", "")
        self.rotulo_detalhe_grupo = rotulo("", "")
        self.rotulo_detalhe_sexo = rotulo("", "")
        detalhe.addWidget(self.rotulo_detalhe_nome)
        detalhe.addWidget(self.rotulo_detalhe_grupo)
        detalhe.addWidget(self.rotulo_detalhe_sexo)
        esquema_linha = QHBoxLayout()
        esquema_linha.setSpacing(8)
        esquema_linha.addWidget(rotulo("Esquema da semana atual:", "muted"))
        self.rotulo_detalhe_esquema = rotulo("", "")
        esquema_linha.addWidget(self.rotulo_detalhe_esquema)
        esquema_linha.addStretch(1)
        detalhe.addLayout(esquema_linha)
        self.dias_detalhe = QHBoxLayout()
        self.dias_detalhe.setSpacing(6)
        detalhe.addLayout(self.dias_detalhe)
        self.rotulos_dias = []
        for sigla in DIAS_SIGLAS:
            quadro_dia = QVBoxLayout()
            quadro_dia.setSpacing(2)
            letra = rotulo(sigla, "muted")
            letra.setAlignment(Qt.AlignCenter)
            marca = rotulo("", "")
            marca.setAlignment(Qt.AlignCenter)
            marca.setFixedWidth(30)
            quadro_dia.addWidget(letra)
            quadro_dia.addWidget(marca)
            self.dias_detalhe.addLayout(quadro_dia)
            self.rotulos_dias.append(marca)
        self.dias_detalhe.addStretch(1)
        fechar = botao("Fechar", "ghost")
        fechar.clicked.connect(self._fechar_detalhe)
        self.botao_fechar_detalhe = fechar
        linha_fechar = QHBoxLayout()
        linha_fechar.addWidget(fechar)
        linha_fechar.addStretch(1)
        detalhe.addLayout(linha_fechar)
        self.cartao_detalhe.setParent(self)
        self.cartao_detalhe.setFixedWidth(420)
        self.cartao_detalhe.hide()
        self.detalhe_aberto = False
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
        if self.detalhe_aberto and self.tabela.currentRow() >= 0:
            item = self.tabela.item(self.tabela.currentRow(), 0)
            if item is not None:
                self._mostrar_detalhe(item)

    def _selecionado(self):
        linha = self.tabela.currentRow()
        if linha < 0:
            return None
        item = self.tabela.item(linha, 0)
        if item is None:
            return None
        return item.data(Qt.UserRole)

    def _mostrar_detalhe(self, item):
        funcionario = self.contexto.funcionarios.obter(
            item.data(Qt.UserRole)
        )
        if funcionario is None:
            self._fechar_detalhe()
            return
        self.rotulo_detalhe_nome.setText(f"Nome: {funcionario.nome}")
        self.rotulo_detalhe_grupo.setText(
            "Grupo: " + (", ".join(funcionario.grupos) or "—")
        )
        self.rotulo_detalhe_sexo.setText(
            "Sexo: "
            + {"M": "Masculino", "F": "Feminino"}.get(
                funcionario.sexo, "Não informado"
            )
        )
        segunda = date.today() - timedelta(days=date.today().weekday())
        marcacoes = []
        for posicao, marca in enumerate(self.rotulos_dias):
            data = segunda + timedelta(days=posicao)
            trabalhando = self.contexto.builder.trabalhando(data)
            if trabalhando is None:
                marca.setText("—")
                marca.setStyleSheet(f"color: {PALETA['SEM_TEXTO']};")
                marcacoes.append(f"{DIAS_SIGLAS[posicao]} —")
            elif funcionario.id in trabalhando:
                marca.setText("T")
                marca.setStyleSheet(
                    f"color: {PALETA['TRABALHO_TEXTO']}; font-weight: 700;"
                )
                marcacoes.append(f"{DIAS_SIGLAS[posicao]} T")
            else:
                marca.setText("F")
                marca.setStyleSheet(
                    f"color: {PALETA['FOLGA_TEXTO']}; font-weight: 700;"
                )
                marcacoes.append(f"{DIAS_SIGLAS[posicao]} F")
        self.rotulo_detalhe_esquema.setText(
            f"semana de {segunda.strftime('%d/%m/%Y')}"
        )
        self.detalhe_aberto = True
        self.cartao_detalhe.show()
        self._posicionar_detalhe()

    def _fechar_detalhe(self):
        self.detalhe_aberto = False
        self.cartao_detalhe.hide()

    def _posicionar_detalhe(self):
        self.cartao_detalhe.adjustSize()
        tamanho = self.cartao_detalhe.size()
        centro = self.rect().center()
        self.cartao_detalhe.move(
            centro.x() - tamanho.width() // 2,
            centro.y() - tamanho.height() // 2,
        )
        self.cartao_detalhe.raise_()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if getattr(self, "cartao_detalhe", None) is not None and not self.cartao_detalhe.isHidden():
            self._posicionar_detalhe()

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
