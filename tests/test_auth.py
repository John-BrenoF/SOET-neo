import json

import pytest

from core.auth import ATRASO_SEGUNDOS, ITERACOES, TAMANHO_SAL, ContaStore


def _conta(tmp_path, monkeypatch):
    sleeps = []
    monkeypatch.setattr("core.auth.time.sleep", sleeps.append)
    return ContaStore(tmp_path / "conta.json"), sleeps


def test_criar_conta_guarda_somente_hash(tmp_path, monkeypatch):
    conta, sleeps = _conta(tmp_path, monkeypatch)
    assert not conta.criada()
    conta.criar("joao", "senha-secreta")
    assert conta.criada()
    assert conta.usuario() == "joao"
    cru = (tmp_path / "conta.json").read_text(encoding="utf-8")
    assert "senha-secreta" not in cru
    dados = json.loads(cru)
    assert dados["hash"] and dados["sal"]
    assert len(dados["hash"]) == 64
    assert len(bytes.fromhex(dados["sal"])) == TAMANHO_SAL
    assert dados["iteracoes"] == ITERACOES == 600_000
    assert sleeps == []


def test_verificar_sempre_demora_dois_segundos(tmp_path, monkeypatch):
    conta, sleeps = _conta(tmp_path, monkeypatch)
    conta.criar("joao", "senha-secreta")
    assert ATRASO_SEGUNDOS == 2.0
    assert sleeps == []
    assert conta.verificar("joao", "senha-secreta")
    assert sleeps == [2.0]
    assert not conta.verificar("joao", "senha-errada")
    assert sleeps == [2.0, 2.0]
    assert not conta.verificar("outro", "senha-secreta")
    assert sleeps == [2.0, 2.0, 2.0]


def test_verificar_sem_conta(tmp_path, monkeypatch):
    conta, sleeps = _conta(tmp_path, monkeypatch)
    assert not conta.verificar("joao", "qualquer")
    assert sleeps == [2.0]
    assert not conta.criada()


def test_criar_conta_uma_vez_somente(tmp_path, monkeypatch):
    conta, _ = _conta(tmp_path, monkeypatch)
    conta.criar("joao", "senha-secreta")
    with pytest.raises(ValueError, match="Já existe uma conta"):
        conta.criar("maria", "outra-senha")
    assert conta.usuario() == "joao"


def test_criar_conta_campos_obrigatorios(tmp_path, monkeypatch):
    conta, _ = _conta(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="nome da conta"):
        conta.criar("   ", "senha")
    with pytest.raises(ValueError, match="senha"):
        conta.criar("joao", "")
    assert not conta.criada()


def test_alterar_senha(tmp_path, monkeypatch):
    conta, sleeps = _conta(tmp_path, monkeypatch)
    conta.criar("joao", "senha-antiga")
    with pytest.raises(ValueError, match="Senha atual incorreta"):
        conta.alterar_senha("errada", "senha-nova")
    assert conta.verificar("joao", "senha-antiga")
    assert sleeps == [2.0, 2.0]
    conta.alterar_senha("senha-antiga", "senha-nova")
    assert conta.verificar("joao", "senha-nova")
    assert not conta.verificar("joao", "senha-antiga")
    cru = (tmp_path / "conta.json").read_text(encoding="utf-8")
    assert "senha-nova" not in cru and "senha-antiga" not in cru


def test_alterar_senha_vazia(tmp_path, monkeypatch):
    conta, _ = _conta(tmp_path, monkeypatch)
    conta.criar("joao", "senha-antiga")
    with pytest.raises(ValueError, match="nova senha"):
        conta.alterar_senha("senha-antiga", "")


def test_foto_da_conta_persiste(tmp_path, monkeypatch):
    conta, _ = _conta(tmp_path, monkeypatch)
    conta.criar("joao", "senha-secreta")
    assert conta.foto() == ""
    conta.definir_foto("/tmp/foto.png")
    assert conta.foto() == "/tmp/foto.png"
    dados = json.loads((tmp_path / "conta.json").read_text(encoding="utf-8"))
    assert dados["foto"] == "/tmp/foto.png"
    assert dados["hash"]
    assert conta.verificar("joao", "senha-secreta")
    conta.alterar_senha("senha-secreta", "senha-nova")
    assert conta.foto() == "/tmp/foto.png"
    cru = (tmp_path / "conta.json").read_text(encoding="utf-8")
    assert "senha-nova" not in cru


def test_definir_foto_sem_conta(tmp_path, monkeypatch):
    conta, _ = _conta(tmp_path, monkeypatch)
    with pytest.raises(ValueError, match="conta"):
        conta.definir_foto("/tmp/foto.png")
