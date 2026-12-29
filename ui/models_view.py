from PySide6.QtCore import Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import DIAS_SIGLAS, SIGLAS_MODELO
from ui.icons import aplicar_icone, icone
from ui.theme import PALETA
from ui.widgets import botao, cartao, rotulo


class ModelosView(QWidget):
    def __init__(self, contexto, ao_notificar=None, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ao_notificar = ao_notificar or (lambda texto: None)
        self.selecionado = SIGLAS_MODELO[0]
        self.blocos = {}
        self.contagens = {}
        self.funcionarios_visiveis = []
        self.tabela = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Modelos de semana", "titulo"))
        topo.addStretch(1)
        topo.addWidget(
            rotulo(
                "Clique em um bloco para ver o esquema de folgas e trabalho.",
                "muted",
            )
        )
        excluir = botao("Excluir modelo", "perigo")
        excluir.clicked.connect(self._excluir_modelo)
        self.botao_excluir = excluir
        topo.addWidget(excluir)
        layout.addLayout(topo)

        linha_blocos = QHBoxLayout()
        linha_blocos.setSpacing(10)
        self.icones_bloco = {}
        for sigla in SIGLAS_MODELO:
            bloco = botao("", "blocoModelo")
            bloco.setCheckable(True)
            bloco.clicked.connect(lambda _, s=sigla: self.selecionar(s))
            interno = QVBoxLayout(bloco)
            interno.setContentsMargins(10, 12, 10, 12)
            interno.setSpacing(2)
            icone_bloco = QLabel()
            icone_bloco.setAlignment(Qt.AlignCenter)
            interno.addWidget(icone_bloco)
            self.icones_bloco[sigla] = icone_bloco
            letra = rotulo(sigla.upper())
            letra.setAlignment(Qt.AlignCenter)
            letra.setStyleSheet("font-size: 26px; font-weight: 700;")
            interno.addWidget(letra)
            nome = rotulo(f"Modelo {sigla.upper()}", "muted")
            nome.setAlignment(Qt.AlignCenter)
            interno.addWidget(nome)
            contagem = rotulo("", "muted")
            contagem.setAlignment(Qt.AlignCenter)
            interno.addWidget(contagem)
            self.blocos[sigla] = bloco
            self.contagens[sigla] = contagem
            linha_blocos.addWidget(bloco, 1)
        layout.addLayout(linha_blocos)

        self.quadro_detalhe = cartao()
        self.detalhe = QVBoxLayout(self.quadro_detalhe)
        self.detalhe.setContentsMargins(14, 12, 14, 14)
        self.detalhe.setSpacing(8)
        layout.addWidget(self.quadro_detalhe, 1)
        self.atualizar_icones()
        self.selecionar(SIGLAS_MODELO[0])

    def atualizar_icones(self):
        for icone_bloco in self.icones_bloco.values():
            icone_bloco.setPixmap(icone("calendar", 26).pixmap(26, 26))
        aplicar_icone(self.botao_excluir, "trash-2")

    def _excluir_modelo(self):
        sigla = self.selecionado
        resposta = QMessageBox.question(
            self,
            "SOET",
            f"Excluir o modelo {sigla.upper()}? O esquema salvo será apagado.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if resposta != QMessageBox.Yes:
            return
        try:
            self.contexto.modelos.remover(sigla)
        except KeyError:
            self.ao_notificar(f"Modelo {sigla.upper()} já está vazio")
            return
        self.refresh()
        self.ao_notificar(f"Modelo {sigla.upper()} excluído")

    def selecionar(self, sigla):
        self.selecionado = sigla
        for atual, bloco in self.blocos.items():
            bloco.setChecked(atual == sigla)
        self.refresh()

    def refresh(self):
        self._atualizar_contagens()
        self._reconstruir_detalhe()

    def _atualizar_contagens(self):
        funcionarios = self.contexto.funcionarios.ativos()
        modelos = self.contexto.modelos.listar()
        for sigla in SIGLAS_MODELO:
            modelo = modelos[sigla]
            contagens = []
            for dia in range(7):
                trabalhando = set(modelo.dias[dia])
                contagens.append(
                    str(sum(1 for item in funcionarios if item.id in trabalhando))
                )
            self.contagens[sigla].setText(" · ".join(contagens))

    def _reconstruir_detalhe(self):
        while self.detalhe.count():
            item = self.detalhe.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
        self.tabela = None
        self.detalhe.addWidget(
            rotulo(
                f"Modelo {self.selecionado.upper()} · esquema de folgas e trabalho",
                "secao",
            )
        )
        funcionarios = self.contexto.funcionarios.ativos()
        if not funcionarios:
            self.detalhe.addWidget(
                rotulo("Cadastre funcionários para ver o esquema.", "muted")
            )
            return
        modelo = self.contexto.modelos.obter(self.selecionado)
        self.funcionarios_visiveis = funcionarios
        self.tabela = QTableWidget(len(funcionarios), 7)
        self.tabela.setHorizontalHeaderLabels(DIAS_SIGLAS)
        self.tabela.setVerticalHeaderLabels(
            [item.nome for item in funcionarios]
        )
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela.verticalHeader().setSectionResizeMode(
            QHeaderView.ResizeToContents
        )
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.cellClicked.connect(self._celula_clicada)
        for linha, funcionario in enumerate(funcionarios):
            for dia in range(7):
                self._preencher(
                    linha, dia, funcionario.id in set(modelo.dias[dia])
                )
        self.detalhe.addWidget(self.tabela, 1)
        self.detalhe.addWidget(
            rotulo(
                "Clique em uma célula para alternar entre trabalho (T) e folga (F).",
                "muted",
            )
        )

    def _preencher(self, linha, dia, trabalhando):
        item = QTableWidgetItem("T" if trabalhando else "F")
        item.setTextAlignment(Qt.AlignCenter)
        fundo = PALETA["TRABALHO"] if trabalhando else PALETA["FOLGA"]
        texto = PALETA["TRABALHO_TEXTO"] if trabalhando else PALETA["FOLGA_TEXTO"]
        item.setBackground(QBrush(QColor(fundo)))
        item.setForeground(QBrush(QColor(texto)))
        self.tabela.setItem(linha, dia, item)

    def _celula_clicada(self, linha, coluna):
        funcionario = self.funcionarios_visiveis[linha]
        modelo = self.contexto.modelos.obter(self.selecionado)
        dia = list(modelo.dias[coluna])
        if funcionario.id in dia:
            dia.remove(funcionario.id)
        else:
            dia.append(funcionario.id)
        self.contexto.modelos.definir_dia(self.selecionado, coluna, dia)
        self._preencher(linha, coluna, funcionario.id in dia)
        self._atualizar_contagens()
