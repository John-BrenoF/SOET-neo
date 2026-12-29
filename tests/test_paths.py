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


def test_diretorios_padrao(tmp_path, monkeypatch):
    monkeypatch.setattr("core.paths.diretorio_usuario", lambda: tmp_path)
    monkeypatch.delenv("SOET_DATA_DIR", raising=False)
    monkeypatch.delenv("SOET_TRANSFER_DIR", raising=False)
    assert diretorio_dados().name == "data"
    assert diretorio_transferencia().name == "data_configs_model"


def test_pastas_salvas_alteram_destino(tmp_path, monkeypatch):
    from core import paths

    monkeypatch.setattr(paths, "diretorio_usuario", lambda: tmp_path)
    monkeypatch.delenv("SOET_DATA_DIR", raising=False)
    monkeypatch.delenv("SOET_TRANSFER_DIR", raising=False)
    paths.salvar_pastas(tmp_path / "outros-dados", tmp_path / "outra-transfer")
    assert paths.diretorio_dados() == tmp_path / "outros-dados"
    assert paths.diretorio_transferencia() == tmp_path / "outra-transfer"
    salvas = paths.pastas_salvas()
    assert salvas["dados"] == str(tmp_path / "outros-dados")
    assert salvas["transferencia"] == str(tmp_path / "outra-transfer")
    monkeypatch.setenv("SOET_DATA_DIR", str(tmp_path / "pasta-env"))
    assert paths.diretorio_dados() == tmp_path / "pasta-env"
    monkeypatch.delenv("SOET_DATA_DIR")
    assert paths.diretorio_dados() == tmp_path / "outros-dados"
