from datetime import date, timedelta

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGraphicsBlurEffect,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QComboBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import DIAS_SIGLAS, SEXOS
from ui import auth
from ui.avatar import foto_ou_avatar
from ui.icons import aplicar_icone
from ui.photo import escolher_foto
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


class FundoOverlay(QWidget):
    clicado = Signal()

    def mousePressEvent(self, evento):
        self.clicado.emit()


def _separador():
    linha = QFrame()
    linha.setObjectName("sep")
    linha.setFixedHeight(1)
    return linha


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
        self.botao_adicionar = adicionar
        self.botao_editar = editar
        self.botao_remover = remover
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
        self.cartao_detalhe.setParent(self)
        self.cartao_detalhe.setFixedWidth(440)
        sombra = QGraphicsDropShadowEffect()
        sombra.setBlurRadius(32)
        sombra.setOffset(0, 10)
        sombra.setColor(QColor(0, 0, 0, 130))
        self.sombra_cartao = sombra
        self.cartao_detalhe.setGraphicsEffect(sombra)
        detalhe = QVBoxLayout(self.cartao_detalhe)
        detalhe.setContentsMargins(20, 14, 20, 18)
        detalhe.setSpacing(8)

        cabecalho = QHBoxLayout()
        cabecalho.setSpacing(8)
        self.rotulo_detalhe_titulo = rotulo("Ficha do funcionário", "secao")
        self.rotulo_detalhe_titulo.setStyleSheet(
            f"color: {PALETA['REALCE']}; letter-spacing: 0.8px;"
        )
        cabecalho.addWidget(self.rotulo_detalhe_titulo)
        cabecalho.addStretch(1)
        fechar = botao("Fechar", "subtle")
        fechar.setFixedHeight(24)
        fechar.clicked.connect(self._fechar_detalhe)
        self.botao_fechar_detalhe = fechar
        cabecalho.addWidget(fechar)
        detalhe.addLayout(cabecalho)

        topo_ficha = QHBoxLayout()
        topo_ficha.setSpacing(12)
        self.foto_detalhe = QLabel()
        self.foto_detalhe.setFixedSize(56, 56)
        topo_ficha.addWidget(self.foto_detalhe)
        self.rotulo_detalhe_nome = rotulo("", "")
        fonte_nome = QFont()
        fonte_nome.setPointSize(15)
        fonte_nome.setBold(True)
        self.rotulo_detalhe_nome.setFont(fonte_nome)
        topo_ficha.addWidget(self.rotulo_detalhe_nome, 1)
        detalhe.addLayout(topo_ficha)

        detalhe.addWidget(_separador())

        grade = QGridLayout()
        grade.setHorizontalSpacing(12)
        grade.setVerticalSpacing(8)
        self.rotulo_detalhe_grupo_titulo = rotulo("Grupo:", "muted")
        self.rotulo_detalhe_sexo_titulo = rotulo("Sexo:", "muted")
        self.rotulo_detalhe_grupo = rotulo("", "")
        self.rotulo_detalhe_sexo = rotulo("", "")
        grade.addWidget(self.rotulo_detalhe_grupo_titulo, 0, 0)
        grade.addWidget(self.rotulo_detalhe_grupo, 0, 1)
        grade.addWidget(self.rotulo_detalhe_sexo_titulo, 1, 0)
        grade.addWidget(self.rotulo_detalhe_sexo, 1, 1)
        grade.setColumnStretch(1, 1)
        detalhe.addLayout(grade)

        detalhe.addWidget(_separador())

        detalhe.addWidget(rotulo("Esquema da semana atual", "secao"))
        self.rotulo_detalhe_esquema = rotulo("", "muted")
        detalhe.addWidget(self.rotulo_detalhe_esquema)

        self.dias_detalhe = QHBoxLayout()
        self.dias_detalhe.setSpacing(6)
        detalhe.addLayout(self.dias_detalhe)
        self.rotulos_dias = []
        for sigla in DIAS_SIGLAS:
            quadro_dia = QVBoxLayout()
            quadro_dia.setSpacing(3)
            quadro_dia.setContentsMargins(0, 6, 0, 0)
            letra = rotulo(sigla, "muted")
            letra.setAlignment(Qt.AlignCenter)
            marca = rotulo("", "")
            marca.setAlignment(Qt.AlignCenter)
            marca.setFixedSize(36, 28)
            quadro_dia.addWidget(letra)
            quadro_dia.addWidget(marca)
            self.dias_detalhe.addLayout(quadro_dia)
            self.rotulos_dias.append(marca)
        self.dias_detalhe.addStretch(1)

        acoes = QHBoxLayout()
        acoes.setSpacing(8)
        editar_ficha = botao("Editar", "ghost")
        remover_ficha = botao("Remover", "perigo")
        foto_ficha = botao("Foto", "ghost")
        editar_ficha.clicked.connect(self._editar)
        remover_ficha.clicked.connect(self._remover)
        foto_ficha.clicked.connect(self._trocar_foto)
        self.botao_editar_detalhe = editar_ficha
        self.botao_remover_detalhe = remover_ficha
        self.botao_foto_detalhe = foto_ficha
        acoes.addWidget(editar_ficha)
        acoes.addWidget(foto_ficha)
        acoes.addWidget(remover_ficha)
        acoes.addStretch(1)
        detalhe.addLayout(acoes)

        self.cartao_detalhe.hide()
        self._criar_overlay()
        self.detalhe_aberto = False
        self._detalhe_id = None
        self.atualizar_icones()
        self.refresh()

    def atualizar_icones(self):
        aplicar_icone(self.botao_adicionar, "user-plus")
        aplicar_icone(self.botao_editar, "edit-2")
        aplicar_icone(self.botao_remover, "user-minus")
        aplicar_icone(self.botao_editar_detalhe, "edit-2")
        aplicar_icone(self.botao_remover_detalhe, "trash-2")
        aplicar_icone(self.botao_foto_detalhe, "upload")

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
        if self.detalhe_aberto:
            self._atualizar_detalhe()

    def _atualizar_detalhe(self):
        if not self._detalhe_id:
            self._fechar_detalhe()
            return
        if self.contexto.funcionarios.obter(self._detalhe_id) is None:
            self._fechar_detalhe()
            return
        for linha in range(self.tabela.rowCount()):
            item = self.tabela.item(linha, 0)
            if item is not None and item.data(Qt.UserRole) == self._detalhe_id:
                self._mostrar_detalhe(item)
                return
        self._fechar_detalhe()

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
        self._detalhe_id = funcionario.id
        self.tabela.selectRow(item.row())
        self.foto_detalhe.setPixmap(
            foto_ou_avatar(funcionario.foto, funcionario.nome, 56)
        )
        self.rotulo_detalhe_nome.setText(funcionario.nome)
        self.rotulo_detalhe_grupo.setText(
            ", ".join(funcionario.grupos) or "—"
        )
        self.rotulo_detalhe_sexo.setText(
            {"M": "Masculino", "F": "Feminino"}.get(
                funcionario.sexo, "Não informado"
            )
        )
        segunda = date.today() - timedelta(days=date.today().weekday())
        for posicao, marca in enumerate(self.rotulos_dias):
            data = segunda + timedelta(days=posicao)
            trabalhando = self.contexto.builder.trabalhando(data)
            if trabalhando is None:
                marca.setText("—")
                fundo, cor = PALETA["SEM_FUNDO"], PALETA["SEM_TEXTO"]
            elif funcionario.id in trabalhando:
                marca.setText("T")
                fundo, cor = PALETA["TRABALHO"], PALETA["TRABALHO_TEXTO"]
            else:
                marca.setText("F")
                fundo, cor = PALETA["FOLGA"], PALETA["FOLGA_TEXTO"]
            marca.setStyleSheet(
                f"background: {fundo}; color: {cor}; "
                f"border: 1px solid {PALETA['BORDA_SUTIL']}; "
                "border-radius: 6px; font-weight: 700; font-size: 12px;"
            )
        self.rotulo_detalhe_esquema.setText(
            f"semana de {segunda.strftime('%d/%m/%Y')}"
        )
        self.detalhe_aberto = True
        self._preparar_overlay()
        self.cartao_detalhe.show()
        self._posicionar_detalhe()

    def _criar_overlay(self):
        self.overlay = FundoOverlay(self)
        self.overlay.hide()
        self.overlay.clicado.connect(self._fechar_detalhe)
        self.overlay_fundo = QLabel(self.overlay)
        efeito = QGraphicsBlurEffect()
        efeito.setBlurRadius(22)
        self.overlay_efeito = efeito
        self.overlay_fundo.setGraphicsEffect(efeito)
        self.overlay_escuro = QWidget(self.overlay)
        self.overlay_escuro.setStyleSheet("background: rgba(12, 14, 18, 0.5);")
        self.overlay.setGeometry(self.rect())
        self.overlay_fundo.setGeometry(self.rect())
        self.overlay_escuro.setGeometry(self.rect())

    def _preparar_overlay(self):
        self.cartao_detalhe.hide()
        self.overlay.hide()
        self.overlay_fundo.setPixmap(self.grab())
        self.overlay.setGeometry(self.rect())
        self.overlay_fundo.setGeometry(self.rect())
        self.overlay_escuro.setGeometry(self.rect())
        self.overlay.show()
        self.overlay.raise_()

    def _fechar_detalhe(self):
        self.detalhe_aberto = False
        self.cartao_detalhe.hide()
        self.overlay.hide()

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
        if getattr(self, "_preparando_overlay", False):
            return
        if getattr(self, "detalhe_aberto", False):
            self._preparando_overlay = True
            try:
                self._preparar_overlay()
                self.cartao_detalhe.show()
                self._posicionar_detalhe()
            finally:
                self._preparando_overlay = False

    def hideEvent(self, evento):
        super().hideEvent(evento)
        if getattr(self, "detalhe_aberto", False):
            self._fechar_detalhe()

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
        if not auth.pedir_autenticacao(self.contexto, self):
            return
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
        if not auth.pedir_autenticacao(self.contexto, self):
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

    def _trocar_foto(self):
        funcionario_id = self._detalhe_id
        if funcionario_id is None:
            return
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        caminho = escolher_foto(
            self, self.contexto.diretorio_dados / "fotos", funcionario_id
        )
        if not caminho:
            return
        self.contexto.funcionarios.atualizar(funcionario_id, {"foto": caminho})
        self.refresh()
        self.ao_notificar("Foto do funcionário atualizada")

    def _remover(self):
        funcionario_id = self._selecionado()
        if funcionario_id is None:
            self.ao_notificar("Selecione um funcionário para remover")
            return
        funcionario = self.contexto.funcionarios.obter(funcionario_id)
        if funcionario is None:
            return
        if not auth.pedir_autenticacao(self.contexto, self):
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
        if self.detalhe_aberto:
            self._fechar_detalhe()
        self.refresh()
        self.ao_notificar(f"Funcionário {funcionario.nome} removido")
