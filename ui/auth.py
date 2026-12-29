from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from ui.icons import aplicar_icone
from ui.theme import PALETA
from ui.widgets import botao, rotulo


class EntrarDialog(QDialog):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
        self.setWindowTitle("Validar conta")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.addWidget(rotulo("Conta offline", "titulo"))
        layout.addWidget(rotulo("Digite o nome e a senha da conta.", "muted"))
        self.campo_usuario = QLineEdit()
        self.campo_usuario.setPlaceholderText("Nome da conta")
        self.campo_usuario.setText(self.contexto.conta.usuario())
        self.campo_senha = QLineEdit()
        self.campo_senha.setPlaceholderText("Senha")
        self.campo_senha.setEchoMode(QLineEdit.Password)
        self.campo_senha.returnPressed.connect(self._aceitar)
        layout.addWidget(self.campo_usuario)
        layout.addWidget(self.campo_senha)
        self.rotulo_erro = rotulo("", "muted")
        self.rotulo_erro.setStyleSheet(f"color: {PALETA['ERRO']};")
        layout.addWidget(self.rotulo_erro)
        linha = QHBoxLayout()
        linha.setSpacing(8)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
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
        self.botao_entrar.setEnabled(False)
        self.botao_entrar.setText("Verificando...")
        self.campo_usuario.setEnabled(False)
        self.campo_senha.setEnabled(False)
        self.rotulo_erro.setText("Aguardando a verificação da senha")
        QTimer.singleShot(0, self._verificar)

    def _verificar(self):
        ok = self.contexto.conta.verificar(
            self.campo_usuario.text(), self.campo_senha.text()
        )
        if ok:
            self.accept()
            return
        self.botao_entrar.setEnabled(True)
        self.botao_entrar.setText("Entrar")
        self.campo_usuario.setEnabled(True)
        self.campo_senha.setEnabled(True)
        self.campo_senha.clear()
        self.campo_senha.setFocus()
        self.rotulo_erro.setText("Nome ou senha incorretos.")


class TrocarSenhaDialog(QDialog):
    def __init__(self, contexto, parent=None):
        super().__init__(parent)
        self.contexto = contexto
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
        self.rotulo_erro = rotulo("", "muted")
        self.rotulo_erro.setStyleSheet(f"color: {PALETA['ERRO']};")
        layout.addWidget(self.rotulo_erro)
        botoes = QHBoxLayout()
        botoes.setSpacing(8)
        cancelar = botao("Cancelar", "subtle")
        cancelar.clicked.connect(self.reject)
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
        self.botao_salvar.setEnabled(False)
        self.botao_salvar.setText("Verificando...")
        QTimer.singleShot(0, self._verificar)

    def _verificar(self):
        try:
            self.contexto.conta.alterar_senha(
                self.campo_atual.text(), self.campo_nova.text()
            )
        except ValueError as erro:
            self.botao_salvar.setEnabled(True)
            self.botao_salvar.setText("Salvar")
            self.rotulo_erro.setText(str(erro))
            self.campo_atual.clear()
            self.campo_nova.clear()
            self.campo_confirmar.clear()
            self.campo_atual.setFocus()
            return
        self.accept()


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
