from core.paths import caminho_icone, diretorio_base, diretorio_dados, diretorio_transferencia


def test_icone_existe():
    icone = caminho_icone()
    assert icone.exists()
    assert icone.name == "logo.png"


def test_icone_carrega_no_qt(qapp):
    from PySide6.QtGui import QIcon

    icone = QIcon(str(caminho_icone()))
    assert not icone.isNull()
    assert icone.availableSizes()


def test_tamanhos_do_icone():
    for tamanho in (16, 24, 32, 48, 64, 128, 256):
        caminho = diretorio_base() / "assets" / "icons" / f"{tamanho}x{tamanho}" / "soet-neo.png"
        assert caminho.exists(), caminho


def test_diretorios_padrao():
    assert diretorio_dados().name == "data"
    assert diretorio_transferencia().name == "data_configs_model"
