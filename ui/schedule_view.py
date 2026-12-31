from calendar import monthrange
from datetime import date, timedelta
from functools import partial
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction, QActionGroup, QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView,
    QAbstractScrollArea,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QSpinBox,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.excel_exporter import ExportadorExcel
from core.models import DIAS_SIGLAS, MESES_NOMES, PADRAO_DATA_FIM, SIGLAS_MODELO
from ui.dialogs import (
    DiaDialog,
    EscolherModeloDialog,
    EsquemaFuncionarioDialog,
    ExportarSemanaDialog,
    GerarEscalaDialog,
)
from ui.icons import aplicar_icone
from ui.theme import PALETA
from ui.widgets import botao, cartao, rotulo


class AgendaView(QWidget):
    mensagem = Signal(str)

    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ano = self.builder.data_inicio.year
        self.semana = self._limite_inicial()
        self.modo_ano = False
        self._funcionarios_visiveis = []
        self._construir()

    @property
    def builder(self):
        return self.contexto.builder

    def _limite_inicial(self):
        return self.builder.segunda_da_semana(self.builder.data_inicio)

    def _limite_final(self):
        return self.builder.segunda_da_semana(PADRAO_DATA_FIM)

    def _semana_atual(self):
        alvo = self.builder.segunda_da_semana(date.today())
        return min(max(alvo, self._limite_inicial()), self._limite_final())

    def ir_para_semana_atual(self):
        if self.modo_ano:
            self.botao_ano.setChecked(False)
        self.semana = self._semana_atual()
        self.atualizar()

    def _construir(self):
        raiz = QVBoxLayout(self)
        raiz.setContentsMargins(16, 14, 16, 14)
        raiz.setSpacing(10)

        topo = QHBoxLayout()
        topo.setSpacing(8)
        topo.addWidget(rotulo("Escala", "titulo"))
        topo.addStretch(1)

        self.botao_modelos = botao("Modelo da semana", "ghost")
        self.botao_modelos.clicked.connect(self._abrir_menu_modelos)
        topo.addWidget(self.botao_modelos)

        self.botao_ano = botao("Visão anual", "ghost")
        self.botao_ano.setCheckable(True)
        self.botao_ano.toggled.connect(self._alternar_modo)
        topo.addWidget(self.botao_ano)

        self.combo_esquema = QComboBox()
        self.combo_esquema.hide()
        topo.addWidget(self.combo_esquema)

        self.botao_esquema = botao("Esq. funcionário", "ghost")
        self.botao_esquema.clicked.connect(self._abrir_esquema)
        self.botao_esquema.hide()
        topo.addWidget(self.botao_esquema)

        self.botao_gerar = botao("Gerar escala...", "ghost")
        self.botao_gerar.clicked.connect(self._gerar)
        topo.addWidget(self.botao_gerar)

        self.botao_aplicar = botao("Aplicar um modelo", "ghost")
        self.botao_aplicar.clicked.connect(self._aplicar_modelo)
        topo.addWidget(self.botao_aplicar)

        self.botao_salvar = botao("Salvar semana", "ghost")
        self.botao_salvar.clicked.connect(self._salvar_semana)
        topo.addWidget(self.botao_salvar)

        self.botao_exportar = botao("Exportar Excel", "ghost")
        self.botao_exportar.clicked.connect(self._exportar)
        topo.addWidget(self.botao_exportar)

        raiz.addLayout(topo)

        navegacao = QHBoxLayout()
        navegacao.setSpacing(8)

        self.botao_sem_ant = botao("", "ghost")
        self.botao_sem_ant.setFixedWidth(46)
        self.botao_sem_ant.setToolTip("Semana anterior")
        self.botao_sem_ant.clicked.connect(self._semana_anterior)
        navegacao.addWidget(self.botao_sem_ant)

        self.rotulo_semana = rotulo("", "secao")
        navegacao.addWidget(self.rotulo_semana)

        self.botao_sem_prox = botao("", "ghost")
        self.botao_sem_prox.setFixedWidth(46)
        self.botao_sem_prox.setToolTip("Próxima semana")
        self.botao_sem_prox.clicked.connect(self._semana_proxima)
        navegacao.addWidget(self.botao_sem_prox)

        self.atualizar_icones()

        self.campo_ano = QSpinBox()
        self.campo_ano.setRange(self.builder.data_inicio.year, PADRAO_DATA_FIM.year)
        self.campo_ano.setValue(self.ano)
        self.campo_ano.valueChanged.connect(self._ano_alterado)
        navegacao.addWidget(self.campo_ano)

        self.campo_busca = QLineEdit()
        self.campo_busca.setPlaceholderText("Buscar funcionário...")
        self.campo_busca.setClearButtonEnabled(True)
        self.campo_busca.textChanged.connect(self._buscar)
        navegacao.addWidget(self.campo_busca)

        navegacao.addStretch(1)

        self.rotulo_edicao = rotulo("", "muted")
        navegacao.addWidget(self.rotulo_edicao)

        raiz.addLayout(navegacao)

        self.quadro_busca = cartao()
        layout_busca = QVBoxLayout(self.quadro_busca)
        layout_busca.setContentsMargins(12, 10, 12, 12)
        layout_busca.setSpacing(6)
        self.rotulo_busca = rotulo("", "muted")
        layout_busca.addWidget(self.rotulo_busca)
        self.tabela_busca = QTableWidget(0, 3)
        self.tabela_busca.setHorizontalHeaderLabels(["Funcionário", "Trabalha", "Folga"])
        self.tabela_busca.verticalHeader().setVisible(False)
        self.tabela_busca.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tabela_busca.setSelectionMode(QAbstractItemView.NoSelection)
        self.tabela_busca.setShowGrid(False)
        self.tabela_busca.setSizeAdjustPolicy(QAbstractScrollArea.AdjustToContents)
        self.tabela_busca.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        cabecalho_busca = self.tabela_busca.horizontalHeader()
        cabecalho_busca.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        cabecalho_busca.setSectionResizeMode(1, QHeaderView.Stretch)
        cabecalho_busca.setSectionResizeMode(2, QHeaderView.Stretch)
        layout_busca.addWidget(self.tabela_busca)
        self.quadro_busca.hide()
        raiz.addWidget(self.quadro_busca)

        self.paginas = QStackedWidget()
        raiz.addWidget(self.paginas, 1)
        self.paginas.addWidget(self._construir_semana())
        self.paginas.addWidget(self._construir_ano())
        self.atualizar()

    def _construir_semana(self):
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
        self.tabela.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.tabela.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tabela.itemClicked.connect(self._celula_clicada)
        self.tabela.itemDoubleClicked.connect(self._celula_dupla)
        self.rotulo_modelo_semana = rotulo("", "secao")
        self.rotulo_modelo_semana.setParent(self.tabela)
        self.rotulo_modelo_semana.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.rotulo_modelo_semana.setAlignment(Qt.AlignCenter)
        self.rotulo_modelo_semana.move(6, 6)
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
        self.semana = min(
            max(self.semana, self._limite_inicial()), self._limite_final()
        )
        if not self.modo_ano and self.ano != self.semana.year:
            self.ano = self.semana.year
            self.campo_ano.blockSignals(True)
            self.campo_ano.setValue(self.ano)
            self.campo_ano.blockSignals(False)
        self.rotulo_edicao.setText(
            f"Edição liberada a partir de "
            f"{self.builder.data_inicio.strftime('%d/%m/%Y')}"
        )
        dias = self._dias_visiveis()
        if dias:
            fim_semana = min(self.semana + timedelta(days=6), PADRAO_DATA_FIM)
            self.rotulo_semana.setText(
                f"Semana de {dias[0].strftime('%d/%m/%Y')} a "
                f"{fim_semana.strftime('%d/%m/%Y')}"
            )
        self.botao_sem_ant.setEnabled(self.semana > self._limite_inicial())
        self.botao_sem_prox.setEnabled(self.semana < self._limite_final())
        self.rotulo_modelo_semana.setText(self._estado_semana())
        self._atualizar_tabela()
        self._atualizar_ano()
        self._atualizar_combo_esquema()
        self._buscar(self.campo_busca.text())

    def _limpar_layout(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.hide()
                widget.deleteLater()
            elif item.layout() is not None:
                self._limpar_layout(item.layout())

    def _dias_visiveis(self):
        inicio = max(self.semana, self.builder.data_inicio)
        fim = min(self.semana + timedelta(days=6), PADRAO_DATA_FIM)
        if inicio > fim:
            return []
        return [inicio + timedelta(days=n) for n in range((fim - inicio).days + 1)]

    def _semana_anterior(self):
        if self.modo_ano:
            self.botao_ano.setChecked(False)
        self.semana = max(self.semana - timedelta(days=7), self._limite_inicial())
        self.atualizar()

    def _semana_proxima(self):
        if self.modo_ano:
            self.botao_ano.setChecked(False)
        self.semana = min(self.semana + timedelta(days=7), self._limite_final())
        self.atualizar()

    def _periodo_visivel(self):
        if self.modo_ano:
            return date(self.ano, 1, 1), date(self.ano, 12, 31)
        dias = self._dias_visiveis()
        if not dias:
            return self.builder.data_inicio, self.builder.data_inicio
        return dias[0], dias[-1]

    def _semanas_visiveis(self):
        inicio = date(self.semana.year, self.semana.month, 1)
        fim = date(
            self.semana.year, self.semana.month, monthrange(self.semana.year, self.semana.month)[1]
        )
        return self.builder.semanas_do_intervalo(inicio, fim)

    @staticmethod
    def _datas_texto(dias, sem_escala):
        if dias:
            return ", ".join(dia.strftime("%d/%m") for dia in dias)
        if sem_escala:
            return "sem escala"
        return "—"

    def _buscar(self, texto):
        consulta = texto.strip().casefold()
        if not consulta:
            self.quadro_busca.hide()
            return
        self.quadro_busca.show()
        dias = self._dias_visiveis()
        if dias:
            self.rotulo_busca.setText(
                f"\"{texto.strip()}\" · de {dias[0].strftime('%d/%m/%Y')} a "
                f"{dias[-1].strftime('%d/%m/%Y')}"
            )
        funcionarios = [
            funcionario
            for funcionario in self.contexto.funcionarios.ativos()
            if consulta in funcionario.nome.casefold()
        ]
        if not funcionarios:
            self.rotulo_busca.setText(f"Nenhum funcionário para \"{texto.strip()}\"")
        self.tabela_busca.setRowCount(len(funcionarios))
        for linha, funcionario in enumerate(funcionarios):
            trabalha = []
            folga = []
            sem_escala = []
            for dia in dias:
                situacao = self.builder.trabalhando(dia)
                if situacao is None:
                    sem_escala.append(dia)
                elif funcionario.id in situacao:
                    trabalha.append(dia)
                else:
                    folga.append(dia)
            self.tabela_busca.setItem(linha, 0, QTableWidgetItem(funcionario.nome))
            self.tabela_busca.setItem(linha, 1, QTableWidgetItem(self._datas_texto(trabalha, sem_escala)))
            self.tabela_busca.setItem(linha, 2, QTableWidgetItem(self._datas_texto(folga, sem_escala)))
        self.tabela_busca.resizeRowsToContents()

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
        aplicar_icone(self.botao_modelos, "layers")
        aplicar_icone(self.botao_ano, "calendar")
        aplicar_icone(self.botao_esquema, "user")
        aplicar_icone(self.botao_gerar, "zap")
        aplicar_icone(self.botao_aplicar, "check-circle")
        aplicar_icone(self.botao_salvar, "save")
        aplicar_icone(self.botao_exportar, "file-text")
        aplicar_icone(self.botao_sem_ant, "chevron-left")
        aplicar_icone(self.botao_sem_prox, "chevron-right")

    def _atualizar_tabela(self):
        funcionarios = self.contexto.funcionarios.ativos()
        self._funcionarios_visiveis = funcionarios
        dias = self._dias_visiveis()
        if not dias:
            self.tabela.hide()
            self.aviso_periodo.setText(
                f"A escala começa em {self.builder.data_inicio.strftime('%d/%m/%Y')}"
            )
            self.aviso_periodo.show()
            return
        self.aviso_periodo.hide()
        self.tabela.show()
        self.tabela.verticalHeader().setStyleSheet(
            f"QHeaderView {{ background: {PALETA['FORA_FUNDO']}; }}"
            f"QHeaderView::section {{ background: {PALETA['SEM_FUNDO']}; "
            f"color: {PALETA['TEXTO']}; "
            f"border-right: 1px solid {PALETA['BORDA_SUTIL']}; "
            f"border-bottom: 1px solid {PALETA['BORDA_SUTIL']}; }}"
        )
        self.rotulo_modelo_semana.move(6, 6)
        self.rotulo_modelo_semana.raise_()
        tabela = self.tabela
        tabela.clear()
        tabela.setRowCount(len(funcionarios))
        tabela.setColumnCount(len(dias))
        tabela.setHorizontalHeaderLabels(
            [f"{dia.day:02d}/{dia.month:02d}\n{DIAS_SIGLAS[dia.weekday()]}" for dia in dias]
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
        alvo = self.builder.segunda_da_semana(date(self.ano, mes, 1))
        self.semana = min(max(alvo, self._limite_inicial()), self._limite_final())
        self.botao_ano.setChecked(False)
        self.atualizar()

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
        if not self.modo_ano:
            alvo = self.builder.segunda_da_semana(date(self.ano, 1, 1))
            self.semana = min(max(alvo, self._limite_inicial()), self._limite_final())
        self.atualizar()

    def _alternar_modo(self, ativado):
        self.modo_ano = bool(ativado)
        self.paginas.setCurrentIndex(1 if self.modo_ano else 0)
        self.combo_esquema.setVisible(self.modo_ano)
        self.botao_esquema.setVisible(self.modo_ano)
        if self.modo_ano:
            self._atualizar_ano()

    def _atualizar_combo_esquema(self):
        atual = self.combo_esquema.currentData()
        funcionarios = self.contexto.funcionarios.ativos()
        ids = [item.id for item in funcionarios]
        existentes = [
            self.combo_esquema.itemData(indice)
            for indice in range(self.combo_esquema.count())
        ]
        if existentes == ids:
            return
        self.combo_esquema.clear()
        for funcionario in funcionarios:
            self.combo_esquema.addItem(funcionario.nome, funcionario.id)
        if atual is not None:
            indice = self.combo_esquema.findData(atual)
            if indice >= 0:
                self.combo_esquema.setCurrentIndex(indice)

    def _abrir_esquema(self):
        funcionario_id = self.combo_esquema.currentData()
        if funcionario_id is None:
            self.mensagem.emit("Cadastre funcionários para ver o esquema")
            return
        dialogo = EsquemaFuncionarioDialog(
            self.contexto, funcionario_id, self.ano, parent=self
        )
        dialogo.exec()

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
        self.rotulo_modelo_semana.setText(self._estado_semana())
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
        semanas = self.builder.semanas_do_intervalo(
            self._limite_inicial(), self._limite_final()
        )
        if not semanas:
            return
        indice = semanas.index(self.semana) if self.semana in semanas else 0
        dialogo = ExportarSemanaDialog(semanas, indice, self)
        if not dialogo.exec():
            return
        inicio = dialogo.semana()
        caminho = self._pedir_caminho(f"semana-{inicio.strftime('%Y%m%d')}.xlsx")
        if not caminho:
            return
        if not caminho.lower().endswith(".xlsx"):
            caminho += ".xlsx"
        sigla = self.contexto.escala.modelo_da_semana(inicio)
        ExportadorExcel().exportar_semana(
            caminho,
            inicio,
            self.contexto.funcionarios.ativos(),
            self.builder.resolver_dia,
            f"Modelo {sigla.upper()}" if sigla else "",
        )
        self.mensagem.emit(f"Planilha exportada: {caminho}")

    def _pedir_caminho(self, nome_padrao):
        caminho, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar escala",
            str(Path.home() / nome_padrao),
            "Planilha Excel (*.xlsx)",
        )
        return caminho

    def _salvar_semana(self):
        inicio = self.semana
        fim = min(inicio + timedelta(days=6), PADRAO_DATA_FIM)
        sigla = self._pedir_modelo("Qual é esse modelo? A, B, C ou D")
        if sigla is None:
            return
        if not self._confirmar("Tem certeza?"):
            return
        try:
            self._gravar_modelo_da_semana(inicio, sigla)
        except ValueError as erro:
            self.mensagem.emit(str(erro))
            return
        texto = (
            f"Semana {inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
            f" · modelo {sigla.upper()}"
        )
        self.contexto.historico.salvar(texto)
        self.atualizar()
        self.mensagem.emit(f"Ponto salvo: {texto}")

    def _pedir_modelo(self, pergunta):
        dialogo = EscolherModeloDialog(pergunta, parent=self)
        if not dialogo.exec():
            return None
        return dialogo.sigla()

    def _gravar_modelo_da_semana(self, inicio, sigla):
        for posicao in range(7):
            dia = inicio + timedelta(days=posicao)
            if dia > PADRAO_DATA_FIM:
                break
            resolvido = self.builder.resolver_dia(dia)
            self.contexto.modelos.definir_dia(
                sigla, posicao, resolvido if resolvido is not None else []
            )
            if dia >= self.builder.data_inicio:
                self.contexto.escala.limpar_dia(dia)
        self.contexto.escala.definir_modelo_semana(inicio, sigla)

    def _aplicar_modelo(self):
        inicio = self.semana
        sigla = self._pedir_modelo("Aplicar um modelo nesta semana")
        if sigla is None:
            return
        try:
            for posicao in range(7):
                dia = inicio + timedelta(days=posicao)
                if dia < self.builder.data_inicio or dia > PADRAO_DATA_FIM:
                    continue
                self.builder.usar_modelo_da_semana(dia)
            self.builder.definir_modelo_semana(inicio, sigla)
        except ValueError as erro:
            self.mensagem.emit(str(erro))
            return
        fim = min(inicio + timedelta(days=6), PADRAO_DATA_FIM)
        self.atualizar()
        self.mensagem.emit(
            f"Modelo {sigla.upper()} aplicado na semana de "
            f"{inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        )

    def _estado_semana(self):
        sigla = self.contexto.escala.modelo_da_semana(self.semana)
        if sigla:
            return f"mod {sigla.upper()}"
        for posicao in range(7):
            dia = self.semana + timedelta(days=posicao)
            if dia > PADRAO_DATA_FIM:
                break
            if self.contexto.escala.obter_dia(dia) is not None:
                return "livre"
        return "vazia"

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
