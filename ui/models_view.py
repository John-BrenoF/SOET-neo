from PySide6.QtWidgets import (
    QCheckBox,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.models import DIAS_NOMES, SIGLAS_MODELO
from ui.widgets import rotulo


class ModelosView(QWidget):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.abas = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)
        topo = QHBoxLayout()
        topo.addWidget(rotulo("Modelos de semana", "titulo"))
        topo.addStretch(1)
        dica = rotulo(
            "Cada modelo define quem trabalha em cada dia da semana.", "muted"
        )
        topo.addWidget(dica)
        layout.addLayout(topo)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        self.reconstruir()

    def reconstruir(self):
        self.tabs.clear()
        self.abas.clear()
        for sigla in SIGLAS_MODELO:
            pagina = self._construir_aba(sigla)
            self.abas[sigla] = pagina
            self.tabs.addTab(pagina, sigla.upper())

    def _construir_aba(self, sigla):
        funcionarios = self.contexto.funcionarios.ativos()
        modelo = self.contexto.modelos.obter(sigla)
        pagina = QWidget()
        layout = QVBoxLayout(pagina)
        layout.setContentsMargins(0, 10, 0, 0)
        layout.setSpacing(6)
        if not funcionarios:
            layout.addWidget(
                rotulo("Cadastre funcionários para editar os modelos.", "muted")
            )
            layout.addStretch(1)
            return pagina
        conteudo = QWidget()
        interna = QVBoxLayout(conteudo)
        interna.setContentsMargins(0, 0, 6, 0)
        interna.setSpacing(6)
        for indice, nome in enumerate(DIAS_NOMES):
            linha = QHBoxLayout()
            linha.setSpacing(12)
            rotulo_dia = QLabel(nome)
            rotulo_dia.setFixedWidth(110)
            rotulo_dia.setStyleSheet("font-weight: 600;")
            linha.addWidget(rotulo_dia)
            grade = QGridLayout()
            grade.setContentsMargins(0, 0, 0, 0)
            grade.setHorizontalSpacing(12)
            grade.setVerticalSpacing(4)
            trabalhando = set(modelo.dias[indice])
            for posicao, funcionario in enumerate(funcionarios):
                marca = QCheckBox(funcionario.nome)
                marca.setChecked(funcionario.id in trabalhando)
                marca.toggled.connect(
                    lambda marcado, d=indice, f=funcionario.id: self._alternar(
                        sigla, d, f, marcado
                    )
                )
                grade.addWidget(marca, posicao // 3, posicao % 3)
            linha.addLayout(grade, 1)
            interna.addLayout(linha)
        interna.addStretch(1)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(conteudo)
        layout.addWidget(area, 1)
        return pagina

    def _alternar(self, sigla, dia_indice, funcionario_id, marcado):
        modelo = self.contexto.modelos.obter(sigla)
        dia = list(modelo.dias[dia_indice])
        if marcado and funcionario_id not in dia:
            dia.append(funcionario_id)
        elif not marcado and funcionario_id in dia:
            dia.remove(funcionario_id)
        self.contexto.modelos.definir_dia(sigla, dia_indice, dia)

    def refresh(self):
        self.reconstruir()
