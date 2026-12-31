import json
from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMessageBox,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import MESES_NOMES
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
    def __init__(self, regra=None, parent=None, grupos_sugeridos=None):
        super().__init__(parent)
        self._filtros_originais = dict(regra.filtros) if regra else {}
        self.setWindowTitle("Mínimo por grupo")
        self.setMinimumWidth(480)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        form = QFormLayout()
        form.setSpacing(10)
        self.campo_nome = QLineEdit()
        self.campo_nome.setPlaceholderText("ex.: mínimo na balança (opcional)")
        self.campo_grupos = QLineEdit()
        self.campo_grupos.setPlaceholderText("ex.: balanca, caixa")
        if grupos_sugeridos:
            completer = QCompleter(list(grupos_sugeridos), self)
            completer.setCaseSensitivity(Qt.CaseInsensitive)
            self.campo_grupos.setCompleter(completer)
        self.spin_minimo = QSpinBox()
        self.spin_minimo.setRange(0, 99)
        self.spin_minimo.setValue(1)
        self.campo_ativo = QCheckBox("Ativa")
        self.campo_ativo.setChecked(True)
        form.addRow("Nome (opcional)", self.campo_nome)
        form.addRow("Grupos (separados por vírgulas)", self.campo_grupos)
        form.addRow("Mínimo trabalhando por dia", self.spin_minimo)
        form.addRow("", self.campo_ativo)
        layout.addLayout(form)
        dica = rotulo(
            "Digite ou escolha o grupo; separando por vírgulas, "
            "uma regra é criada para cada grupo.",
            "muted",
        )
        dica.setWordWrap(True)
        layout.addWidget(dica)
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

    def _carregar(self, regra):
        self.setWindowTitle("Editar regra")
        self.campo_nome.setText(regra.nome)
        parametros = regra.parametros or {}
        self.campo_grupos.setText(str(parametros.get("grupo") or ""))
        self.spin_minimo.setValue(self._inteiro(parametros.get("minimo"), 1))
        self.campo_ativo.setChecked(regra.ativo)

    def _aceitar(self):
        grupos = self._separar(self.campo_grupos.text())
        if not grupos:
            self.rotulo_erro.setText("Informe pelo menos um grupo.")
            return
        minimo = self.spin_minimo.value()
        try:
            validar_regra("cobertura_minima", {"grupo": grupos[0], "minimo": minimo})
        except (ValueError, TypeError) as erro:
            self.rotulo_erro.setText(str(erro))
            return
        nome = self.campo_nome.text().strip()
        if not nome:
            nome = f"Mínimo {minimo} trabalhando"
            if len(grupos) == 1:
                nome += f" ({grupos[0]})"
        self._dados = {
            "nome": nome,
            "tipo": "cobertura_minima",
            "ativo": self.campo_ativo.isChecked(),
            "parametros": {"grupos": grupos, "minimo": minimo},
            "filtros": dict(self._filtros_originais),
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


def _eh_regra_fixa(regra):
    if regra.tipo == "folga_semanal":
        return regra.parametros.get("dias") == 2
    if regra.tipo == "folga_domingo_mensal":
        return regra.parametros.get("minimo") == 1
    if regra.tipo == "domingo_alternado":
        return (regra.filtros or {}).get("sexo") == "F"
    return False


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

    def _grupos_sugeridos(self):
        grupos = set()
        for funcionario in self.contexto.funcionarios.listar():
            grupos.update(funcionario.grupos)
        return sorted(grupos)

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
        dialogo = RegraDialog(parent=self, grupos_sugeridos=self._grupos_sugeridos())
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
        if _eh_regra_fixa(regra):
            self.ao_notificar("Essa regra é fixa e não pode ser editada")
            return
        if regra.tipo != "cobertura_minima":
            self.ao_notificar("Somente o mínimo por grupo pode ser editado aqui")
            return
        if not auth.pedir_autenticacao(self.contexto, self):
            return
        dialogo = RegraDialog(
            regra, parent=self, grupos_sugeridos=self._grupos_sugeridos()
        )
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
        if _eh_regra_fixa(regra):
            self.ao_notificar("Essa regra é fixa e não pode ser removida")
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
