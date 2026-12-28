from collections import defaultdict
from datetime import date, timedelta

from core.models import TIPOS_REGRA, Violacao


class RegrasEngine:
    def __init__(self, regras, funcionarios):
        self.regras = [regra for regra in regras if regra.ativo and regra.tipo in TIPOS_REGRA]
        self.funcionarios = [funcionario for funcionario in funcionarios if funcionario.ativo]

    def validar_intervalo(self, de, ate, resolver):
        agenda = {}
        atual = de
        while atual <= ate:
            agenda[atual] = resolver(atual)
            atual += timedelta(days=1)
        violacoes = []
        for regra in self.regras:
            violacoes.extend(self._aplicar(regra, agenda))
        violacoes.sort(key=lambda item: (item.data, item.tipo, item.mensagem))
        return violacoes

    def _aplicar(self, regra, agenda):
        if regra.tipo == "folga_semanal":
            minimo = int(regra.parametros.get("dias", 0))
            return self._folgas_semanais(regra, agenda, self._selecionados(regra), minimo)
        if regra.tipo == "folga_domingo_mensal":
            return self._folgas_domingo_mensal(regra, agenda, self._selecionados(regra))
        if regra.tipo == "domingo_alternado":
            return self._domingos_alternados(regra, agenda, self._selecionados(regra))
        if regra.tipo == "cobertura_minima":
            return self._cobertura_minima(regra, agenda)
        if regra.tipo == "folga_simultanea_maxima":
            return self._folga_simultanea(regra, agenda)
        return []

    def _selecionados(self, regra):
        sexo = regra.filtros.get("sexo")
        grupos = regra.filtros.get("grupos") or []
        resultado = []
        for funcionario in self.funcionarios:
            if sexo and funcionario.sexo != sexo:
                continue
            if grupos and not any(item in funcionario.grupos for item in grupos):
                continue
            resultado.append(funcionario)
        return resultado

    @staticmethod
    def _agrupar_semanas(agenda, inicio_semana=0):
        grupos = defaultdict(list)
        for dia in sorted(agenda):
            if agenda[dia] is None:
                continue
            deslocamento = (dia.weekday() - inicio_semana) % 7
            grupos[dia - timedelta(days=deslocamento)].append(dia)
        return grupos

    @staticmethod
    def _agrupar_domingos(agenda):
        grupos = defaultdict(list)
        for dia in sorted(agenda):
            if agenda[dia] is not None and dia.weekday() == 6:
                grupos[(dia.year, dia.month)].append(dia)
        completos = {}
        for chave, dias in grupos.items():
            ano, mes = chave
            esperados = [
                date(ano, mes, dia)
                for dia in range(1, _ultimo_dia(ano, mes) + 1)
                if date(ano, mes, dia).weekday() == 6
            ]
            if dias == esperados:
                completos[chave] = dias
        return completos

    def _folgas_semanais(self, regra, agenda, selecionados, minimo):
        violacoes = []
        for inicio, dias in sorted(self._agrupar_semanas(agenda).items()):
            if len(dias) != 7:
                continue
            for funcionario in selecionados:
                folgas = sum(1 for dia in dias if funcionario.id not in agenda[dia])
                if folgas < minimo:
                    violacoes.append(
                        Violacao(
                            data=inicio.isoformat(),
                            tipo=regra.tipo,
                            regra=regra.nome,
                            funcionario_id=funcionario.id,
                            mensagem=(
                                f"{funcionario.nome}: {folgas} folga(s) na semana "
                                f"(mínimo {minimo})"
                            ),
                        )
                    )
        return violacoes

    def _folgas_domingo_mensal(self, regra, agenda, selecionados):
        minimo = int(regra.parametros.get("minimo", 1))
        violacoes = []
        for chave, domingos in sorted(self._agrupar_domingos(agenda).items()):
            for funcionario in selecionados:
                folgas = sum(1 for dia in domingos if funcionario.id not in agenda[dia])
                if folgas < minimo:
                    violacoes.append(
                        Violacao(
                            data=domingos[0].isoformat(),
                            tipo=regra.tipo,
                            regra=regra.nome,
                            funcionario_id=funcionario.id,
                            mensagem=(
                                f"{funcionario.nome}: {folgas} folga(s) de domingo "
                                f"no mês (mínimo {minimo})"
                            ),
                        )
                    )
        return violacoes

    def _domingos_alternados(self, regra, agenda, selecionados):
        violacoes = []
        domingos_por_mes = self._agrupar_domingos(agenda)
        for chave, domingos in sorted(domingos_por_mes.items()):
            for funcionario in selecionados:
                estados = [funcionario.id not in agenda[dia] for dia in domingos]
                for indice in range(1, len(estados)):
                    if estados[indice] == estados[indice - 1]:
                        situacao = "folga" if estados[indice] else "trabalho"
                        violacoes.append(
                            Violacao(
                                data=domingos[indice].isoformat(),
                                tipo=regra.tipo,
                                regra=regra.nome,
                                funcionario_id=funcionario.id,
                                mensagem=(
                                    f"{funcionario.nome}: dois domingos seguidos de "
                                    f"{situacao} no mês"
                                ),
                            )
                        )
        if "dias_folga" in regra.parametros:
            minimo = int(regra.parametros["dias_folga"])
            violacoes.extend(self._folgas_semanais(regra, agenda, selecionados, minimo))
        return violacoes

    def _cobertura_minima(self, regra, agenda):
        grupo = str(regra.parametros.get("grupo") or "")
        minimo = int(regra.parametros.get("minimo", 0))
        membros = [item for item in self.funcionarios if grupo in item.grupos]
        violacoes = []
        for dia in sorted(agenda):
            trabalhando = agenda[dia]
            if trabalhando is None:
                continue
            presentes = sum(1 for item in membros if item.id in trabalhando)
            if presentes < minimo:
                violacoes.append(
                    Violacao(
                        data=dia.isoformat(),
                        tipo=regra.tipo,
                        regra=regra.nome,
                        mensagem=(
                            f"Grupo '{grupo}': {presentes} trabalhando "
                            f"(mínimo {minimo})"
                        ),
                    )
                )
        return violacoes

    def _folga_simultanea(self, regra, agenda):
        grupo = str(regra.parametros.get("grupo") or "")
        maximo = int(regra.parametros.get("maximo_folgas", 0))
        membros = [item for item in self.funcionarios if grupo in item.grupos]
        violacoes = []
        for dia in sorted(agenda):
            trabalhando = agenda[dia]
            if trabalhando is None:
                continue
            folgando = [item for item in membros if item.id not in trabalhando]
            if len(folgando) > maximo:
                nomes = ", ".join(item.nome for item in folgando)
                violacoes.append(
                    Violacao(
                        data=dia.isoformat(),
                        tipo=regra.tipo,
                        regra=regra.nome,
                        mensagem=(
                            f"Grupo '{grupo}': {len(folgando)} em folga no mesmo dia "
                            f"(máximo {maximo}) - {nomes}"
                        ),
                    )
                )
        return violacoes


def _ultimo_dia(ano, mes):
    if mes == 12:
        return 31
    return (date(ano, mes + 1, 1) - timedelta(days=1)).day
