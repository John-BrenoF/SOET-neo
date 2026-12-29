from pathlib import Path

from core.auth import ContaStore
from core.config_store import ConfigStore
from core.employees_store import FuncionarioStore
from core.github_updates import AtualizacoesStore
from core.history_store import HistoricoStore
from core.models_store import ModeloStore
from core.paths import diretorio_dados, diretorio_transferencia, preparar_diretorios
from core.rules_store import RegraStore
from core.schedule_builder import EscalaBuilder
from core.schedule_store import EscalaStore
from core.transfer import Transferencia


class AppContext:
    def __init__(self, diretorio_dados_custom=None, diretorio_transferencia_custom=None):
        if diretorio_dados_custom is None and diretorio_transferencia_custom is None:
            preparar_diretorios()
        dados = Path(diretorio_dados_custom or diretorio_dados())
        transferencia = Path(diretorio_transferencia_custom or diretorio_transferencia())
        dados.mkdir(parents=True, exist_ok=True)
        transferencia.mkdir(parents=True, exist_ok=True)
        self.diretorio_dados = dados
        self.diretorio_transferencia = transferencia
        self.funcionarios = FuncionarioStore(dados / "funcionarios.json")
        self.modelos = ModeloStore(dados / "modelos.json")
        self.escala = EscalaStore(dados / "escala.json")
        self.regras = RegraStore(dados / "regras.json")
        self.config = ConfigStore(dados / "config.json")
        self.conta = ContaStore(dados / "conta.json")
        self.github = AtualizacoesStore(dados / "github_notificacoes.json")
        self.historico = HistoricoStore(dados)
        self.funcionarios.ordem = self.config.ordenacao()
        self.builder = EscalaBuilder(self.funcionarios, self.modelos, self.escala, self.config)
        self.transfer = Transferencia(dados, transferencia)
