from calendar import monthrange
from datetime import date, timedelta

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLineEdit,
    QRadioButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.models import DIAS_NOMES, MESES_NOMES, SIGLAS_MODELO
from ui.icons import aplicar_icone
from ui.theme import PALETA
from ui.widgets import botao, rotulo


class DiaDialog(QDialog):
    def __init__(self, dia, funcionarios, trabalhando, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Editar dia")
        self.setMinimumWidth(380)
        self.usou_modelo = False
        self._marcas = {}
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        titulo = rotulo(
            f"{DIAS_NOMES[dia.weekday()]}, {dia.day} de {MESES_NOMES[dia.month - 1]} de {dia.year}",
            "titulo",
        )
        layout.addWidget(titulo)
        dica = rotulo("Marque quem trabalha no dia.", "muted")
        layout.addWidget(dica)
        conteudo = QWidget()
        interna = QVBoxLayout(conteudo)
        interna.setSpacing(6)
        if not funcionarios:
            interna.addWidget(rotulo("Nenhum funcionário cadastrado.", "muted"))
        for funcionario in funcionarios:
            marca = QCheckBox(funcionario.nome)
            marca.setChecked(funcionario.id in trabalhando)
            marca.setEnabled(funcionario.ativo)
            self._marcas[funcionario.id] = marca
            interna.addWidget(marca)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(conteudo)
        layout.addWidget(area, 1)
        botoes = QHBoxLayout()
        usar_modelo = botao("Usar modelo da semana", "ghost")
        aplicar_icone(usar_modelo, "layers")
        usar_modelo.clicked.connect(self._usar_modelo)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
        confirmar = botao("Salvar", "primario")
        aplicar_icone(confirmar, "save")
        confirmar.setDefault(True)
        confirmar.clicked.connect(self.accept)
        botoes.addWidget(usar_modelo)
        botoes.addStretch(1)
        botoes.addWidget(cancelar)
        botoes.addWidget(confirmar)
        layout.addLayout(botoes)

    def _usar_modelo(self):
        self.usou_modelo = True
        self.accept()

    def trabalhando(self):
        return [
            funcionario_id
            for funcionario_id, marca in self._marcas.items()
            if marca.isChecked()
        ]


class GerarEscalaDialog(QDialog):
    def __init__(self, de, ate, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Gerar escala")
        self.setMinimumWidth(400)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo("Gerar escala com modelos de semana", "titulo"))
        periodo = rotulo(
            f"Período: {de.strftime('%d/%m/%Y')} a {ate.strftime('%d/%m/%Y')}",
            "muted",
        )
        layout.addWidget(periodo)
        layout.addWidget(rotulo("Sequência de modelos (a, b, c ou d):"))
        self.campo_sequencia = QLineEdit("a")
        self.campo_sequencia.setPlaceholderText("ex.: a,b,c,d")
        layout.addWidget(self.campo_sequencia)
        aviso = rotulo("As edições manuais do período serão substituídas.", "muted")
        layout.addWidget(aviso)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Gerar")
        aplicar_icone(botoes.button(QDialogButtonBox.Ok), "zap")
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self._aceitar)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)
        self._erro = None

    def _aceitar(self):
        sequencia = [item.strip() for item in self.campo_sequencia.text().split(",")]
        sequencia = [item for item in sequencia if item]
        if not sequencia:
            self.campo_sequencia.setStyleSheet(f"border-color: {PALETA['ERRO']};")
            return
        invalidos = [item for item in sequencia if item not in ("a", "b", "c", "d")]
        if invalidos:
            self.campo_sequencia.setStyleSheet(f"border-color: {PALETA['ERRO']};")
            return
        self.sequencia = sequencia
        self.accept()

    def sequencia_retornada(self):
        return getattr(self, "sequencia", ["a"])


class ExportarSemanaDialog(QDialog):
    def __init__(self, semanas, indice_padrao=0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Baixar escala")
        self.setMinimumWidth(440)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo("Escolha a semana para baixar", "titulo"))
        self.combo = QComboBox()
        for numero, inicio in enumerate(semanas, start=1):
            fim = inicio + timedelta(days=6)
            self.combo.addItem(
                f"Semana {numero} · {inicio.strftime('%d/%m/%Y')} a "
                f"{fim.strftime('%d/%m/%Y')}",
                inicio,
            )
        if semanas:
            self.combo.setCurrentIndex(
                min(max(indice_padrao, 0), len(semanas) - 1)
            )
        layout.addWidget(self.combo)
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Baixar")
        aplicar_icone(botoes.button(QDialogButtonBox.Ok), "download")
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)

    def semana(self):
        return self.combo.currentData()


class AlterarPastasDialog(QDialog):
    def __init__(self, diretorio_dados, diretorio_transferencia, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Alterar pastas")
        self.setMinimumWidth(540)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo("Onde o SOET salva as coisas", "titulo"))
        layout.addWidget(rotulo("Pasta de dados (JSON):", "muted"))
        self.campo_dados = QLineEdit(str(diretorio_dados))
        linha_dados = QHBoxLayout()
        linha_dados.setSpacing(8)
        linha_dados.addWidget(self.campo_dados, 1)
        procurar_dados = botao("Procurar", "ghost")
        aplicar_icone(procurar_dados, "folder")
        procurar_dados.clicked.connect(
            lambda: self._procurar(self.campo_dados)
        )
        linha_dados.addWidget(procurar_dados)
        layout.addLayout(linha_dados)
        layout.addWidget(
            rotulo("Pasta de transferência (data_configs_model):", "muted")
        )
        self.campo_transferencia = QLineEdit(str(diretorio_transferencia))
        linha_transferencia = QHBoxLayout()
        linha_transferencia.setSpacing(8)
        linha_transferencia.addWidget(self.campo_transferencia, 1)
        procurar_transferencia = botao("Procurar", "ghost")
        aplicar_icone(procurar_transferencia, "folder")
        procurar_transferencia.clicked.connect(
            lambda: self._procurar(self.campo_transferencia)
        )
        linha_transferencia.addWidget(procurar_transferencia)
        layout.addLayout(linha_transferencia)
        layout.addWidget(
            rotulo(
                "As novas pastas são aplicadas ao reiniciar o SOET.",
                "muted",
            )
        )
        botoes = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        botoes.button(QDialogButtonBox.Ok).setText("Salvar")
        aplicar_icone(botoes.button(QDialogButtonBox.Ok), "save")
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)

    def _procurar(self, campo):
        caminho = QFileDialog.getExistingDirectory(
            self, "Escolher pasta", campo.text()
        )
        if caminho:
            campo.setText(caminho)

    def pastas(self):
        return (
            self.campo_dados.text().strip(),
            self.campo_transferencia.text().strip(),
        )


class EscolherModeloDialog(QDialog):
    def __init__(self, pergunta, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SOET")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo(pergunta, "titulo"))
        self._grupo = QButtonGroup(self)
        self._grupo.setExclusive(True)
        self._radios = {}
        for indice, sigla in enumerate(SIGLAS_MODELO):
            opcao = QRadioButton(f"Modelo {sigla.upper()}")
            opcao.setProperty("modelo", sigla)
            if indice == 0:
                opcao.setChecked(True)
            self._grupo.addButton(opcao)
            self._radios[sigla] = opcao
            layout.addWidget(opcao)
        botoes = QHBoxLayout()
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
        confirmar = botao("Confirmar", "primario")
        aplicar_icone(confirmar, "check-circle")
        confirmar.setDefault(True)
        confirmar.clicked.connect(self.accept)
        botoes.addWidget(cancelar)
        botoes.addStretch(1)
        botoes.addWidget(confirmar)
        layout.addLayout(botoes)

    def sigla(self):
        for opcao in self._grupo.buttons():
            if opcao.isChecked():
                return opcao.property("modelo")
        return None


class EsquemaFuncionarioDialog(QDialog):
    def __init__(self, contexto, funcionario_id, ano, parent=None):
        super().__init__(parent)
        funcionario = contexto.funcionarios.obter(funcionario_id)
        self.setWindowTitle("Esquema anual do funcionário")
        self.setMinimumSize(760, 480)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        nome = funcionario.nome if funcionario else "—"
        layout.addWidget(rotulo(f"Esquema anual de {nome} · {ano}", "titulo"))
        dica = rotulo(
            "T = trabalho · F = folga · — = sem escala ou fora do período",
            "muted",
        )
        layout.addWidget(dica)
        self.tabela = QTableWidget(12, 31)
        self.tabela.setVerticalHeaderLabels(MESES_NOMES)
        self.tabela.setEditTriggers(QTableWidget.NoEditTriggers)
        self.tabela.setSelectionMode(QTableWidget.NoSelection)
        self.tabela.verticalHeader().setDefaultSectionSize(24)
        self.tabela.horizontalHeader().setDefaultSectionSize(26)
        self.tabela.setHorizontalHeaderLabels(
            [str(dia) for dia in range(1, 32)]
        )
        total_trabalho = 0
        for mes in range(1, 13):
            ultimo = monthrange(ano, mes)[1]
            for dia in range(1, 32):
                if dia > ultimo:
                    item = QTableWidgetItem("")
                    item.setBackground(QColor(PALETA["SEM_FUNDO"]))
                    self.tabela.setItem(mes - 1, dia - 1, item)
                    continue
                data = date(ano, mes, dia)
                trabalhando = contexto.builder.trabalhando(data)
                if trabalhando is None or funcionario is None:
                    texto = "—"
                    fundo, cor = PALETA["SEM_FUNDO"], PALETA["SEM_TEXTO"]
                elif funcionario.id in trabalhando:
                    texto = "T"
                    fundo, cor = PALETA["TRABALHO"], PALETA["TRABALHO_TEXTO"]
                    total_trabalho += 1
                else:
                    texto = "F"
                    fundo, cor = PALETA["FOLGA"], PALETA["FOLGA_TEXTO"]
                item = QTableWidgetItem(texto)
                item.setTextAlignment(Qt.AlignCenter)
                item.setBackground(QColor(fundo))
                item.setForeground(QColor(cor))
                self.tabela.setItem(mes - 1, dia - 1, item)
        self.tabela.resizeColumnsToContents()
        layout.addWidget(self.tabela, 1)
        self.resumo = rotulo(f"Dias de trabalho no ano: {total_trabalho}", "secao")
        layout.addWidget(self.resumo)
        fechar = botao("Fechar", "subtle")
        fechar.clicked.connect(self.accept)
        linha = QHBoxLayout()
        linha.addWidget(fechar)
        linha.addStretch(1)
        layout.addLayout(linha)
