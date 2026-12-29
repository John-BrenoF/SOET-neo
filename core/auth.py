import hashlib
import hmac
import secrets
import time
from pathlib import Path

from core.json_file import ler_json, salvar_json

ITERACOES = 600_000
ATRASO_SEGUNDOS = 2.0
TAMANHO_SAL = 16


class ContaStore:
    def __init__(self, caminho):
        self.caminho = Path(caminho)

    def _ler(self):
        dados = ler_json(self.caminho, None)
        return dados if isinstance(dados, dict) else None

    def criada(self):
        dados = self._ler()
        if not dados:
            return False
        return bool(dados.get("usuario") and dados.get("sal") and dados.get("hash"))

    def usuario(self):
        dados = self._ler()
        if not dados:
            return ""
        return str(dados.get("usuario") or "")

    def foto(self):
        dados = self._ler()
        if not dados:
            return ""
        return str(dados.get("foto") or "")

    def definir_foto(self, caminho):
        dados = self._ler()
        if not dados:
            raise ValueError("Não existe uma conta")
        dados["foto"] = str(caminho or "")
        salvar_json(self.caminho, dados)

    def criar(self, usuario, senha):
        nome = (usuario or "").strip()
        if not nome:
            raise ValueError("Informe o nome da conta")
        if not senha:
            raise ValueError("Informe a senha")
        if self.criada():
            raise ValueError("Já existe uma conta")
        sal = secrets.token_hex(TAMANHO_SAL)
        salvar_json(
            self.caminho,
            {
                "usuario": nome,
                "sal": sal,
                "hash": self._calcular(senha, sal, ITERACOES),
                "iteracoes": ITERACOES,
                "foto": "",
            },
        )
        return nome

    def verificar(self, usuario, senha):
        time.sleep(ATRASO_SEGUNDOS)
        dados = self._ler()
        if not dados:
            return False
        nome = (usuario or "").strip()
        if not hmac.compare_digest(str(dados.get("usuario") or ""), nome):
            return False
        sal = str(dados.get("sal") or "")
        try:
            bytes.fromhex(sal)
        except ValueError:
            return False
        try:
            iteracoes = int(dados.get("iteracoes") or 0) or ITERACOES
        except (TypeError, ValueError):
            return False
        calculado = self._calcular(senha or "", sal, iteracoes)
        return hmac.compare_digest(calculado, str(dados.get("hash") or ""))

    def alterar_senha(self, senha_atual, senha_nova):
        if not senha_nova:
            raise ValueError("Informe a nova senha")
        if not self.verificar(self.usuario(), senha_atual):
            raise ValueError("Senha atual incorreta")
        sal = secrets.token_hex(TAMANHO_SAL)
        salvar_json(
            self.caminho,
            {
                "usuario": self.usuario(),
                "sal": sal,
                "hash": self._calcular(senha_nova, sal, ITERACOES),
                "iteracoes": ITERACOES,
                "foto": self.foto(),
            },
        )

    @staticmethod
    def _calcular(senha, sal, iteracoes):
        return hashlib.pbkdf2_hmac(
            "sha256",
            str(senha).encode("utf-8"),
            bytes.fromhex(sal),
            iteracoes,
        ).hex()
