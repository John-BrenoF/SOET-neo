from datetime import date

from openpyxl import load_workbook

from core.excel_exporter import ExportadorExcel


def test_exportar_mes(contexto, equipe, tmp_path):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.definir_modelo_semana(date(2026, 12, 14), "a")
    contexto.builder.editar_dia(date(2026, 12, 15), [equipe["rodrigo"]])
    caminho = tmp_path / "escala.xlsx"
    ExportadorExcel().exportar_intervalo(
        caminho,
        date(2026, 12, 14),
        date(2026, 12, 31),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
    )
    assert caminho.exists()
    workbook = load_workbook(caminho)
    assert workbook.sheetnames == ["2026-12"]
    planilha = workbook["2026-12"]
    assert planilha["A1"].value == "SOET - Escala de trabalho"
    assert planilha["A4"].value == "Data"
    assert planilha["C4"].value == "Rodrigo"
    assert planilha["F4"].value == "Ana"
    assert planilha["A5"].value == "14/12/2026"
    assert planilha["B5"].value == "Seg"
    assert planilha["C5"].value == "F"
    assert planilha["F5"].value == "T"
    assert planilha["C6"].value == "T"
    assert planilha["F6"].value == "F"


def test_exportar_ano(contexto, equipe, tmp_path):
    contexto.modelos.definir_dia("b", 6, [equipe["carlos"]])
    contexto.builder.gerar_intervalo(date(2026, 12, 14), date(2027, 1, 31), ["b"])
    caminho = tmp_path / "ano.xlsx"
    ExportadorExcel().exportar_intervalo(
        caminho,
        date(2026, 12, 14),
        date(2027, 1, 31),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
    )
    workbook = load_workbook(caminho)
    assert workbook.sheetnames == ["2026-12", "2027-01"]
    dezembro = workbook["2026-12"]
    domingo = dezembro["H7"].value
    assert domingo in ("T", "F")
    janeiro = workbook["2027-01"]
    linha_domingo = None
    for linha in range(5, 40):
        if janeiro.cell(row=linha, column=2).value == "Dom":
            linha_domingo = linha
            break
    assert linha_domingo is not None
    assert janeiro.cell(row=linha_domingo, column=3).value == "F"


def test_exportar_sem_dados(contexto, equipe, tmp_path):
    caminho = tmp_path / "vazio.xlsx"
    ExportadorExcel().exportar_intervalo(
        caminho,
        date(2026, 12, 14),
        date(2026, 12, 20),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
    )
    workbook = load_workbook(caminho)
    planilha = workbook["2026-12"]
    assert planilha["C5"].value is None
