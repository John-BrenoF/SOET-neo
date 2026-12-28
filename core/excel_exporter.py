from calendar import monthrange
from datetime import date

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from core.models import DIAS_SIGLAS, SITUACAO_FOLGA, SITUACAO_TRABALHO

COR_CABECALHO = "1E293B"
COR_TRABALHO = "DCFCE7"
COR_TEXTO_TRABALHO = "166534"
COR_FOLGA = "FEF3C7"
COR_TEXTO_FOLGA = "92400E"
COR_ZEBRA = "F8FAFC"
COR_TITULO = "EEF2F7"


class ExportadorExcel:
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
        titulo = Font(name="Calibri", bold=True, size=14, color="0F172A")
        subtitulo = Font(name="Calibri", size=10, color="334155")
        cabecalho_font = Font(name="Calibri", bold=True, size=10, color="FFFFFF")
        cabecalho_fill = PatternFill("solid", fgColor=COR_CABECALHO)
        celula_font = Font(name="Calibri", size=10, color="1E293B")
        borda = Border(
            left=Side(style="thin", color="CBD5E1"),
            right=Side(style="thin", color="CBD5E1"),
            top=Side(style="thin", color="CBD5E1"),
            bottom=Side(style="thin", color="CBD5E1"),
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
                    cor = "1E293B"
                elif funcionario.id in trabalhando:
                    texto = SITUACAO_TRABALHO
                    preenchimento = PatternFill("solid", fgColor=COR_TRABALHO)
                    cor = COR_TEXTO_TRABALHO
                else:
                    texto = SITUACAO_FOLGA
                    preenchimento = PatternFill("solid", fgColor=COR_FOLGA)
                    cor = COR_TEXTO_FOLGA
                celula = planilha.cell(row=linha, column=indice, value=texto)
                celula.font = Font(name="Calibri", bold=True, size=10, color=cor)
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
