from datetime import timedelta

from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLineEdit,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from core.models import DIAS_NOMES, MESES_NOMES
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
        usar_modelo.clicked.connect(self._usar_modelo)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
        confirmar = botao("Salvar", "primario")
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
        botoes.button(QDialogButtonBox.Cancel).setText("Cancelar")
        botoes.accepted.connect(self.accept)
        botoes.rejected.connect(self.reject)
        layout.addWidget(botoes)

    def semana(self):
        return self.combo.currentData()
