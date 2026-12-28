from calendar import monthrange
from datetime import date, timedelta
from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMenu,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.excel_exporter import ExportadorExcel
from core.models import DIAS_SIGLAS, MESES_NOMES, SIGLAS_MODELO
from ui.dialogs import DiaDialog, GerarEscalaDialog
from ui.icons import aplicar_icone
from ui.theme import PALETA
from ui.widgets import botao, cartao, rotulo


class AgendaView(QWidget):
    mensagem = Signal(str)

    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        hoje = date.today()
        self.ano = hoje.year
        self.mes = hoje.month
        self.modo_ano = False
        self._funcionarios_visiveis = []
        self._construir()

    @property
    def builder(self):
        return self.contexto.builder

    def _construir(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(16, 14, 16, 14)
        raiz.setSpacing(10)

        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Escala", "titulo"))
        self.rotulo_edicao = rotulo("", "muted")
        topo.addWidget(self.rotulo_edicao)
        topo.addStretch(1)

        self.campo_ano = QSpinBox()
        self.campo_ano.setRange(2000, 2100)
        self.campo_ano.setValue(self.ano)
        self.campo_ano.valueChanged.connect(self._ano_alterado)
        topo.addWidget(self.campo_ano)

        self.campo_mes = QComboBox()
        for indice, nome in enumerate(MESES_NOMES, start=1):
            self.campo_mes.addItem(nome, indice)
        self.campo_mes.setCurrentIndex(self.mes - 1)
        self.campo_mes.currentIndexChanged.connect(self._mes_alterado)
        topo.addWidget(self.campo_mes)

        topo.addStretch(1)

        self.botao_modelos = botao("Modelo da semana", "ghost")
        self.botao_modelos.clicked.connect(self._abrir_menu_modelos)
        topo.addWidget(self.botao_modelos)

        self.botao_ano = botao("Visão anual", "ghost")
        self.botao_ano.setCheckable(True)
        self.botao_ano.toggled.connect(self._alternar_modo)
        topo.addWidget(self.botao_ano)

        self.botao_gerar = botao("Gerar escala...", "ghost")
        self.botao_gerar.clicked.connect(self._gerar)
        topo.addWidget(self.botao_gerar)

        self.botao_exportar = botao("Exportar Excel", "ghost")
        self.botao_exportar.clicked.connect(self._exportar)
        topo.addWidget(self.botao_exportar)

        self.atualizar_icones()

        raiz.addLayout(topo)

        self.paginas = QStackedWidget()
        raiz.addWidget(self.paginas, 1)
        self.paginas.addWidget(self._construir_mes())
        self.paginas.addWidget(self._construir_ano())
        self.atualizar()

    def _construir_mes(self):
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self.aviso_periodo = rotulo("", "muted")
        self.aviso_periodo.setAlignment(Qt.AlignCenter)
        self.aviso_periodo.hide()
        layout.addWidget(self.aviso_periodo)

        self.tabela = QTableWidget()
        self.tabela.setAlternatingRowColors(False)
        self.tabela.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela.verticalHeader().setDefaultSectionSize(30)
        self.tabela.horizontalHeader().setMinimumSectionSize(46)
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabela.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabela.itemClicked.connect(self._celula_clicada)
        self.tabela.itemDoubleClicked.connect(self._celula_dupla)
        layout.addWidget(self.tabela, 1)
        return pagina

    def _construir_ano(self):
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 0, 0)
        self.grade_ano = QGridLayout()
        self.grade_ano.setContentsMargins(0, 0, 0, 0)
        self.grade_ano.setSpacing(10)
        layout.addLayout(self.grade_ano)
        layout.addStretch(1)
        return pagina

    def atualizar(self):
        self.rotulo_edicao.setText(
            f"Edição liberada a partir de "
            f"{self.builder.data_inicio.strftime('%d/%m/%Y')}"
        )
        self._atualizar_tabela()
        self._atualizar_ano()

    def _limpar_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
            elif item.layout() is not None:
                self._limpar_layout(item.layout())

    def _periodo_mes(self):
        inicio = date(self.ano, self.mes, 1)
        fim = date(self.ano, self.mes, monthrange(self.ano, self.mes)[1])
        return inicio, fim

    def _periodo_visivel(self):
        if self.modo_ano:
            return date(self.ano, 1, 1), date(self.ano, 12, 31)
        return self._periodo_mes()

    def _semanas_visiveis(self):
        inicio, fim = self._periodo_mes()
        return self.builder.semanas_do_intervalo(inicio, fim)

    def _abrir_menu_modelos(self):
        menu = self._menu_modelos()
        menu.exec(self.botao_modelos.mapToGlobal(self.botao_modelos.rect().bottomLeft()))

    def _menu_modelos(self):
        menu = QMenu(self)
        for segunda in self._semanas_visiveis():
            fim_semana = segunda + timedelta(days=6)
            texto = (
                f"Sem {segunda.isocalendar().week} · "
                f"{segunda.strftime('%d/%m')} – {fim_semana.strftime('%d/%m')}"
            )
            submenu = menu.addMenu(texto)
            submenu.setEnabled(segunda >= self.builder.data_inicio)
            atual = self.contexto.escala.modelo_da_semana(segunda)
            grupo = QActionGroup(submenu)
            grupo.setExclusive(True)
            acoes = []
            for sigla in SIGLAS_MODELO:
                acao = QAction(f"Modelo {sigla}", submenu)
                acao.setCheckable(True)
                acao.setChecked(atual == sigla)
                acao.triggered.connect(partial(self._trocar_modelo, segunda, sigla))
                acoes.append(acao)
            livre = QAction("Livre (manual)", submenu)
            livre.setCheckable(True)
            livre.setChecked(atual is None)
            livre.triggered.connect(partial(self._trocar_modelo, segunda, None))
            acoes.append(livre)
            for acao in acoes:
                grupo.addAction(acao)
                submenu.addAction(acao)
        return menu

    def _trocar_modelo(self, segunda, sigla, _=False):
        try:
            self.builder.definir_modelo_semana(segunda, sigla)
        except ValueError as erro:
            self.mensagem.emit(str(erro))
            return
        rotulo_texto = "livre" if sigla is None else f"modelo {sigla}"
        self.atualizar()
        self.mensagem.emit(
            f"Semana de {segunda.strftime('%d/%m/%Y')} usando {rotulo_texto}"
        )

    def atualizar_icones(self):
        aplicar_icone(self.botao_modelos, "modelos-semanas")
        aplicar_icone(self.botao_gerar, "escala")
        aplicar_icone(self.botao_exportar, "dados")

    def _atualizar_tabela(self):
        funcionarios = self.contexto.funcionarios.ativos()
        self._funcionarios_visiveis = funcionarios
        inicio, fim = self._periodo_mes()
        inicio = max(inicio, self.builder.data_inicio)
        if inicio > fim:
            self.tabela.hide()
            self.aviso_periodo.setText(
                f"A escala começa em {self.builder.data_inicio.strftime('%d/%m/%Y')}"
            )
            self.aviso_periodo.show()
            return
        self.aviso_periodo.hide()
        self.tabela.show()
        dias = []
        atual = inicio
        while atual <= fim:
            dias.append(atual)
            atual += timedelta(days=1)
        tabela = self.tabela
        tabela.clear()
        tabela.setRowCount(len(funcionarios))
        tabela.setColumnCount(len(dias))
        tabela.setHorizontalHeaderLabels(
            [f"{dia.day}\n{DIAS_SIGLAS[dia.weekday()]}" for dia in dias]
        )
        tabela.setVerticalHeaderLabels([funcionario.nome for funcionario in funcionarios])
        fonte_trabalho = QFont()
        fonte_trabalho.setBold(True)
        for coluna, dia in enumerate(dias):
            trabalhando = self.builder.trabalhando(dia)
            editavel = dia >= self.builder.data_inicio
            for linha, funcionario in enumerate(funcionarios):
                if trabalhando is None:
                    texto, fundo, cor = "", PALETA["SEM_FUNDO"], PALETA["SEM_TEXTO"]
                elif funcionario.id in trabalhando:
                    texto, fundo, cor = "T", PALETA["TRABALHO"], PALETA["TRABALHO_TEXTO"]
                else:
                    texto, fundo, cor = "F", PALETA["FOLGA"], PALETA["FOLGA_TEXTO"]
                item = QTableWidgetItem(texto)
                item.setTextAlignment(Qt.AlignCenter)
                item.setFont(fonte_trabalho)
                item.setBackground(QColor(fundo))
                item.setForeground(QColor(cor))
                item.setData(Qt.UserRole, dia.isoformat())
                if editavel:
                    item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                else:
                    item.setFlags(Qt.ItemIsEnabled)
                    item.setToolTip(
                        f"Período de edição inicia em "
                        f"{self.builder.data_inicio.strftime('%d/%m/%Y')}"
                    )
                tabela.setItem(linha, coluna, item)
        tabela.resizeColumnsToContents()

    def _atualizar_ano(self):
        self._limpar_layout(self.grade_ano)
        for mes in range(1, 13):
            self.grade_ano.addWidget(self._cartao_mes(mes), (mes - 1) // 4, (mes - 1) % 4)

    def _cartao_mes(self, mes):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(10, 8, 10, 10)
        layout.setSpacing(6)
        cabecalho = botao(MESES_NOMES[mes - 1], "ghost")
        cabecalho.clicked.connect(partial(self._abrir_mes, mes))
        layout.addWidget(cabecalho)
        grade = QGridLayout()
        grade.setContentsMargins(0, 0, 0, 0)
        grade.setHorizontalSpacing(3)
        grade.setVerticalSpacing(3)
        for indice, letra in enumerate(("D", "S", "T", "Q", "Q", "S", "S")):
            label = rotulo(letra, "muted")
            label.setAlignment(Qt.AlignCenter)
            grade.addWidget(label, 0, indice)
        inicio = date(self.ano, mes, 1)
        deslocamento = inicio.weekday() + 1
        for dia in range(1, monthrange(self.ano, mes)[1] + 1):
            data = date(self.ano, mes, dia)
            posicao = deslocamento + dia - 1
            label = QLabel(str(dia))
            label.setAlignment(Qt.AlignCenter)
            label.setFixedSize(26, 24)
            label.setStyleSheet(self._estilo_dia(data))
            tooltip = self._tooltip_dia(data)
            if tooltip:
                label.setToolTip(tooltip)
            grade.addWidget(label, 1 + posicao // 7, posicao % 7)
        layout.addLayout(grade)
        return quadro

    def _abrir_mes(self, mes):
        self.mes = mes
        self.campo_mes.setCurrentIndex(mes - 1)
        self.botao_ano.setChecked(False)

    def _estilo_dia(self, data):
        base = (
            "QLabel { border-radius: 4px; font-size: 11px; "
            "color: @COR@; background: @FUNDO@; }"
        )
        trabalhando = self.builder.trabalhando(data)
        if data < self.builder.data_inicio:
            return base.replace("@COR@", PALETA["FORA_TEXTO"]).replace(
                "@FUNDO@", PALETA["FORA_FUNDO"]
            )
        if trabalhando is None:
            return base.replace("@COR@", PALETA["SEM_TEXTO"]).replace(
                "@FUNDO@", PALETA["SEM_FUNDO"]
            )
        return base.replace("@COR@", PALETA["TRABALHO_TEXTO"]).replace(
            "@FUNDO@", PALETA["TRABALHO"]
        )

    def _tooltip_dia(self, data):
        trabalhando = self.builder.trabalhando(data)
        if trabalhando is None:
            if data < self.builder.data_inicio:
                return "Fora do período de edição"
            return "Sem escala definida"
        total = len(self.contexto.funcionarios.ativos())
        return (
            f"{data.strftime('%d/%m/%Y')} · {len(trabalhando)} de "
            f"{total} trabalhando"
        )

    def _ano_alterado(self, valor):
        self.ano = int(valor)
        self.atualizar()

    def _mes_alterado(self, indice):
        self.mes = int(self.campo_mes.itemData(indice))
        self.atualizar()

    def _alternar_modo(self, ativado):
        self.modo_ano = bool(ativado)
        self.paginas.setCurrentIndex(1 if self.modo_ano else 0)
        if self.modo_ano:
            self._atualizar_ano()

    def _celula_clicada(self, item):
        dia = date.fromisoformat(item.data(Qt.UserRole))
        if dia < self.builder.data_inicio:
            self.mensagem.emit(
                f"Edição disponível a partir de "
                f"{self.builder.data_inicio.strftime('%d/%m/%Y')}"
            )
            return
        linha = item.row()
        if linha >= len(self._funcionarios_visiveis):
            return
        funcionario = self._funcionarios_visiveis[linha]
        trabalhando = self.builder.trabalhando(dia) or []
        if funcionario.id in trabalhando:
            novo = [item_id for item_id in trabalhando if item_id != funcionario.id]
            situacao = "folga"
        else:
            novo = list(trabalhando) + [funcionario.id]
            situacao = "trabalho"
        try:
            self.builder.editar_dia(dia, novo)
        except ValueError as erro:
            self.mensagem.emit(str(erro))
            return
        self._atualizar_tabela()
        self._atualizar_ano()
        self.mensagem.emit(
            f"{funcionario.nome}: {situacao} em {dia.strftime('%d/%m/%Y')}"
        )

    def _celula_dupla(self, item):
        dia = date.fromisoformat(item.data(Qt.UserRole))
        if dia < self.builder.data_inicio:
            self.mensagem.emit(
                f"Edição disponível a partir de "
                f"{self.builder.data_inicio.strftime('%d/%m/%Y')}"
            )
            return
        dialogo = DiaDialog(
            dia,
            self.contexto.funcionarios.ativos(),
            self.builder.trabalhando(dia) or [],
            self,
        )
        if not dialogo.exec():
            return
        if dialogo.usou_modelo:
            try:
                self.builder.usar_modelo_da_semana(dia)
            except ValueError as erro:
                self.mensagem.emit(str(erro))
                return
            self.mensagem.emit(f"{dia.strftime('%d/%m/%Y')} voltou ao modelo da semana")
        else:
            try:
                self.builder.editar_dia(dia, dialogo.trabalhando())
            except ValueError as erro:
                self.mensagem.emit(str(erro))
                return
            self.mensagem.emit(f"{dia.strftime('%d/%m/%Y')} atualizado")
        self.atualizar()

    def _gerar(self):
        inicio, fim = self._periodo_visivel()
        if inicio < self.builder.data_inicio:
            inicio = self.builder.data_inicio
        dialogo = GerarEscalaDialog(inicio, fim, self)
        if not dialogo.exec():
            return
        try:
            self.builder.gerar_intervalo(inicio, fim, dialogo.sequencia_retornada())
        except ValueError as erro:
            self.mensagem.emit(str(erro))
            return
        self.atualizar()
        self.mensagem.emit(
            f"Escala gerada de {inicio.strftime('%d/%m/%Y')} a "
            f"{fim.strftime('%d/%m/%Y')}"
        )

    def _exportar(self):
        inicio, fim = self._periodo_visivel()
        if inicio < self.builder.data_inicio:
            inicio = self.builder.data_inicio
        if self.modo_ano:
            nome_padrao = f"escala-{self.ano}.xlsx"
        else:
            nome_padrao = f"escala-{self.ano}-{self.mes:02d}.xlsx"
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
            self.builder.resolver_dia,
        )
        self.mensagem.emit(f"Planilha exportada: {caminho}")
