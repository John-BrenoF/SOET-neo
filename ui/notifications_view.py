from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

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
        self.refresh()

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
