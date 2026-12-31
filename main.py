import os
import sys

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from core.context import AppContext
from core.paths import NOME_APP, VERSAO_APP, caminho_icone
from ui.main_window import MainWindow
from ui.theme import aplicar_tema


def aplicar_escala_ui(dados):
    try:
        escala = float(dados.get("escala_ui", 1.0))
    except (TypeError, ValueError):
        escala = 1.0
    if escala == 1.0:
        os.environ.pop("QT_SCALE_FACTOR", None)
    else:
        os.environ["QT_SCALE_FACTOR"] = f"{escala:g}"


def _regras_fixas(contexto):
    padroes = [
        ("folga_semanal", "2 dias de folga por semana", {"dias": 2}, {}),
        ("folga_domingo_mensal", "1 domingo de folga por mês", {"minimo": 1}, {}),
        (
            "domingo_alternado",
            "Domingos alternados (mulheres)",
            {},
            {"sexo": "F"},
        ),
    ]
    existentes = contexto.regras.listar()
    for tipo, nome, parametros, filtros in padroes:
        presente = any(
            item.tipo == tipo
            and item.parametros == parametros
            and item.filtros == filtros
            for item in existentes
        )
        if not presente:
            contexto.regras.adicionar(tipo, nome, parametros, filtros)


def main():
    contexto = AppContext()
    _regras_fixas(contexto)
    aplicar_escala_ui(contexto.config.ler())
    app = QApplication(sys.argv)
    app.setApplicationName(NOME_APP)
    app.setApplicationVersion(VERSAO_APP)
    app.setOrganizationName(NOME_APP)
    icone = caminho_icone()
    if icone.exists():
        app.setWindowIcon(QIcon(str(icone)))
    aplicar_tema(app, contexto.config.ler().get("tema", "escuro"))
    janela = MainWindow(contexto)
    janela.show()
    janela.iniciar_atualizacoes()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
