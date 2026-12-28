import sys

from PySide6.QtWidgets import QApplication

from core.context import AppContext
from core.paths import NOME_APP, VERSAO_APP
from ui.main_window import MainWindow
from ui.theme import aplicar_tema


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(NOME_APP)
    app.setApplicationVersion(VERSAO_APP)
    app.setOrganizationName(NOME_APP)
    aplicar_tema(app)
    contexto = AppContext()
    janela = MainWindow(contexto)
    janela.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
