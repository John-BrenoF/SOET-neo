from PySide6.QtGui import QColor, QFont, QPalette
from PySide6.QtWidgets import QApplication

PALETA_ESCURA = {
    "FUNDO": "#1c1c1c",
    "SUPERFICIE": "#1b1b1e",
    "CONTROLE": "#232327",
    "POPUP": "#202024",
    "TEXTO": "#f4f4f5",
    "SUAVE": "#a1a1aa",
    "BORDA": "#f8f4ff",
    "BORDA_SUTIL": "#f8f4ff",
    "SELECIONADO": "#2b2b31",
    "HOVER": "rgba(255, 255, 255, 0.05)",
    "PRESSIONADO": "rgba(255, 255, 255, 0.11)",
    "REALCE": "#00534e",
    "REALCE_HOVER": "#00665e",
    "REALCE_TEXTO": "#f8f4ff",
    "TRABALHO": "#152a20",
    "TRABALHO_TEXTO": "#5ce09b",
    "FOLGA": "#2a2113",
    "FOLGA_TEXTO": "#fbbf24",
    "SEM_FUNDO": "#202024",
    "SEM_TEXTO": "#71717a",
    "FORA_FUNDO": "#1a1a1d",
    "FORA_TEXTO": "#3f3f46",
    "ICONE": "#e4e4e7",
    "ERRO": "#f87171",
}

PALETA_CLARA = {
    "FUNDO": "#f5f5f5",
    "SUPERFICIE": "#ffffff",
    "CONTROLE": "#ffffff",
    "POPUP": "#ffffff",
    "TEXTO": "#141417",
    "SUAVE": "#55555f",
    "BORDA": "#0b1426",
    "BORDA_SUTIL": "#0b1426",
    "SELECIONADO": "#dcece3",
    "HOVER": "rgba(20, 20, 23, 0.06)",
    "PRESSIONADO": "rgba(20, 20, 23, 0.12)",
    "REALCE": "#00ff7f",
    "REALCE_HOVER": "#00e673",
    "REALCE_TEXTO": "#0b1426",
    "TRABALHO": "#d8f6e3",
    "TRABALHO_TEXTO": "#0d6633",
    "FOLGA": "#fdeec8",
    "FOLGA_TEXTO": "#8a4a04",
    "SEM_FUNDO": "#eeeef2",
    "SEM_TEXTO": "#6b6b78",
    "FORA_FUNDO": "#f0f0f4",
    "FORA_TEXTO": "#63636e",
    "ICONE": "#141417",
    "ERRO": "#c62828",
}

PALETA = dict(PALETA_ESCURA)
TEMA_ATUAL = {"nome": "escuro"}

ESTILO = """
QMainWindow { background: @FUNDO@; color: @TEXTO@; }
QWidget { background: @FUNDO@; color: @TEXTO@; font-family: "Segoe UI Variable", "Segoe UI", "Inter", "Noto Sans", "DejaVu Sans", sans-serif; font-size: 13px; }
QScrollArea { background: transparent; border: none; }
QScrollArea > QWidget > QWidget { background: transparent; }
QFrame#sidebar { background: @SUPERFICIE@; border-right: 1px solid @BORDA@; }
QFrame#card { background: @SUPERFICIE@; border: 1px solid @BORDA@; border-radius: 6px; }
QFrame#sep { background: @BORDA_SUTIL@; max-height: 1px; border: none; }
QLabel { background: transparent; color: @TEXTO@; }
QLabel#titulo { font-size: 17px; font-weight: 600; }
QLabel#marca { font-size: 16px; font-weight: 700; letter-spacing: 1.4px; color: @REALCE@; }
QLabel#secao { font-size: 13px; font-weight: 600; }
QLabel#muted { color: @SUAVE@; font-size: 12px; }
QLabel#textoSobre { color: @SUAVE@; font-size: 13px; }
QLabel#textoSobre a { color: @REALCE@; font-weight: 600; text-decoration: none; }
QLabel#celulaData { font-size: 11px; font-weight: 600; color: @TEXTO@; }
QLabel#celulaDia { font-size: 10px; color: @SUAVE@; }

QPushButton { background: @CONTROLE@; color: @TEXTO@; border: 1px solid @BORDA@; border-radius: 4px; padding: 0px 12px; min-height: 30px; font-weight: 500; }
QPushButton:hover { background: @HOVER@; border-color: @SUAVE@; }
QPushButton:pressed { background: @PRESSIONADO@; }
QPushButton:focus { border-color: @REALCE@; outline: none; }
QPushButton:disabled { color: @SUAVE@; border-color: @BORDA_SUTIL@; background: @SUPERFICIE@; }

QPushButton#primario { background: @REALCE@; color: @REALCE_TEXTO@; border: 1px solid @REALCE@; font-weight: 600; }
QPushButton#primario:hover { background: @REALCE_HOVER@; border-color: @REALCE_HOVER@; }
QPushButton#primario:disabled { background: @CONTROLE@; color: @SUAVE@; border-color: @BORDA_SUTIL@; }

QPushButton#ghost { background: transparent; border: 1px solid @BORDA@; }
QPushButton#ghost:hover { background: @HOVER@; border-color: @SUAVE@; }

QPushButton#subtle { background: transparent; color: @SUAVE@; border: 1px solid transparent; min-height: 28px; padding: 0px 8px; }
QPushButton#subtle:hover { background: @HOVER@; color: @TEXTO@; border-color: @BORDA@; }

QPushButton#perigo { background: transparent; color: @ERRO@; border: 1px solid @BORDA@; }
QPushButton#perigo:hover { background: rgba(248, 113, 113, 0.12); border-color: @ERRO@; }

QPushButton#nav { background: transparent; border: none; border-radius: 4px; text-align: left; padding: 8px 14px; min-height: 34px; color: @SUAVE@; font-weight: 500; }
QPushButton#nav:hover { background: @HOVER@; color: @TEXTO@; }
QPushButton#nav:checked { background: @SELECIONADO@; color: @TEXTO@; font-weight: 600; }

QPushButton#blocoModelo { background: @SUPERFICIE@; border: 1px solid @BORDA@; border-radius: 6px; padding: 12px 8px; min-height: 108px; font-weight: 500; }
QPushButton#blocoModelo:hover { background: @HOVER@; border-color: @SUAVE@; }
QPushButton#blocoModelo:checked { border: 2px solid @REALCE@; background: @SELECIONADO@; font-weight: 600; }
QPushButton#blocoModelo:disabled { background: @SUPERFICIE@; border-color: @BORDA_SUTIL@; }

QPushButton::menu-indicator { image: none; width: 0px; }

QLineEdit, QComboBox, QSpinBox, QPlainTextEdit {
    background: @CONTROLE@; color: @TEXTO@; border: 1px solid @BORDA@; border-radius: 4px;
    padding: 5px 8px; min-height: 26px; selection-background-color: @REALCE@; selection-color: @REALCE_TEXTO@;
}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QPlainTextEdit:focus { border-color: @REALCE@; outline: none; }
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled { color: @SUAVE@; background: @SUPERFICIE@; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView { background: @POPUP@; color: @TEXTO@; border: 1px solid @BORDA@; selection-background-color: @SELECIONADO@; selection-color: @TEXTO@; }

QDateEdit, QCalendarWidget QAbstractItemView {
    background: @CONTROLE@; color: @TEXTO@; border: 1px solid @BORDA@; border-radius: 4px;
    padding: 5px 8px; min-height: 26px; selection-background-color: @REALCE@; selection-color: @REALCE_TEXTO@;
}
QDateEdit:focus { border-color: @REALCE@; outline: none; }
QDateEdit::drop-down, QDateEdit::down-arrow { border: none; width: 18px; background: transparent; }
QCalendarWidget { background: @POPUP@; }
QCalendarWidget QWidget { alternate-background-color: @POPUP@; }
QCalendarWidget QAbstractItemView:enabled { color: @TEXTO@; background: @POPUP@; selection-background-color: @SELECIONADO@; selection-color: @TEXTO@; }
QCalendarWidget QToolButton { background: transparent; color: @TEXTO@; border: none; min-height: 28px; }
QCalendarWidget QToolButton:hover { background: @HOVER@; }
QCalendarWidget QSpinBox { background: @CONTROLE@; color: @TEXTO@; border: 1px solid @BORDA@; border-radius: 4px; }

QMenu { background: @POPUP@; color: @TEXTO@; border: 1px solid @BORDA@; border-radius: 6px; padding: 5px; }
QMenu::item { background: transparent; border-radius: 4px; padding: 7px 22px 7px 12px; }
QMenu::item:selected { background: @SELECIONADO@; }
QMenu::item:disabled { color: @SUAVE@; }
QMenu::separator { height: 1px; background: @BORDA@; margin: 5px 8px; }
QMenu::indicator { width: 12px; height: 12px; }

QCheckBox { background: transparent; spacing: 7px; }
QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid @BORDA@; border-radius: 3px; background: @CONTROLE@; }
QCheckBox::indicator:checked { background: @REALCE@; border-color: @REALCE@; image: none; }
QCheckBox:disabled { color: @SUAVE@; }

QTableWidget {
    background: @SUPERFICIE@; alternate-background-color: @SUPERFICIE@;
    border: 1px solid @BORDA@; border-radius: 4px; gridline-color: @BORDA_SUTIL@;
    selection-background-color: @SELECIONADO@; selection-color: @TEXTO@;
}
QTableWidget::item { padding: 4px; }
QHeaderView::section {
    background: @CONTROLE@; color: @SUAVE@; border: none;
    border-right: 1px solid @BORDA_SUTIL@; border-bottom: 1px solid @BORDA@;
    padding: 6px 6px; font-weight: 600; font-size: 12px;
}
QTableCornerButton::section { background: @CONTROLE@; border: none; border-right: 1px solid @BORDA_SUTIL@; border-bottom: 1px solid @BORDA@; }

QTabWidget::pane { background: transparent; border: none; }
QTabBar::tab { background: transparent; color: @SUAVE@; border: none; border-bottom: 2px solid transparent; padding: 8px 16px; margin-right: 4px; font-weight: 500; }
QTabBar::tab:hover { color: @TEXTO@; }
QTabBar::tab:selected { color: @TEXTO@; border-bottom: 2px solid @REALCE@; font-weight: 600; }

QScrollBar:vertical { background: transparent; width: 10px; margin: 2px; }
QScrollBar::handle:vertical { background: @BORDA@; border-radius: 4px; min-height: 24px; }
QScrollBar::handle:vertical:hover { background: @SUAVE@; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px; }
QScrollBar::handle:horizontal { background: @BORDA@; border-radius: 4px; min-width: 24px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0px; width: 0px; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }

QToolTip { background: @POPUP@; color: @TEXTO@; border: 1px solid @BORDA@; padding: 4px 6px; }
QStatusBar { background: @SUPERFICIE@; color: @SUAVE@; border-top: 1px solid @BORDA_SUTIL@; }
QMessageBox { background: @POPUP@; }
QProgressBar { background: @CONTROLE@; border: 1px solid @BORDA@; border-radius: 4px; max-height: 6px; }
QProgressBar::chunk { background: @REALCE@; border-radius: 4px; }
QDialog { background: @FUNDO@; }
QSpinBox::up-button, QSpinBox::down-button { width: 16px; background: transparent; border: none; }
"""


def aplicar_tema(app, nome="escuro"):
    if not isinstance(app, QApplication):
        return
    paleta = PALETA_CLARA if nome == "claro" else PALETA_ESCURA
    PALETA.clear()
    PALETA.update(paleta)
    TEMA_ATUAL["nome"] = "claro" if nome == "claro" else "escuro"
    estilo = ESTILO
    for chave, valor in PALETA.items():
        estilo = estilo.replace(f"@{chave}@", valor)
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(estilo)
    cores = app.palette()
    cores.setColor(QPalette.Link, QColor(PALETA["REALCE"]))
    cores.setColor(QPalette.LinkVisited, QColor(PALETA["REALCE"]))
    app.setPalette(cores)


def cor(chave):
    return PALETA[chave]
