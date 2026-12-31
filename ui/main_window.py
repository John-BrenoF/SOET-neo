from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QApplication,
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

from core.github_updates import buscar_atualizacoes
from core.notifications import NotificacoesEngine
from core.paths import VERSAO_APP, caminho_icone
from ui.about_view import SobreView
from ui.data_view import DadosView
from ui.employees_view import FuncionariosView
from ui.icons import aplicar_icone
from ui.models_view import ModelosView
from ui.notifications_view import NotificacoesView
from ui.rules_view import RestricoesView
from ui.schedule_view import AgendaView
from ui.settings_view import ConfiguracoesView
from ui.theme import PALETA, aplicar_tema

ITENS_NAVEGACAO = (
    ("Escala", "escala", "escala"),
    ("Modelos", "modelos", "modelos-semanas"),
    ("Funcionários", "funcionarios", "funcionarios"),
    ("Regras", "restricoes", "restricoes"),
    ("Notificações", "notificacoes", "notificacoes"),
    ("Dados", "dados", "dados"),
    ("Configurações", "configuracoes", "configs"),
    ("Sobre", "sobre", "sobre"),
)


INTERVALO_GITHUB_MS = 30 * 60 * 1000
COR_NOVIDADE = "#22c55e"


class VerificacaoGitHub(QThread):
    concluido = Signal(list)

    def run(self):
        try:
            self.concluido.emit(buscar_atualizacoes())
        except Exception:
            self.concluido.emit([])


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
        logo.setObjectName("logoApp")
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
        indice_config = next(
            indice
            for indice, item in enumerate(ITENS_NAVEGACAO)
            if item[1] == "configuracoes"
        )
        for indice, (rotulo_texto, chave, svg) in enumerate(ITENS_NAVEGACAO):
            button = QPushButton(rotulo_texto)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda _, i=indice: self.trocar_pagina(i))
            aplicar_icone(button, svg)
            self.grupo_nav.addButton(button, indice)
            self.botoes_nav.append(button)
            if indice != indice_config:
                lateral.addWidget(button)
        lateral.addStretch(1)
        lateral.addWidget(self.botoes_nav[indice_config])
        versao = QLabel(f"v{VERSAO_APP}")
        versao.setObjectName("muted")
        lateral.addWidget(versao)

        self.paginas = QStackedWidget()
        self.agenda = AgendaView(contexto)
        self.modelos = ModelosView(contexto, ao_notificar=self._notificar)
        self.funcionarios = FuncionariosView(contexto, ao_notificar=self._notificar)
        self.restricoes = RestricoesView(contexto, ao_notificar=self._notificar)
        self.notificacoes = NotificacoesView(contexto)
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
            self.notificacoes,
            self.dados,
            self.configuracoes,
            self.sobre,
        ):
            self.paginas.addWidget(visao)

        self.agenda.mensagem.connect(self._notificar)
        self.dados.dados_importados.connect(self._atualizar_tudo)
        self.funcionarios.ordenacao_alterada.connect(self._atualizar_tudo)
        self.notificacoes.limpo.connect(self._notificar)
        self.configuracoes.data_alterada.connect(self.agenda.atualizar)
        self.configuracoes.tema_alterado.connect(self._trocar_tema)

        raiz.addWidget(sidebar)
        raiz.addWidget(self.paginas, 1)
        self.setCentralWidget(central)

        self.botoes_nav[0].setChecked(True)
        self._atualizar_nav()
        self.agenda.ir_para_semana_atual()
        self.statusBar().showMessage("Pronto")
        self._github_thread = None
        self._github_timer = None

    def iniciar_atualizacoes(self):
        if self._github_timer is None:
            self._github_timer = QTimer(self)
            self._github_timer.setInterval(INTERVALO_GITHUB_MS)
            self._github_timer.timeout.connect(self.verificar_github)
            self._github_timer.start()
        self.verificar_github()

    def verificar_github(self):
        if self._github_thread is not None and self._github_thread.isRunning():
            return
        self._github_thread = VerificacaoGitHub(self)
        self._github_thread.concluido.connect(self._receber_github)
        self._github_thread.start()

    def _receber_github(self, itens):
        novos = self.contexto.github.adicionar_novos(itens)
        self.notificacoes.refresh_github()
        self._atualizar_nav()
        if novos:
            self._notificar(
                f"{len(novos)} novidade(s) do GitHub; veja em Notificações"
            )

    def trocar_pagina(self, indice):
        if indice == 0:
            self.agenda.ir_para_semana_atual()
        self.paginas.setCurrentIndex(indice)
        self.botoes_nav[indice].setChecked(True)
        self._atualizar_nav()
        self._atualizar_visao(indice)

    def _atualizar_nav(self):
        cor_alerta = self._cor_notificacao()
        for indice, (_, chave, svg) in enumerate(ITENS_NAVEGACAO):
            if chave == "notificacoes" and cor_alerta:
                aplicar_icone(self.botoes_nav[indice], svg, cor=cor_alerta)
                continue
            ativo = self.botoes_nav[indice].isChecked()
            aplicar_icone(
                self.botoes_nav[indice],
                svg,
                cor=PALETA["NAV_TEXTO"] if ativo else None,
            )

    def _cor_notificacao(self):
        if NotificacoesEngine(self.contexto).verificar():
            return PALETA["ERRO"]
        if self.contexto.github.listar():
            return COR_NOVIDADE
        return None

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
        self._atualizar_nav()

    def _notificar(self, texto):
        self.statusBar().showMessage(texto, 8000)
        self._atualizar_nav()

    def _trocar_tema(self, nome):
        aplicar_tema(QApplication.instance(), nome)
        self._atualizar_nav()
        for visao in (
            self.agenda,
            self.modelos,
            self.funcionarios,
            self.restricoes,
            self.notificacoes,
            self.dados,
            self.configuracoes,
        ):
            metodo = getattr(visao, "atualizar_icones", None)
            if callable(metodo):
                metodo()
