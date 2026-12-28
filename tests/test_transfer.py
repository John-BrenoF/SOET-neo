from datetime import date

import pytest

from core.context import AppContext
from core.transfer import Transferencia


def test_exportar_importar_roundtrip(contexto, equipe, tmp_path):
    contexto.modelos.definir_dia("a", 0, [equipe["ana"]])
    contexto.escala.definir_modelo_semana(date(2026, 12, 14), "a")
    contexto.escala.definir_dia(date(2026, 12, 16), [equipe["rodrigo"]])
    contexto.regras.adicionar("cobertura_minima", "mínimo", {"grupo": "g", "minimo": 2})
    contexto.config.salvar({"data_inicio": "2026-12-20"})

    copiados = contexto.transfer.exportar()
    assert sorted(copiados) == [
        "config.json",
        "escala.json",
        "funcionarios.json",
        "modelos.json",
        "regras.json",
    ]
    assert sorted(contexto.transfer.disponiveis()) == sorted(copiados)

    destino = AppContext(tmp_path / "dados2", tmp_path / "data_configs_model")
    importados = destino.transfer.importar()
    assert len(importados) == 5
    assert len(destino.funcionarios.listar()) == len(equipe)
    assert destino.modelos.obter("a").dias[0] == [equipe["ana"]]
    assert destino.escala.modelo_da_semana(date(2026, 12, 14)) == "a"
    assert destino.escala.obter_dia(date(2026, 12, 16)) == {"trabalham": [equipe["rodrigo"]]}
    assert destino.regras.listar()[0].tipo == "cobertura_minima"
    assert destino.config.data_inicio() == date(2026, 12, 20)


def test_importar_pasta_vazia(contexto):
    assert contexto.transfer.importar() == []
    assert contexto.transfer.disponiveis() == {}


def test_importar_json_invalido(contexto, tmp_path):
    contexto.transfer.pasta.mkdir(parents=True, exist_ok=True)
    (contexto.transfer.pasta / "funcionarios.json").write_text("{}", encoding="utf-8")
    transferencia = Transferencia(contexto.diretorio_dados, contexto.transfer.pasta)
    transferencia.exportar()
    (contexto.transfer.pasta / "funcionarios.json").write_text("[{]", encoding="utf-8")
    with pytest.raises(ValueError):
        contexto.transfer.importar()


def test_exportar_sem_dados_locais(contexto):
    assert contexto.transfer.exportar() == []


def test_pasta_transferencia_nomeado(contexto):
    assert contexto.diretorio_transferencia.name == "data_configs_model"
