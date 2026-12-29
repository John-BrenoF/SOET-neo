from datetime import date

import pytest

from core.config_store import ConfigStore
from core.employees_store import FuncionarioStore
from core.json_file import ler_json
from core.models import ModeloSemana, Regra
from core.models_store import ModeloStore
from core.schedule_store import EscalaStore


def test_adicionar_listar_atualizar_remover(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    funcionario = store.adicionar("Ana Souza", "F", ["caixa", "caixa"])
    assert funcionario.id
    assert funcionario.grupos == ["caixa"]
    assert store.listar()[0].nome == "Ana Souza"
    store.atualizar(funcionario.id, {"nome": "Ana Silva", "ativo": False})
    atualizado = store.obter(funcionario.id)
    assert atualizado.nome == "Ana Silva"
    assert atualizado.ativo is False
    assert store.ativos() == []
    store.remover(funcionario.id)
    assert store.listar() == []


def test_listar_ordenado_por_cargo_e_nome(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    store.adicionar("Zeca", grupos="caixa")
    store.adicionar("Ana", grupos="caixa")
    store.adicionar("Beto", grupos="balanca")
    store.adicionar("Sem Grupo")
    assert [item.nome for item in store.listar()] == ["Sem Grupo", "Beto", "Ana", "Zeca"]
    assert [item.nome for item in store.ativos()] == ["Sem Grupo", "Beto", "Ana", "Zeca"]


def test_listar_ordenado_por_nome(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    store.adicionar("Zeca", grupos="caixa")
    store.adicionar("Ana", grupos="caixa")
    store.adicionar("Beto", grupos="balanca")
    store.ordem = "nome"
    assert [item.nome for item in store.listar()] == ["Ana", "Beto", "Zeca"]


def test_config_ordenacao(tmp_path):
    config = ConfigStore(tmp_path / "config.json")
    assert config.ordenacao() == "cargo"
    config.salvar({"ordenacao": "nome"})
    assert config.ordenacao() == "nome"
    config.salvar({"ordenacao": "qualquer"})
    assert config.ordenacao() == "cargo"


def test_nome_obrigatorio(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    with pytest.raises(ValueError):
        store.adicionar("   ")
    with pytest.raises(KeyError):
        store.atualizar("inexistente", {"nome": "X"})
    with pytest.raises(KeyError):
        store.remover("inexistente")


def test_grupos_por_texto(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    funcionario = store.adicionar("Marcos", grupos="balanca, entregadores")
    assert funcionario.grupos == ["balanca", "entregadores"]
    assert len(store.por_grupo("balanca")) == 1


def test_foto_do_funcionario(tmp_path):
    store = FuncionarioStore(tmp_path / "funcionarios.json")
    funcionario = store.adicionar("Marcos", foto="/fotos/marcos.png")
    assert funcionario.foto == "/fotos/marcos.png"
    assert store.obter(funcionario.id).foto == "/fotos/marcos.png"
    store.atualizar(funcionario.id, {"foto": "/fotos/nova.png"})
    atualizado = store.obter(funcionario.id)
    assert atualizado.foto == "/fotos/nova.png"
    cru = ler_json(store.caminho, None)
    assert cru[0]["foto"] == "/fotos/nova.png"
    store.atualizar(funcionario.id, {"foto": ""})
    assert store.obter(funcionario.id).foto == ""
    assert store.por_grupo("inexistente") == []


def test_arquivo_invalido_gera_erro(tmp_path):
    caminho = tmp_path / "funcionarios.json"
    caminho.write_text("{ invalido", encoding="utf-8")
    store = FuncionarioStore(caminho)
    with pytest.raises(ValueError):
        store.listar()


def test_modelos_padrao_e_edicao(tmp_path):
    store = ModeloStore(tmp_path / "modelos.json")
    modelos = store.listar()
    assert sorted(modelos) == ["a", "b", "c", "d"]
    assert all(len(modelo.dias) == 7 for modelo in modelos.values())
    assert all(all(dia == [] for dia in modelo.dias) for modelo in modelos.values())
    store.definir_dia("a", 0, ["f1", "f2", "f1"])
    assert store.obter("a").dias[0] == ["f1", "f2"]
    assert store.obter("b").dias[0] == []
    with pytest.raises(ValueError):
        store.definir_dia("z", 0, [])
    with pytest.raises(ValueError):
        store.definir_dia("a", 7, [])


def test_remover_modelo(tmp_path):
    store = ModeloStore(tmp_path / "modelos.json")
    store.definir_dia("a", 0, ["f1", "f2"])
    store.definir_dia("b", 1, ["f3"])
    store.remover("a")
    assert store.obter("a").dias == [[] for _ in range(7)]
    assert store.obter("b").dias[1] == ["f3"]
    assert "a" not in ler_json(store.caminho, {})
    with pytest.raises(KeyError):
        store.remover("a")
    with pytest.raises(ValueError):
        store.remover("z")


def test_modelo_dict_roundtrip():
    modelo = ModeloSemana.de_dict("a", {"dias": [["f1"], [], [], [], [], [], []]})
    assert modelo.para_dict() == {
        "sigla": "a",
        "dias": [["f1"], [], [], [], [], [], []],
    }


def test_regra_dict_roundtrip():
    regra = Regra.de_dict(
        {"id": "x", "tipo": "cobertura_minima", "parametros": {"grupo": "g", "minimo": 2}}
    )
    assert regra.parametros["minimo"] == 2
    assert regra.para_dict()["tipo"] == "cobertura_minima"


def test_escala_dia_e_semana(tmp_path):
    store = EscalaStore(tmp_path / "escala.json")
    segunda = date(2026, 12, 14)
    store.definir_modelo_semana(segunda, "a")
    assert store.modelo_da_semana(segunda) == "a"
    store.definir_dia(segunda, ["f1", "f2"])
    assert store.obter_dia(segunda) == {"trabalham": ["f1", "f2"]}
    store.limpar_dia(segunda)
    assert store.obter_dia(segunda) is None
    store.definir_modelo_semana(segunda, None)
    assert store.modelo_da_semana(segunda) is None
    with pytest.raises(ValueError):
        store.definir_modelo_semana(segunda, "z")


def test_escala_limpar_intervalo(tmp_path):
    store = EscalaStore(tmp_path / "escala.json")
    store.definir_modelo_semana(date(2026, 12, 14), "a")
    store.definir_modelo_semana(date(2026, 12, 21), "b")
    store.definir_dia(date(2026, 12, 16), ["f1"])
    store.definir_dia(date(2026, 12, 25), ["f2"])
    store.limpar_intervalo(date(2026, 12, 15), date(2026, 12, 20))
    assert store.modelo_da_semana(date(2026, 12, 14)) is None
    assert store.modelo_da_semana(date(2026, 12, 21)) == "b"
    assert store.obter_dia(date(2026, 12, 16)) is None
    assert store.obter_dia(date(2026, 12, 25)) == {"trabalham": ["f2"]}


def test_config_data_inicio_padrao(tmp_path):
    from core.config_store import ConfigStore

    store = ConfigStore(tmp_path / "config.json")
    assert store.data_inicio() == date(2026, 12, 14)
    store.salvar({"data_inicio": "2027-02-01"})
    assert store.data_inicio() == date(2027, 2, 1)
    store.salvar({"data_inicio": "abc"})
    assert store.data_inicio() == date(2026, 12, 14)


def test_salvar_atomico(tmp_path):
    caminho = tmp_path / "dados.json"
    ler_json(caminho, [])
    assert ler_json(caminho, []) == []
    assert not (caminho.with_name("dados.json.tmp")).exists()
