import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.context import AppContext
from core.paths import NOME_APP, VERSAO_APP, caminho_icone
from ui.main_window import MainWindow
from ui.theme import aplicar_tema


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(NOME_APP)
    app.setApplicationVersion(VERSAO_APP)
    app.setOrganizationName(NOME_APP)
    icone = caminho_icone()
    if icone.exists():
        app.setWindowIcon(QIcon(str(icone)))
    contexto = AppContext()
    aplicar_tema(app, contexto.config.ler().get("tema", "escuro"))
    janela = MainWindow(contexto)
    janela.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
