from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from core.paths import VERSAO_APP, caminho_icone
from ui.about_view import SobreView
from ui.data_view import DadosView
from ui.employees_view import FuncionariosView
from ui.models_view import ModelosView
from ui.rules_view import RestricoesView
from ui.schedule_view import AgendaView
from ui.settings_view import ConfiguracoesView

ITENS_NAVEGACAO = (
    ("Escala", "escala"),
    ("Modelos", "modelos"),
    ("Funcionários", "funcionarios"),
    ("Restrições", "restricoes"),
    ("Dados", "dados"),
    ("Configurações", "configuracoes"),
    ("Sobre", "sobre"),
)


class MainWindow(QMainWindow):
    def __init__(self, contexto):
        super().__init__()
        self.contexto = contexto
        self.setWindowTitle("SOET - Escala de trabalho")
        icone = caminho_icone()
        if icone.exists():
            self.setWindowIcon(QIcon(str(icone)))
        self.resize(1240, 800)
        self.setMinimumSize(980, 620)

        central = QWidget()
        raiz = QHBoxLayout(central)
        raiz.setContentsMargins(0, 0, 0, 0)
        raiz.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(190)
        lateral = QVBoxLayout(sidebar)
        lateral.setContentsMargins(14, 18, 14, 14)
        lateral.setSpacing(4)

        topo_marca = QHBoxLayout()
        topo_marca.setSpacing(8)
        logo = QLabel()
        pixmap = QPixmap(str(caminho_icone()))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToHeight(30, Qt.SmoothTransformation))
        topo_marca.addWidget(logo)
        marca = QLabel("SOET")
        marca.setObjectName("marca")
        topo_marca.addWidget(marca)
        topo_marca.addStretch(1)
        lateral.addLayout(topo_marca)
        subtitulo = QLabel("Escala de trabalho")
        subtitulo.setObjectName("muted")
        lateral.addWidget(subtitulo)
        lateral.addSpacing(20)

        self.grupo_nav = QButtonGroup(self)
        self.grupo_nav.setExclusive(True)
        self.botoes_nav = []
        for indice, (rotulo_texto, chave) in enumerate(ITENS_NAVEGACAO):
            button = QPushButton(rotulo_texto)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _, i=indice: self.trocar_pagina(i))
            self.grupo_nav.addButton(button, indice)
            self.botoes_nav.append(button)
            lateral.addWidget(button)
        lateral.addStretch(1)
        versao = QLabel(f"v{VERSAO_APP}")
        versao.setObjectName("muted")
        lateral.addWidget(versao)

        self.paginas = QStackedWidget()
        self.agenda = AgendaView(contexto)
        self.modelos = ModelosView(contexto)
        self.funcionarios = FuncionariosView(contexto, ao_notificar=self._notificar)
        self.restricoes = RestricoesView(contexto, ao_notificar=self._notificar)
        self.dados = DadosView(contexto, ao_notificar=self._notificar)
        self.configuracoes = ConfiguracoesView(
            contexto, ao_notificar=self._notificar
        )
        self.sobre = SobreView(contexto)
        for visao in (
            self.agenda,
            self.modelos,
            self.funcionarios,
            self.restricoes,
            self.dados,
            self.configuracoes,
            self.sobre,
        ):
            self.paginas.addWidget(visao)

        self.agenda.mensagem.connect(self._notificar)
        self.dados.dados_importados.connect(self._atualizar_tudo)
        self.configuracoes.data_alterada.connect(self.agenda.atualizar)

        raiz.addWidget(sidebar)
        raiz.addWidget(self.paginas, 1)
        self.setCentralWidget(central)

        self.botoes_nav[0].setChecked(True)
        self.statusBar().showMessage("Pronto")

    def trocar_pagina(self, indice):
        self.paginas.setCurrentIndex(indice)
        self.botoes_nav[indice].setChecked(True)
        self._atualizar_visao(indice)

    def _atualizar_visao(self, indice):
        visao = self.paginas.widget(indice)
        for nome in ("refresh", "atualizar"):
            metodo = getattr(visao, nome, None)
            if callable(metodo):
                metodo()
                return

    def _atualizar_tudo(self):
        for indice in range(self.paginas.count()):
            self._atualizar_visao(indice)

    def _notificar(self, texto):
        self.statusBar().showMessage(texto, 8000)
