from ui.icons import caminho_svg, icone
from ui.theme import PALETA, PALETA_ESCURA, PALETA_CLARA, aplicar_tema

NOMES = (
    "escala",
    "modelos-semanas",
    "funcionarios",
    "restricoes",
    "dados",
    "configs",
    "sobre",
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
        assert PALETA["FUNDO"] == "#ffffff"
        assert PALETA["TEXTO"] == "#0a0a0a"
        assert PALETA["REALCE"] == "#2563eb"
        assert PALETA["ICONE"] == "#18181b"
        assert qapp.styleSheet()
        assert "background: #ffffff" in qapp.styleSheet()
    finally:
        aplicar_tema(qapp, "escuro")
    assert PALETA["FUNDO"] == PALETA_ESCURA["FUNDO"]
    assert PALETA == PALETA_ESCURA


def test_paletas_mesmas_chaves():
    assert set(PALETA_CLARA) == set(PALETA_ESCURA)
