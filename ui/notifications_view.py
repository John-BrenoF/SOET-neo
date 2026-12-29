from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.github_updates import formatar_data
from core.notifications import NotificacoesEngine
from ui.icons import aplicar_icone
from ui.widgets import botao, cartao, rotulo


class NotificacoesView(QWidget):
    limpo = Signal(str)
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Notificações", "titulo"))
        topo.addStretch(1)
        self.resumo = rotulo("", "muted")
        topo.addWidget(self.resumo)
        limpar = botao("Limpar", "ghost")
        limpar.clicked.connect(self._limpar)
        topo.addWidget(limpar)
        atualizar = botao("Atualizar", "ghost")
        atualizar.clicked.connect(self.refresh)
        topo.addWidget(atualizar)
        self.botao_limpar = limpar
        self.botao_atualizar = atualizar
        self.atualizar_icones()
        layout.addLayout(topo)

        quadro = cartao()
        interna = QVBoxLayout(quadro)
        interna.setContentsMargins(14, 12, 14, 14)
        interna.setSpacing(8)
        interna.addWidget(rotulo("Avisos da escala", "secao"))
        self.tabela = QTableWidget(0, 2)
        self.tabela.setHorizontalHeaderLabels(["Tipo", "Aviso"])
        self.tabela.verticalHeader().setVisible(False)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela.setShowGrid(False)
        cabecalho = self.tabela.horizontalHeader()
        cabecalho.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cabecalho.setSectionResizeMode(1, QHeaderView.Stretch)
        interna.addWidget(self.tabela)
        layout.addWidget(quadro, 1)

        quadro_github = cartao()
        interna_github = QVBoxLayout(quadro_github)
        interna_github.setContentsMargins(14, 12, 14, 14)
        interna_github.setSpacing(8)
        topo_github = QHBoxLayout()
        topo_github.setSpacing(8)
        topo_github.addWidget(rotulo("GitHub", "secao"))
        topo_github.addStretch(1)
        self.resumo_github = rotulo("", "muted")
        topo_github.addWidget(self.resumo_github)
        interna_github.addLayout(topo_github)
        self.tabela_github = QTableWidget(0, 3)
        self.tabela_github.setHorizontalHeaderLabels(["Tipo", "Novidade", "Data"])
        self.tabela_github.verticalHeader().setVisible(False)
        self.tabela_github.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela_github.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela_github.setShowGrid(False)
        self.tabela_github.cellClicked.connect(self._abrir_github)
        cabecalho_github = self.tabela_github.horizontalHeader()
        cabecalho_github.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cabecalho_github.setSectionResizeMode(1, QHeaderView.Stretch)
        cabecalho_github.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.tabela_github.setMaximumHeight(170)
        interna_github.addWidget(self.tabela_github)
        layout.addWidget(quadro_github)
        self.refresh()

    def _abrir_github(self, linha, coluna):
        item = self.tabela_github.item(linha, 1)
        if item is None:
            return
        url = item.data(Qt.UserRole)
        if url:
            QDesktopServices.openUrl(QUrl(url))

    def refresh_github(self):
        itens = self.contexto.github.listar()
        self.tabela_github.setRowCount(len(itens))
        for linha, item in enumerate(itens):
            self.tabela_github.setItem(
                linha, 0, QTableWidgetItem(str(item.get("tipo") or ""))
            )
            celula = QTableWidgetItem(str(item.get("titulo") or ""))
            celula.setData(Qt.UserRole, str(item.get("url") or ""))
            celula.setToolTip(str(item.get("url") or ""))
            self.tabela_github.setItem(linha, 1, celula)
            self.tabela_github.setItem(
                linha, 2, QTableWidgetItem(formatar_data(item.get("data")))
            )
        if itens:
            self.resumo_github.setText(f"{len(itens)} novidade(s)")
        else:
            self.resumo_github.setText("Nenhuma novidade")

    def atualizar_icones(self):
        aplicar_icone(self.botao_limpar, "trash-2")
        aplicar_icone(self.botao_atualizar, "refresh-cw")

    def refresh(self):
        avisos = NotificacoesEngine(self.contexto).verificar()
        self.tabela.setRowCount(len(avisos))
        for linha, aviso in enumerate(avisos):
            self.tabela.setItem(linha, 0, QTableWidgetItem(aviso["tipo"]))
            self.tabela.setItem(linha, 1, QTableWidgetItem(aviso["mensagem"]))
        if avisos:
            self.resumo.setText(f"{len(avisos)} aviso(s)")
        else:
            self.resumo.setText("Nenhum aviso")
        self.refresh_github()

    def _limpar(self):
        total = self.tabela.rowCount()
        if total == 0:
            return
        mensagens = [
            self.tabela.item(linha, 1).text() for linha in range(total)
        ]
        NotificacoesEngine(self.contexto).ignorar(mensagens)
        self.refresh()
        self.limpo.emit(f"{total} aviso(s) limpo(s)")
