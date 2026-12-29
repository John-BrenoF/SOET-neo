from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QVBoxLayout,
)

from ui.avatar import foto_ou_avatar
from ui.icons import aplicar_icone
from ui.theme import PALETA
from ui.widgets import botao, rotulo


class VerificacaoConta(QThread):
    concluido = Signal(object)

    def __init__(self, funcao, parent=None):
        super().__init__(parent)
        self.funcao = funcao

    def run(self):
        try:
            resultado = self.funcao()
        except ValueError as erro:
            resultado = erro
        self.concluido.emit(resultado)


def _barra_carregamento():
    barra = QProgressBar()
    barra.setRange(0, 0)
    barra.setTextVisible(False)
    barra.setFixedHeight(6)
    barra.hide()
    return barra


class EntrarDialog(QDialog):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self._verificando = False
        self._thread = None
        self.setWindowTitle("Validar conta")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.foto_login = QLabel()
        self.foto_login.setFixedSize(64, 64)
        self.foto_login.setPixmap(
            foto_ou_avatar(
                self.contexto.conta.foto(), self.contexto.conta.usuario(), 64
            )
        )
        linha_foto = QHBoxLayout()
        linha_foto.addStretch(1)
        linha_foto.addWidget(self.foto_login)
        linha_foto.addStretch(1)
        layout.addLayout(linha_foto)
        self.campo_usuario = QLineEdit()
        self.campo_usuario.setPlaceholderText("Nome da conta")
        self.campo_usuario.setText(self.contexto.conta.usuario())
        self.campo_senha = QLineEdit()
        self.campo_senha.setPlaceholderText("Senha")
        self.campo_senha.setEchoMode(QLineEdit.Password)
        self.campo_senha.returnPressed.connect(self._aceitar)
        layout.addWidget(self.campo_usuario)
        layout.addWidget(self.campo_senha)
        self.progresso = _barra_carregamento()
        layout.addWidget(self.progresso)
        self.rotulo_erro = rotulo("", "muted")
        self.rotulo_erro.setStyleSheet(f"color: {PALETA['ERRO']};")
        layout.addWidget(self.rotulo_erro)
        linha = QHBoxLayout()
        linha.setSpacing(8)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
        self.botao_cancelar = cancelar
        entrar = botao("Entrar", "primario")
        aplicar_icone(entrar, "user")
        entrar.setDefault(True)
        entrar.clicked.connect(self._aceitar)
        self.botao_entrar = entrar
        linha.addWidget(cancelar)
        linha.addStretch(1)
        linha.addWidget(entrar)
        layout.addLayout(linha)

    def _aceitar(self):
        if self._verificando:
            return
        self._verificando = True
        self.botao_entrar.setEnabled(False)
        self.botao_entrar.setText("Verificando...")
        self.botao_cancelar.setEnabled(False)
        self.campo_usuario.setEnabled(False)
        self.campo_senha.setEnabled(False)
        self.rotulo_erro.setText("Verificando a senha...")
        self.progresso.show()
        usuario = self.campo_usuario.text()
        senha = self.campo_senha.text()
        self._thread = VerificacaoConta(
            lambda: self.contexto.conta.verificar(usuario, senha), self
        )
        self._thread.concluido.connect(self._ao_concluir)
        self._thread.start()

    def _ao_concluir(self, ok):
        self.progresso.hide()
        self._verificando = False
        self._thread = None
        if ok:
            self.accept()
            return
        self.botao_entrar.setEnabled(True)
        self.botao_entrar.setText("Entrar")
        self.botao_cancelar.setEnabled(True)
        self.campo_usuario.setEnabled(True)
        self.campo_senha.setEnabled(True)
        self.campo_senha.clear()
        self.campo_senha.setFocus()
        self.rotulo_erro.setText("Nome ou senha incorretos.")

    def reject(self):
        if self._verificando:
            return
        super().reject()


class TrocarSenhaDialog(QDialog):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self._verificando = False
        self._thread = None
        self.setWindowTitle("Alterar senha")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo("Alterar senha da conta", "titulo"))
        self.campo_atual = QLineEdit()
        self.campo_atual.setPlaceholderText("Senha atual")
        self.campo_atual.setEchoMode(QLineEdit.Password)
        self.campo_nova = QLineEdit()
        self.campo_nova.setPlaceholderText("Nova senha")
        self.campo_nova.setEchoMode(QLineEdit.Password)
        self.campo_confirmar = QLineEdit()
        self.campo_confirmar.setPlaceholderText("Repita a nova senha")
        self.campo_confirmar.setEchoMode(QLineEdit.Password)
        self.campo_confirmar.returnPressed.connect(self._salvar)
        layout.addWidget(self.campo_atual)
        layout.addWidget(self.campo_nova)
        layout.addWidget(self.campo_confirmar)
        self.progresso = _barra_carregamento()
        layout.addWidget(self.progresso)
        self.rotulo_erro = rotulo("", "muted")
        self.rotulo_erro.setStyleSheet(f"color: {PALETA['ERRO']};")
        layout.addWidget(self.rotulo_erro)
        botoes = QHBoxLayout()
        botoes.setSpacing(8)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
        self.botao_cancelar = cancelar
        salvar = botao("Salvar", "primario")
        aplicar_icone(salvar, "save")
        salvar.setDefault(True)
        salvar.clicked.connect(self._salvar)
        self.botao_salvar = salvar
        botoes.addWidget(cancelar)
        botoes.addStretch(1)
        botoes.addWidget(salvar)
        layout.addLayout(botoes)

    def _salvar(self):
        nova = self.campo_nova.text()
        if not nova:
            self.rotulo_erro.setText("Informe a nova senha.")
            return
        if nova != self.campo_confirmar.text():
            self.rotulo_erro.setText("A nova senha não confere.")
            return
        if self._verificando:
            return
        self._verificando = True
        self.botao_salvar.setEnabled(False)
        self.botao_salvar.setText("Verificando...")
        self.botao_cancelar.setEnabled(False)
        self.campo_atual.setEnabled(False)
        self.campo_nova.setEnabled(False)
        self.campo_confirmar.setEnabled(False)
        self.progresso.show()
        atual = self.campo_atual.text()
        self._thread = VerificacaoConta(
            lambda: self.contexto.conta.alterar_senha(atual, nova), self
        )
        self._thread.concluido.connect(self._ao_concluir)
        self._thread.start()

    def _ao_concluir(self, resultado):
        self.progresso.hide()
        self._verificando = False
        self._thread = None
        if not isinstance(resultado, ValueError):
            self.accept()
            return
        self.botao_salvar.setEnabled(True)
        self.botao_salvar.setText("Salvar")
        self.botao_cancelar.setEnabled(True)
        self.campo_atual.setEnabled(True)
        self.campo_nova.setEnabled(True)
        self.campo_confirmar.setEnabled(True)
        self.rotulo_erro.setText(str(resultado))
        self.campo_atual.clear()
        self.campo_nova.clear()
        self.campo_confirmar.clear()
        self.campo_atual.setFocus()

    def reject(self):
        if self._verificando:
            return
        super().reject()


def pedir_autenticacao(contexto, parent=None):
    if not contexto.conta.criada():
        QMessageBox.warning(
            parent,
            "SOET",
            "Crie uma conta na página Configurações para liberar esta ação.",
        )
        return False
    dialogo = EntrarDialog(contexto, parent)
    return dialogo.exec() == QDialog.Accepted
