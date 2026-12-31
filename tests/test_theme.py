from ui.icons import caminho_svg, icone
from ui.theme import PALETA, PALETA_ESCURA, PALETA_CLARA, aplicar_tema

NOMES = (
    "escala",
    "modelos-semanas",
    "funcionarios",
    "restricoes",
    "notificacoes",
    "dados",
    "configs",
    "sobre",
    "save",
    "zap",
    "layers",
    "download",
    "upload",
    "chevron-left",
    "chevron-right",
    "calendar",
    "user",
    "refresh-cw",
    "trash-2",
    "rotate-ccw",
    "user-plus",
    "edit-2",
    "user-minus",
    "plus",
    "folder",
    "file-text",
    "check-circle",
)


def test_icones_existem():
    for nome in NOMES:
        assert caminho_svg(nome).exists(), nome


def test_icone_renderiza(qapp):
    for nome in NOMES:
        simbolo = icone(nome, 20)
        assert not simbolo.isNull(), nome
        assert simbolo.availableSizes(), nome


def test_icone_muda_com_tema(qapp):
    aplicar_tema(qapp, "escuro")
    escura = icone("escala", 16).pixmap(16, 16).toImage()
    aplicar_tema(qapp, "claro")
    clara = icone("escala", 16).pixmap(16, 16).toImage()
    aplicar_tema(qapp, "escuro")
    assert escura != clara


def test_tema_claro(qapp):
    aplicar_tema(qapp, "claro")
    try:
        assert PALETA["FUNDO"] == "#f3f4f6"
        assert PALETA["SUPERFICIE"] == "#ffffff"
        assert PALETA["TEXTO"] == "#1f2937"
        assert PALETA["REALCE"] == "#22c55e"
        assert PALETA["ICONE"] == "#1f2937"
        assert qapp.styleSheet()
        assert "background: #f3f4f6" in qapp.styleSheet()
    finally:
        aplicar_tema(qapp, "escuro")
    assert PALETA["FUNDO"] == PALETA_ESCURA["FUNDO"]
    assert PALETA == PALETA_ESCURA


def test_paletas_mesmas_chaves():
    assert set(PALETA_CLARA) == set(PALETA_ESCURA)


def test_cores_pedidas_dos_temas():
    assert PALETA_CLARA["FUNDO"] == "#f3f4f6"
    assert PALETA_CLARA["SUPERFICIE"] == "#ffffff"
    assert PALETA_CLARA["BORDA"] == "#9ca3af"
    assert PALETA_CLARA["BORDA_SUTIL"] == "#cbd5e1"
    assert PALETA_CLARA["BOTAO"] == "#e5e7eb"
    assert PALETA_CLARA["REALCE"] == "#22c55e"
    assert PALETA_CLARA["SELECIONADO"] == "#d6e4da"
    assert PALETA_CLARA["NAV_TEXTO"] == "#1a5c32"
    assert PALETA_CLARA["TRABALHO"] == "#d3ebd9"
    assert PALETA_CLARA["TRABALHO_TEXTO"] == "#156b38"
    assert PALETA_CLARA["FOLGA"] == "#f3dfb8"
    assert PALETA_CLARA["FOLGA_TEXTO"] == "#8a5a14"
    assert PALETA_CLARA["SEM_FUNDO"] == "#f5f5f5"
    assert PALETA_CLARA["STATUS"] == "#e5e7eb"
    assert PALETA_CLARA["STATUS_TEXTO"] == "#374151"
    assert PALETA_ESCURA["FUNDO"] == "#1c1c1c"
    assert PALETA_ESCURA["BORDA"] == "#8a888e"
    assert PALETA_ESCURA["BORDA_SUTIL"] == "#535255"
    assert PALETA_ESCURA["REALCE"] == "#00534e"


def _luminancia(hexadecimal):
    canais = [
        int(hexadecimal[indice : indice + 2], 16) / 255 for indice in (1, 3, 5)
    ]
    ajustados = [
        valor / 12.92 if valor <= 0.03928 else ((valor + 0.055) / 1.055) ** 2.4
        for valor in canais
    ]
    return 0.2126 * ajustados[0] + 0.7152 * ajustados[1] + 0.0722 * ajustados[2]


def _contraste(primeiro, segundo):
    alto, baixo = sorted(
        (_luminancia(primeiro), _luminancia(segundo)), reverse=True
    )
    return (alto + 0.05) / (baixo + 0.05)


def test_tema_claro_contraste(qapp):
    aplicar_tema(qapp, "claro")
    try:
        pares = (
            ("TEXTO", "FUNDO"),
            ("TEXTO", "SUPERFICIE"),
            ("SUAVE", "SUPERFICIE"),
            ("TRABALHO_TEXTO", "TRABALHO"),
            ("FOLGA_TEXTO", "FOLGA"),
            ("SEM_TEXTO", "SEM_FUNDO"),
            ("FORA_TEXTO", "FORA_FUNDO"),
            ("REALCE_TEXTO", "REALCE"),
            ("ERRO", "SUPERFICIE"),
        )
        for texto, fundo in pares:
            razao = _contraste(PALETA[texto], PALETA[fundo])
            assert razao >= 4.5, (texto, fundo, round(razao, 2))
    finally:
        aplicar_tema(qapp, "escuro")
