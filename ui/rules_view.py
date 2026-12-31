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
    QSpinBox,
    QStackedWidget,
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
    "folga_semanal": "Folgas por semana (por funcionário)",
    "folga_domingo_mensal": "Domingos de folga por mês (por funcionário)",
    "domingo_alternado": "Domingos alternados (por funcionário)",
    "cobertura_minima": "Mínimo trabalhando por dia (por grupo)",
    "folga_simultanea_maxima": "Máximo folgando no dia (por grupo)",
}


class RegraDialog(QDialog):
    def __init__(self, regra=None, parent=None):
        super().__init__(parent)
        self._parametros_originais = dict(regra.parametros) if regra else {}
        self._filtros_originais = dict(regra.filtros) if regra else {}
        self.setWindowTitle("Regra")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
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
        self.pilha = QStackedWidget()
        self.pilha.addWidget(self._pagina_folga_semanal())
        self.pilha.addWidget(self._pagina_domingo_mensal())
        self.pilha.addWidget(self._pagina_domingo_alternado())
        self.pilha.addWidget(self._pagina_cobertura())
        self.pilha.addWidget(self._pagina_folga_simultanea())
        self.campo_tipo.currentIndexChanged.connect(self.pilha.setCurrentIndex)
        layout.addWidget(self.pilha)
        layout.addWidget(rotulo("Para quais funcionários (opcional)", "secao"))
        form_filtros = QFormLayout()
        form_filtros.setSpacing(10)
        self.campo_sexo_filtro = QComboBox()
        self.campo_sexo_filtro.addItem("Todos", "")
        self.campo_sexo_filtro.addItem("Feminino", "F")
        self.campo_sexo_filtro.addItem("Masculino", "M")
        self.campo_grupos_filtro = QLineEdit()
        self.campo_grupos_filtro.setPlaceholderText("ex.: balanca, caixa (opcional)")
        form_filtros.addRow("Sexo", self.campo_sexo_filtro)
        form_filtros.addRow("Grupos", self.campo_grupos_filtro)
        layout.addLayout(form_filtros)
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
            self._carregar(regra)

    def _pagina(self):
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        formulario = QFormLayout()
        formulario.setSpacing(10)
        layout.addLayout(formulario)
        return pagina, layout, formulario

    def _dica(self, texto):
        dica = rotulo(texto, "muted")
        dica.setWordWrap(True)
        return dica

    def _pagina_folga_semanal(self):
        pagina, layout, formulario = self._pagina()
        self.spin_dias = QSpinBox()
        self.spin_dias.setRange(0, 7)
        self.spin_dias.setValue(2)
        formulario.addRow("Folgas por semana", self.spin_dias)
        layout.addWidget(
            self._dica("Vale para cada funcionário selecionado nos filtros abaixo.")
        )
        return pagina

    def _pagina_domingo_mensal(self):
        pagina, layout, formulario = self._pagina()
        self.spin_minimo_domingo = QSpinBox()
        self.spin_minimo_domingo.setRange(0, 31)
        self.spin_minimo_domingo.setValue(1)
        formulario.addRow("Domingos de folga por mês", self.spin_minimo_domingo)
        layout.addWidget(
            self._dica("Vale para cada funcionário selecionado nos filtros abaixo.")
        )
        return pagina

    def _pagina_domingo_alternado(self):
        pagina, layout, formulario = self._pagina()
        layout.addWidget(
            self._dica(
                "Alterna o domingo de folga entre os funcionários "
                "selecionados nos filtros abaixo."
            )
        )
        return pagina

    def _pagina_cobertura(self):
        pagina, layout, formulario = self._pagina()
        self.campo_grupos_cobertura = QLineEdit()
        self.campo_grupos_cobertura.setPlaceholderText("ex.: balanca, caixa")
        self.spin_minimo_grupo = QSpinBox()
        self.spin_minimo_grupo.setRange(0, 99)
        self.spin_minimo_grupo.setValue(1)
        formulario.addRow("Grupos (separados por vírgulas)", self.campo_grupos_cobertura)
        formulario.addRow("Mínimo trabalhando por dia", self.spin_minimo_grupo)
        layout.addWidget(self._dica("Uma regra é criada para cada grupo informado."))
        return pagina

    def _pagina_folga_simultanea(self):
        pagina, layout, formulario = self._pagina()
        self.campo_grupos_folga = QLineEdit()
        self.campo_grupos_folga.setPlaceholderText("ex.: entregadores, caixa")
        self.spin_maximo_folgas = QSpinBox()
        self.spin_maximo_folgas.setRange(0, 99)
        self.spin_maximo_folgas.setValue(1)
        formulario.addRow("Grupos (separados por vírgulas)", self.campo_grupos_folga)
        formulario.addRow("Máximo folgando ao mesmo tempo", self.spin_maximo_folgas)
        layout.addWidget(self._dica("Uma regra é criada para cada grupo informado."))
        return pagina

    def _carregar(self, regra):
        self.setWindowTitle("Editar regra")
        self.campo_nome.setText(regra.nome)
        indice = TIPOS_REGRA.index(regra.tipo) if regra.tipo in TIPOS_REGRA else 0
        self.campo_tipo.setCurrentIndex(indice)
        self.pilha.setCurrentIndex(indice)
        self.campo_ativo.setChecked(regra.ativo)
        parametros = regra.parametros or {}
        self.spin_dias.setValue(self._inteiro(parametros.get("dias"), 2))
        self.spin_minimo_domingo.setValue(
            self._inteiro(parametros.get("minimo"), 1)
        )
        self.spin_minimo_grupo.setValue(self._inteiro(parametros.get("minimo"), 1))
        self.spin_maximo_folgas.setValue(
            self._inteiro(parametros.get("maximo_folgas"), 1)
        )
        grupo = str(parametros.get("grupo") or "")
        self.campo_grupos_cobertura.setText(grupo)
        self.campo_grupos_folga.setText(grupo)
        filtros = regra.filtros or {}
        sexo = str(filtros.get("sexo") or "")
        indice_sexo = next(
            (
                i
                for i in range(self.campo_sexo_filtro.count())
                if self.campo_sexo_filtro.itemData(i) == sexo
            ),
            0,
        )
        self.campo_sexo_filtro.setCurrentIndex(indice_sexo)
        self.campo_grupos_filtro.setText(
            ", ".join(str(item) for item in (filtros.get("grupos") or []))
        )

    def _aceitar(self):
        tipo = self.campo_tipo.currentData()
        parametros = {}
        if tipo == "folga_semanal":
            parametros["dias"] = self.spin_dias.value()
        elif tipo == "folga_domingo_mensal":
            parametros["minimo"] = self.spin_minimo_domingo.value()
        elif tipo == "cobertura_minima":
            grupos = self._separar(self.campo_grupos_cobertura.text())
            if not grupos:
                self.rotulo_erro.setText("Informe pelo menos um grupo.")
                return
            parametros["grupos"] = grupos
            parametros["minimo"] = self.spin_minimo_grupo.value()
        elif tipo == "folga_simultanea_maxima":
            grupos = self._separar(self.campo_grupos_folga.text())
            if not grupos:
                self.rotulo_erro.setText("Informe pelo menos um grupo.")
                return
            parametros["grupos"] = grupos
            parametros["maximo_folgas"] = self.spin_maximo_folgas.value()
        geridos = {"dias", "minimo", "maximo_folgas", "grupo", "grupos"}
        parametros = {
            **{
                chave: valor
                for chave, valor in self._parametros_originais.items()
                if chave not in geridos
            },
            **parametros,
        }
        validacao = dict(parametros)
        if "grupos" in validacao:
            validacao["grupo"] = validacao["grupos"][0]
        try:
            validar_regra(tipo, validacao)
        except (ValueError, TypeError) as erro:
            self.rotulo_erro.setText(str(erro))
            return
        filtros = {
            chave: valor
            for chave, valor in self._filtros_originais.items()
            if chave not in {"sexo", "grupos"}
        }
        sexo = self.campo_sexo_filtro.currentData()
        if sexo:
            filtros["sexo"] = sexo
        grupos_filtro = self._separar(self.campo_grupos_filtro.text())
        if grupos_filtro:
            filtros["grupos"] = grupos_filtro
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

    @staticmethod
    def _separar(texto):
        resultado = []
        for item in str(texto or "").split(","):
            valor = item.strip()
            if valor and valor not in resultado:
                resultado.append(valor)
        return resultado

    @staticmethod
    def _inteiro(valor, padrao):
        try:
            return int(valor)
        except (TypeError, ValueError):
            return padrao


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

    @staticmethod
    def _expandir(dados):
        parametros = dict(dados.get("parametros") or {})
        grupos = parametros.pop("grupos", None)
        if not grupos:
            return [dados]
        itens = []
        for grupo in grupos:
            item = dict(dados)
            item["parametros"] = {**parametros, "grupo": grupo}
            if len(grupos) > 1:
                item["nome"] = f"{dados['nome']} ({grupo})"
            itens.append(item)
        return itens

    def _adicionar(self):
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        dialogo = RegraDialog(parent=self)
        if not dialogo.exec():
            return
        dados = dialogo.dados()
        itens = self._expandir(dados)
        for item in itens:
            self.contexto.regras.adicionar(**item)
        self.refresh()
        if len(itens) == 1:
            self.ao_notificar(f"Regra {dados['nome']} adicionada")
        else:
            self.ao_notificar(f"{len(itens)} regras adicionadas")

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
        itens = self._expandir(dialogo.dados())
        self.contexto.regras.atualizar(regra_id, itens[0])
        for item in itens[1:]:
            self.contexto.regras.adicionar(**item)
        self.refresh()
        if len(itens) == 1:
            self.ao_notificar(f"Regra {regra.nome} atualizada")
        else:
            self.ao_notificar(
                f"Regra {regra.nome} atualizada; {len(itens) - 1} nova(s) criada(s)"
            )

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
