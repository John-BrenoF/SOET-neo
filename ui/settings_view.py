from datetime import date

from PySide6.QtCore import QDate, Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QDateEdit,
    QVBoxLayout,
    QWidget,
)

from ui.widgets import botao, cartao, rotulo

TEMAS = (("Escuro", "escuro"), ("Claro", "claro"))


class ConfiguracoesView(QWidget):
    data_alterada = Signal()
    tema_alterado = Signal(str)

    def __init__(self, contexto, ao_notificar=None, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.ao_notificar = ao_notificar or (lambda texto: None)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)
        layout.addWidget(rotulo("Configurações", "titulo"))
        layout.addWidget(self._cartao_edicao())
        layout.addWidget(self._cartao_aparencia())
        layout.addWidget(self._cartao_diretorios())
        layout.addStretch(1)

    def _cartao_edicao(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Edição da escala", "secao"))
        linha = QHBoxLayout()
        linha.setSpacing(8)
        linha.addWidget(rotulo("Data inicial de edição:", "muted"))
        self.campo_data = QDateEdit()
        self.campo_data.setCalendarPopup(True)
        self.campo_data.setDisplayFormat("dd/MM/yyyy")
        self.campo_data.setDateRange(QDate(2020, 1, 1), QDate(2100, 12, 31))
        inicio = self.contexto.builder.data_inicio
        self.campo_data.setDate(QDate(inicio.year, inicio.month, inicio.day))
        self.campo_data.dateChanged.connect(self._salvar_data)
        linha.addWidget(self.campo_data)
        linha.addStretch(1)
        layout.addLayout(linha)
        layout.addWidget(
            rotulo(
                "A escala só pode ser editada a partir desta data. "
                "Os dias anteriores ficam somente para leitura.",
                "muted",
            )
        )
        return quadro

    def _cartao_aparencia(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Aparência", "secao"))
        linha = QHBoxLayout()
        linha.setSpacing(8)
        linha.addWidget(rotulo("Tema:", "muted"))
        self.campo_tema = QComboBox()
        for texto, chave in TEMAS:
            self.campo_tema.addItem(texto, chave)
        atual = self.contexto.config.ler().get("tema", "escuro")
        self.campo_tema.setCurrentIndex(1 if atual == "claro" else 0)
        self.campo_tema.currentIndexChanged.connect(self._trocar_tema)
        linha.addWidget(self.campo_tema)
        linha.addStretch(1)
        layout.addLayout(linha)
        layout.addWidget(
            rotulo(
                "O tema claro usa fundo cinza-claro, cartões brancos, texto escuro e verde como destaque.",
                "muted",
            )
        )
        return quadro

    def _cartao_diretorios(self):
        quadro = cartao()
        layout = QVBoxLayout(quadro)
        layout.setContentsMargins(14, 12, 14, 14)
        layout.setSpacing(8)
        layout.addWidget(rotulo("Diretórios", "secao"))
        layout.addWidget(self._linha_diretorio("Dados (JSON)", self.contexto.diretorio_dados))
        layout.addWidget(
            self._linha_diretorio(
                "Transferência (data_configs_model)", self.contexto.diretorio_transferencia
            )
        )
        layout.addWidget(
            rotulo(
                "Para instalar ou copiar dados, coloque os JSON na pasta de "
                "transferência e use a página Dados.",
                "muted",
            )
        )
        return quadro

    def _linha_diretorio(self, titulo, caminho):
        linha = QWidget()
        conteudo = QHBoxLayout(linha)
        conteudo.setContentsMargins(0, 0, 0, 0)
        conteudo.setSpacing(8)
        conteudo.addWidget(rotulo(titulo, "muted"))
        rotulo_caminho = QLabel(str(caminho))
        rotulo_caminho.setTextInteractionFlags(Qt.TextSelectableByMouse)
        conteudo.addWidget(rotulo_caminho, 1)
        abrir = botao("Abrir", "ghost")
        abrir.clicked.connect(lambda _, p=caminho: self._abrir_pasta(p))
        conteudo.addWidget(abrir)
        return linha

    def _salvar_data(self, data_qt):
        data = date(data_qt.year(), data_qt.month(), data_qt.day())
        dados = self.contexto.config.ler()
        dados["data_inicio"] = data.isoformat()
        self.contexto.config.salvar(dados)
        self.data_alterada.emit()
        self.ao_notificar(f"Edição liberada a partir de {data.strftime('%d/%m/%Y')}")

    def _trocar_tema(self, indice):
        nome = self.campo_tema.currentData()
        dados = self.contexto.config.ler()
        dados["tema"] = nome
        self.contexto.config.salvar(dados)
        self.tema_alterado.emit(nome)
        self.ao_notificar(f"Tema {nome} aplicado")

    def _abrir_pasta(self, caminho):
        caminho.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(caminho)))

    def refresh(self):
        inicio = self.contexto.builder.data_inicio
        self.campo_data.blockSignals(True)
        self.campo_data.setDate(QDate(inicio.year, inicio.month, inicio.day))
        self.campo_data.blockSignals(False)
        atual = self.contexto.config.ler().get("tema", "escuro")
        self.campo_tema.blockSignals(True)
        self.campo_tema.setCurrentIndex(1 if atual == "claro" else 0)
        self.campo_tema.blockSignals(False)
