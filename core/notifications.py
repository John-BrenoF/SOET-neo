from datetime import timedelta

from core.models import PADRAO_DATA_FIM

PADRAO_NOTIFICACOES = {
    "folgas_semana": 2,
    "domingos_alternados": True,
    "limite": 300,
}


class NotificacoesEngine:
    def __init__(self, contexto):
        self.contexto = contexto

    def verificar(self):
        parametros = self._parametros()
        limite = max(parametros["limite"], 1)
        ignoradas = self._ignoradas()
        funcionarios = self.contexto.funcionarios.ativos()
        modelos = self.contexto.modelos.listar()
        semanas = self.contexto.escala.semanas()
        dias = self.contexto.escala.dias()
        inicio = self.contexto.builder.data_inicio
        fim = PADRAO_DATA_FIM - timedelta(days=PADRAO_DATA_FIM.weekday())
        domingos = {}
        avisos = []
        atual = inicio - timedelta(days=inicio.weekday())
        while atual <= fim:
            datas = [atual + timedelta(days=posicao) for posicao in range(7)]
            situacoes = [
                self._situacao(data, dias, semanas, modelos) for data in datas
            ]
            if any(situacao is not None for situacao in situacoes):
                if all(situacao is not None for situacao in situacoes):
                    novos = self._folgas(funcionarios, datas, situacoes, parametros)
                    avisos.extend(
                        item for item in novos if item["mensagem"] not in ignoradas
                    )
                if parametros["domingos_alternados"]:
                    temporarios = []
                    self._domingos(
                        funcionarios, datas[6], situacoes[6], domingos, temporarios
                    )
                    avisos.extend(
                        item
                        for item in temporarios
                        if item["mensagem"] not in ignoradas
                    )
            if len(avisos) >= limite:
                break
            atual += timedelta(days=7)
        return avisos[:limite]

    def ignorar(self, mensagens):
        dados = self.contexto.config.ler()
        anteriores = dados.get("notificacoes_ignoradas")
        lista = [str(item) for item in anteriores] if isinstance(anteriores, list) else []
        for mensagem in mensagens:
            if mensagem not in lista:
                lista.append(mensagem)
        lista = lista[-500:]
        dados["notificacoes_ignoradas"] = lista
        self.contexto.config.salvar(dados)
        return len(mensagens)

    def _ignoradas(self):
        anteriores = self.contexto.config.ler().get("notificacoes_ignoradas")
        if not isinstance(anteriores, list):
            return set()
        return {str(item) for item in anteriores}

    def _parametros(self):
        parametros = dict(PADRAO_NOTIFICACOES)
        dados = self.contexto.config.ler().get("notificacoes")
        if isinstance(dados, dict):
            for chave in ("folgas_semana", "limite"):
                if chave in dados:
                    try:
                        parametros[chave] = int(dados[chave])
                    except (TypeError, ValueError):
                        pass
            if "domingos_alternados" in dados:
                parametros["domingos_alternados"] = bool(
                    dados["domingos_alternados"]
                )
        return parametros

    @staticmethod
    def _situacao(data, dias, semanas, modelos):
        registro = dias.get(data.isoformat())
        if isinstance(registro, dict):
            return set(registro.get("trabalham") or [])
        segunda = data - timedelta(days=data.weekday())
        sigla = semanas.get(segunda.isoformat())
        modelo = modelos.get(sigla) if sigla else None
        if modelo is not None:
            return set(modelo.dias[data.weekday()])
        return None

    @staticmethod
    def _folgas(funcionarios, datas, situacoes, parametros):
        esperado = parametros["folgas_semana"]
        avisos = []
        for funcionario in funcionarios:
            folgas = sum(
                1 for situacao in situacoes if funcionario.id not in situacao
            )
            if folgas != esperado:
                avisos.append(
                    {
                        "tipo": "Folgas",
                        "mensagem": (
                            f"{funcionario.nome}: {folgas} dia(s) de folga na "
                            f"semana de {datas[0].strftime('%d/%m/%Y')} "
                            f"(esperado {esperado})"
                        ),
                    }
                )
        return avisos

    @staticmethod
    def _domingos(funcionarios, domingo, situacao, domingos, avisos):
        if situacao is None:
            return
        for funcionario in funcionarios:
            if funcionario.sexo != "F":
                continue
            folga = funcionario.id not in situacao
            anterior = domingos.get(funcionario.id)
            if anterior is not None and anterior[1] == folga:
                avisos.append(
                    {
                        "tipo": "Domingos",
                        "mensagem": (
                            f"{funcionario.nome}: domingos "
                            f"{anterior[0].strftime('%d/%m')} e "
                            f"{domingo.strftime('%d/%m')} seguidos com "
                            f"{'folga' if folga else 'trabalho'} "
                            f"(esperado alternar)"
                        ),
                    }
                )
            domingos[funcionario.id] = (domingo, folga)
