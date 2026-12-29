from datetime import date

from openpyxl import load_workbook

from core.excel_exporter import ExportadorExcel


def _preparar(contexto, equipe):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.builder.definir_modelo_semana(date(2026, 12, 14), "a")
    contexto.builder.editar_dia(date(2026, 12, 15), [equipe["rodrigo"]])


def test_exportar_semana(contexto, equipe, tmp_path):
    _preparar(contexto, equipe)
    caminho = tmp_path / "semana.xlsx"
    ExportadorExcel().exportar_semana(
        caminho,
        date(2026, 12, 14),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
        "Modelo A",
    )
    workbook = load_workbook(caminho)
    assert workbook.sheetnames == ["semana-14-12-2026"]
    planilha = workbook["semana-14-12-2026"]
    assert planilha["A1"].value == "SOET"
    assert planilha["A2"].value == "Modelo"
    assert planilha["B2"].value == "Modelo A"
    assert planilha["A3"].value == "Data"
    assert planilha["B3"].value.startswith("14/12/2026 a 20/12/2026 · Gerado em")
    assert planilha["A5"].value == "Funcionário"
    assert planilha["B5"].value == "Seg 14/12"
    assert planilha["H5"].value == "Dom 20/12"
    linhas = {
        planilha.cell(row=linha, column=1).value: linha for linha in range(6, 12)
    }
    assert list(linhas) == ["John", "Marcos", "Rodrigo", "Ana", "Bia", "Carlos"]
    ana = linhas["Ana"]
    rodrigo = linhas["Rodrigo"]
    assert planilha.cell(row=ana, column=2).value == "T"
    assert planilha.cell(row=ana, column=3).value == "F"
    assert planilha.cell(row=rodrigo, column=2).value == "F"
    assert planilha.cell(row=rodrigo, column=3).value == "T"
    assert planilha.cell(row=linhas["John"], column=2).value == "F"
    rodape = 12
    assert planilha.cell(row=rodape, column=1).value == "T/F"
    assert planilha.cell(row=rodape, column=2).value.startswith(
        '="T "&COUNTIF(B6:B11,"T*")'
    )
    assert planilha.freeze_panes == "B6"
    assert planilha.auto_filter.ref == "A5:H11"


def test_exportar_semana_sem_escala(contexto, equipe, tmp_path):
    caminho = tmp_path / "vazio.xlsx"
    ExportadorExcel().exportar_semana(
        caminho,
        date(2026, 12, 14),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
    )
    workbook = load_workbook(caminho)
    planilha = workbook["semana-14-12-2026"]
    assert planilha["B2"].value == "—"
    for linha in range(6, 12):
        for coluna in range(2, 9):
            assert planilha.cell(row=linha, column=coluna).value is None


def test_exportar_semana_sem_funcionarios(contexto, tmp_path):
    caminho = tmp_path / "sem-equipe.xlsx"
    ExportadorExcel().exportar_semana(
        caminho,
        date(2026, 12, 14),
        contexto.funcionarios.ativos(),
        contexto.builder.resolver_dia,
    )
    workbook = load_workbook(caminho)
    planilha = workbook["semana-14-12-2026"]
    assert planilha["A6"].value == "T/F"
    assert planilha["B6"].value == '="T 0 · F 0"'
