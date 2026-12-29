import pytest

from core.history_store import HistoricoStore


def test_salvar_listar_restaurar(tmp_path):
    dados = tmp_path / "data"
    dados.mkdir()
    (dados / "funcionarios.json").write_text('{"x": 1}', encoding="utf-8")
    store = HistoricoStore(dados)
    assert store.listar() == []
    primeiro = store.salvar("Ponto 1")
    (dados / "funcionarios.json").write_text('{"x": 2}', encoding="utf-8")
    segundo = store.salvar("Ponto 2")
    pontos = store.listar()
    assert [ponto["rotulo"] for ponto in pontos] == ["Ponto 2", "Ponto 1"]
    assert pontos[0]["id"] == segundo
    store.restaurar(primeiro)
    conteudo = (dados / "funcionarios.json").read_text(encoding="utf-8")
    assert conteudo == '{"x": 1}'


def test_restaurar_remove_arquivos_novos(tmp_path):
    dados = tmp_path / "data"
    dados.mkdir()
    store = HistoricoStore(dados)
    ponto = store.salvar("vazio")
    (dados / "regras.json").write_text("[]", encoding="utf-8")
    store.restaurar(ponto)
    assert not (dados / "regras.json").exists()


def test_restaurar_ponto_invalido(tmp_path):
    store = HistoricoStore(tmp_path / "data")
    with pytest.raises(ValueError):
        store.restaurar("nao-existe")
    with pytest.raises(ValueError):
        store.restaurar("../funcionarios.json")
