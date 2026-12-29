from calendar import monthrange
from datetime import date, timedelta

from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from core.models import DIAS_SIGLAS, SITUACAO_FOLGA, SITUACAO_TRABALHO

COR_CABECALHO = "1E293B"
COR_TRABALHO = "DCFCE7"
COR_TEXTO_TRABALHO = "166534"
COR_FOLGA = "FEF3C7"
COR_TEXTO_FOLGA = "92400E"
COR_ZEBRA = "F8FAFC"
COR_TITULO = "EEF2F7"
COR_TITULO_TEXTO = "0F172A"
COR_META_ROTULO = "334155"
COR_BORDA = "CBD5E1"
COR_BORDA_CABECALHO = "334155"
COR_BORDA_RODAPE = "64748B"
COR_RODAPE = "E2E8F0"
COR_RODAPE_TEXTO = "0F172A"
FONTE = "Calibri"
TITULO_SISTEMA = "SOET"
DIAS_EXPORTACAO = ("Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom")
OPCOES_SITUACAO = '"T,F,T*abt,T*INT,T*FEC"'
LINHA_TITULO = 1
LINHA_CABECALHO = 5
LINHA_DADOS = 6


class ExportadorExcel:
    def exportar_semana(self, caminho, inicio, funcionarios, resolver, modelos_texto=""):
        workbook = Workbook()
        planilha = workbook.active
        planilha.title = f"semana-{inicio:%d-%m-%Y}"
        estilos = self._estilos_semana()
        fim = inicio + timedelta(days=6)
        self._configurar_pagina(planilha)
        self._titulo_meta(
            planilha,
            (
                ("Modelo", modelos_texto or "—"),
                (
                    "Data",
                    f"{inicio:%d/%m/%Y} a {fim:%d/%m/%Y} · Gerado em {date.today():%d/%m/%Y}",
                ),
            ),
            8,
            estilos,
        )
        colunas = ["Funcionário"] + [
            f"{DIAS_EXPORTACAO[(inicio + timedelta(days=posicao)).weekday()]} "
            f"{(inicio + timedelta(days=posicao)):%d/%m}"
            for posicao in range(7)
        ]
        self._cabecalho(planilha, colunas, estilos)
        linha = LINHA_DADOS
        for deslocamento, funcionario in enumerate(funcionarios):
            planilha.row_dimensions[linha].height = 23
            fundo = estilos["zebra"] if deslocamento % 2 == 1 else estilos["branco"]
            nome = planilha.cell(row=linha, column=1, value=funcionario.nome)
            nome.font = estilos["celula"]
            nome.fill = fundo
            nome.border = estilos["borda"]
            nome.alignment = Alignment(horizontal="left", vertical="center")
            for posicao in range(7):
                trabalhando = resolver(inicio + timedelta(days=posicao))
                if trabalhando is None:
                    valor = None
                elif funcionario.id in trabalhando:
                    valor = SITUACAO_TRABALHO
                else:
                    valor = SITUACAO_FOLGA
                celula = planilha.cell(row=linha, column=posicao + 2, value=valor)
                celula.font = estilos["celula"]
                celula.fill = fundo
                celula.border = estilos["borda"]
                celula.alignment = Alignment(horizontal="center", vertical="center")
                self._estilo_situacao(celula, valor, estilos)
            linha += 1
        fim_dados = linha - 1
        self._rodape(planilha, linha, fim_dados, funcionarios, estilos)
        for posicao in range(2, 9):
            planilha.column_dimensions[get_column_letter(posicao)].width = 15
        planilha.column_dimensions["A"].width = min(
            42,
            max(
                32,
                max(
                    (len(funcionario.nome) + 4 for funcionario in funcionarios),
                    default=32,
                ),
            ),
        )
        if funcionarios:
            intervalo = f"B{LINHA_DADOS}:H{fim_dados}"
            validacao = DataValidation(type="list", formula1=OPCOES_SITUACAO, allow_blank=True)
            validacao.promptTitle = "Situação"
            validacao.prompt = "Escolha T, F ou código de cobertura (T*)"
            planilha.add_data_validation(validacao)
            validacao.add(intervalo)
            planilha.conditional_formatting.add(
                intervalo,
                CellIsRule(
                    operator="equal",
                    formula=['"F"'],
                    fill=estilos["folga"],
                    font=estilos["folga_fonte"],
                ),
            )
            planilha.conditional_formatting.add(
                intervalo,
                FormulaRule(
                    formula=[f'LEFT(B{LINHA_DADOS},2)="T*"'],
                    fill=estilos["cobertura"],
                    font=estilos["cobertura_fonte"],
                ),
            )
            planilha.conditional_formatting.add(
                intervalo,
                CellIsRule(
                    operator="equal",
                    formula=['"T"'],
                    fill=estilos["trabalho"],
                    font=estilos["trabalho_fonte"],
                ),
            )
            planilha.auto_filter.ref = f"A{LINHA_CABECALHO}:H{fim_dados}"
        planilha.freeze_panes = f"B{LINHA_DADOS}"
        planilha.print_title_rows = f"{LINHA_CABECALHO}:{LINHA_CABECALHO}"
        workbook.save(caminho)
        return caminho

    def _estilos_semana(self):
        borda_fina = Side(style="thin", color=COR_BORDA)
        borda_cabecalho = Side(style="thin", color=COR_BORDA_CABECALHO)
        borda_rodape = Side(style="medium", color=COR_BORDA_RODAPE)
        return {
            "titulo_fonte": Font(name=FONTE, bold=True, size=14, color=COR_TITULO_TEXTO),
            "titulo_fundo": PatternFill("solid", fgColor=COR_TITULO),
            "meta_rotulo": Font(name=FONTE, bold=True, size=10, color=COR_META_ROTULO),
            "meta_valor": Font(name=FONTE, size=10, color=COR_TITULO_TEXTO),
            "cabecalho_fonte": Font(name=FONTE, bold=True, size=11, color="FFFFFF"),
            "cabecalho_fundo": PatternFill("solid", fgColor=COR_CABECALHO),
            "cabecalho_borda": Border(
                left=borda_cabecalho,
                right=borda_cabecalho,
                top=borda_cabecalho,
                bottom=borda_cabecalho,
            ),
            "celula": Font(name=FONTE, size=10, color=COR_CABECALHO),
            "borda": Border(
                left=borda_fina, right=borda_fina, top=borda_fina, bottom=borda_fina
            ),
            "zebra": PatternFill("solid", fgColor=COR_ZEBRA),
            "branco": PatternFill("solid", fgColor="FFFFFF"),
            "folga": PatternFill("solid", fgColor=COR_FOLGA),
            "folga_fonte": Font(name=FONTE, bold=True, size=10, color=COR_TEXTO_FOLGA),
            "trabalho": PatternFill("solid", fgColor=COR_TRABALHO),
            "trabalho_fonte": Font(name=FONTE, bold=True, size=10, color=COR_TEXTO_TRABALHO),
            "cobertura": PatternFill("solid", fgColor="DBEAFE"),
            "cobertura_fonte": Font(name=FONTE, bold=True, size=10, color="1E40AF"),
            "rodape_fundo": PatternFill("solid", fgColor=COR_RODAPE),
            "rodape_fonte": Font(name=FONTE, bold=True, size=10, color=COR_RODAPE_TEXTO),
            "rodape_borda": Border(
                left=borda_fina, right=borda_fina, top=borda_rodape, bottom=borda_fina
            ),
        }

    @staticmethod
    def _configurar_pagina(planilha):
        planilha.sheet_properties.pageSetUpPr.fitToPage = True
        planilha.page_setup.orientation = "landscape"
        planilha.page_setup.paperSize = planilha.PAPERSIZE_A4
        planilha.page_setup.fitToWidth = 1
        planilha.page_setup.fitToHeight = 0
        planilha.page_margins.left = 0.4
        planilha.page_margins.right = 0.4
        planilha.page_margins.top = 0.5
        planilha.page_margins.bottom = 0.5

    @staticmethod
    def _titulo_meta(planilha, metadados, total_colunas, estilos):
        planilha.row_dimensions[LINHA_TITULO].height = 28
        for coluna in range(1, total_colunas + 1):
            planilha.cell(row=LINHA_TITULO, column=coluna).fill = estilos["titulo_fundo"]
        titulo = planilha.cell(row=LINHA_TITULO, column=1, value=TITULO_SISTEMA)
        titulo.font = estilos["titulo_fonte"]
        titulo.alignment = Alignment(horizontal="left", vertical="center")
        for deslocamento, (rotulo, valor) in enumerate(metadados, start=1):
            linha = LINHA_TITULO + deslocamento
            planilha.row_dimensions[linha].height = 20
            celula_rotulo = planilha.cell(row=linha, column=1, value=rotulo)
            celula_rotulo.font = estilos["meta_rotulo"]
            celula_rotulo.alignment = Alignment(horizontal="left", vertical="center")
            celula_valor = planilha.cell(row=linha, column=2, value=valor)
            celula_valor.font = estilos["meta_valor"]
            celula_valor.alignment = Alignment(horizontal="left", vertical="center")

    @staticmethod
    def _cabecalho(planilha, colunas, estilos):
        planilha.row_dimensions[LINHA_CABECALHO].height = 26
        for coluna, nome in enumerate(colunas, start=1):
            celula = planilha.cell(row=LINHA_CABECALHO, column=coluna, value=nome)
            celula.font = estilos["cabecalho_fonte"]
            celula.fill = estilos["cabecalho_fundo"]
            celula.border = estilos["cabecalho_borda"]
            celula.alignment = Alignment(
                horizontal="center", vertical="center", wrap_text=True
            )

    @staticmethod
    def _estilo_situacao(celula, valor, estilos):
        if valor == SITUACAO_FOLGA:
            celula.fill = estilos["folga"]
            celula.font = estilos["folga_fonte"]
        elif valor == SITUACAO_TRABALHO:
            celula.fill = estilos["trabalho"]
            celula.font = estilos["trabalho_fonte"]

    @staticmethod
    def _rodape(planilha, linha, fim_dados, funcionarios, estilos):
        planilha.row_dimensions[linha].height = 24
        rotulo = planilha.cell(row=linha, column=1, value="T/F")
        rotulo.font = estilos["rodape_fonte"]
        rotulo.fill = estilos["rodape_fundo"]
        rotulo.border = estilos["rodape_borda"]
        rotulo.alignment = Alignment(horizontal="left", vertical="center")
        for posicao in range(7):
            letra = get_column_letter(posicao + 2)
            if funcionarios:
                valor = (
                    f'="T "&COUNTIF({letra}{LINHA_DADOS}:{letra}{fim_dados},"T*")'
                    f'&" · F "&COUNTIF({letra}{LINHA_DADOS}:{letra}{fim_dados},"F")'
                )
            else:
                valor = '="T 0 · F 0"'
            celula = planilha.cell(row=linha, column=posicao + 2, value=valor)
            celula.font = estilos["rodape_fonte"]
            celula.fill = estilos["rodape_fundo"]
            celula.border = estilos["rodape_borda"]
            celula.alignment = Alignment(horizontal="center", vertical="center")

    def exportar_intervalo(self, caminho, de, ate, funcionarios, resolver):
        workbook = Workbook()
        workbook.remove(workbook.active)
        for ano, mes in _meses(de, ate):
            inicio = max(de, date(ano, mes, 1))
            fim = min(ate, date(ano, mes, monthrange(ano, mes)[1]))
            planilha = workbook.create_sheet(f"{ano}-{mes:02d}")
            self._montar_mes(planilha, inicio, fim, funcionarios, resolver)
        workbook.save(caminho)
        return caminho

    def _montar_mes(self, planilha, inicio, fim, funcionarios, resolver):
        titulo = Font(name=FONTE, bold=True, size=14, color=COR_TITULO_TEXTO)
        subtitulo = Font(name=FONTE, size=10, color=COR_META_ROTULO)
        cabecalho_font = Font(name=FONTE, bold=True, size=10, color="FFFFFF")
        cabecalho_fill = PatternFill("solid", fgColor=COR_CABECALHO)
        celula_font = Font(name=FONTE, size=10, color=COR_CABECALHO)
        borda = Border(
            left=Side(style="thin", color=COR_BORDA),
            right=Side(style="thin", color=COR_BORDA),
            top=Side(style="thin", color=COR_BORDA),
            bottom=Side(style="thin", color=COR_BORDA),
        )
        centro = Alignment(horizontal="center", vertical="center")
        esquerda = Alignment(horizontal="left", vertical="center")

        planilha["A1"] = "SOET - Escala de trabalho"
        planilha["A1"].font = titulo
        planilha["A2"] = f"Período: {inicio.strftime('%d/%m/%Y')} a {fim.strftime('%d/%m/%Y')}"
        planilha["A2"].font = subtitulo

        linha_cabecalho = 4
        colunas = ["Data", "Dia"] + [funcionario.nome for funcionario in funcionarios]
        for indice, texto in enumerate(colunas, start=1):
            celula = planilha.cell(row=linha_cabecalho, column=indice, value=texto)
            celula.font = cabecalho_font
            celula.fill = cabecalho_fill
            celula.alignment = centro if indice > 2 else esquerda
            celula.border = borda

        atual = inicio
        linha = linha_cabecalho + 1
        while atual <= fim:
            trabalhando = resolver(atual)
            zebra = PatternFill("solid", fgColor=COR_ZEBRA) if linha % 2 == 0 else None
            valores = [
                atual.strftime("%d/%m/%Y"),
                DIAS_SIGLAS[atual.weekday()],
            ]
            for indice, texto in enumerate(valores, start=1):
                celula = planilha.cell(row=linha, column=indice, value=texto)
                celula.font = celula_font
                celula.alignment = esquerda if indice == 1 else centro
                celula.border = borda
                if zebra:
                    celula.fill = zebra
            for indice, funcionario in enumerate(funcionarios, start=3):
                if trabalhando is None:
                    texto = ""
                    preenchimento = zebra
                    cor = COR_CABECALHO
                elif funcionario.id in trabalhando:
                    texto = SITUACAO_TRABALHO
                    preenchimento = PatternFill("solid", fgColor=COR_TRABALHO)
                    cor = COR_TEXTO_TRABALHO
                else:
                    texto = SITUACAO_FOLGA
                    preenchimento = PatternFill("solid", fgColor=COR_FOLGA)
                    cor = COR_TEXTO_FOLGA
                celula = planilha.cell(row=linha, column=indice, value=texto)
                celula.font = Font(name=FONTE, bold=True, size=10, color=cor)
                celula.alignment = centro
                celula.border = borda
                if preenchimento is not None:
                    celula.fill = preenchimento
            atual = date.fromordinal(atual.toordinal() + 1)
            linha += 1

        planilha.freeze_panes = f"C{linha_cabecalho + 1}"
        planilha.column_dimensions["A"].width = 12
        planilha.column_dimensions["B"].width = 6
        for indice in range(3, len(colunas) + 1):
            planilha.column_dimensions[get_column_letter(indice)].width = 18
        planilha.page_setup.orientation = "landscape"
        planilha.sheet_properties.pageSetUpPr.fitToPage = True
        planilha.page_setup.fitToWidth = 1
        planilha.page_setup.fitToHeight = 0


def _meses(de, ate):
    resultado = []
    atual = date(de.year, de.month, 1)
    while atual <= ate:
        resultado.append((atual.year, atual.month))
        if atual.month == 12:
            atual = date(atual.year + 1, 1, 1)
        else:
            atual = date(atual.year, atual.month + 1, 1)
    return resultado
