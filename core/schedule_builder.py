from datetime import timedelta

from core.models import SIGLAS_MODELO


class ForaDoPeriodoError(ValueError):
    pass


class EscalaBuilder:
    def __init__(self, funcionarios, modelos, escala, config):
        self.funcionarios = funcionarios
        self.modelos = modelos
        self.escala = escala
        self.config = config

    @property
    def data_inicio(self):
        return self.config.data_inicio()

    @staticmethod
    def segunda_da_semana(dia):
        return dia - timedelta(days=dia.weekday())

    @staticmethod
    def intervalo(de, ate):
        atual = de
        while atual <= ate:
            yield atual
            atual += timedelta(days=1)

    @staticmethod
    def semanas_do_intervalo(de, ate):
        atual = EscalaBuilder.segunda_da_semana(de)
        fim = EscalaBuilder.segunda_da_semana(ate)
        resultado = []
        while atual <= fim:
            resultado.append(atual)
            atual += timedelta(days=7)
        return resultado

    def validar_edicao(self, dia):
        if dia < self.data_inicio:
            raise ForaDoPeriodoError(
                f"Edição permitida apenas a partir de {self.data_inicio.isoformat()}"
            )

    def resolver_dia(self, dia):
        explicito = self.escala.obter_dia(dia)
        if explicito is not None:
            return list(explicito.get("trabalham") or [])
        sigla = self.escala.modelo_da_semana(self.segunda_da_semana(dia))
        if sigla:
            modelo = self.modelos.obter(sigla)
            return list(modelo.dias[dia.weekday()])
        return None

    def resolver_intervalo(self, de, ate):
        return {dia: self.resolver_dia(dia) for dia in self.intervalo(de, ate)}

    def trabalhando(self, dia):
        resolvido = self.resolver_dia(dia)
        if resolvido is None:
            return None
        ativos = {funcionario.id for funcionario in self.funcionarios.ativos()}
        return [item for item in resolvido if item in ativos]

    def folgando(self, dia):
        trabalhando = self.trabalhando(dia)
        if trabalhando is None:
            return None
        return [
            funcionario.id
            for funcionario in self.funcionarios.ativos()
            if funcionario.id not in trabalhando
        ]

    def editar_dia(self, dia, funcionario_ids):
        self.validar_edicao(dia)
        conhecidos = {funcionario.id for funcionario in self.funcionarios.listar()}
        for item in funcionario_ids:
            if item not in conhecidos:
                raise ValueError(f"Funcionário desconhecido: {item}")
        self.escala.definir_dia(dia, funcionario_ids)

    def usar_modelo_da_semana(self, dia):
        self.validar_edicao(dia)
        self.escala.limpar_dia(dia)

    def definir_modelo_semana(self, segunda, sigla):
        self.validar_edicao(segunda)
        if sigla is not None and sigla not in SIGLAS_MODELO:
            raise ValueError(f"Modelo inválido: {sigla}")
        self.escala.definir_modelo_semana(segunda, sigla)

    def gerar_intervalo(self, de, ate, ciclos):
        self.validar_edicao(de)
        self.validar_edicao(ate)
        sequencia = [ciclos] if isinstance(ciclos, str) else list(ciclos)
        if not sequencia:
            raise ValueError("Informe ao menos um modelo")
        for sigla in sequencia:
            if sigla not in SIGLAS_MODELO:
                raise ValueError(f"Modelo inválido: {sigla}")
        self.escala.limpar_intervalo(de, ate)
        for indice, segunda in enumerate(self.semanas_do_intervalo(de, ate)):
            sigla = sequencia[indice % len(sequencia)]
            self.escala.definir_modelo_semana(segunda, sigla)

    def dias_editaveis(self, de, ate):
        return [dia for dia in self.intervalo(de, ate) if dia >= self.data_inicio]
