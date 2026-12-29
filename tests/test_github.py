from core.github_updates import (
    REPO_PADRAO,
    AtualizacoesStore,
    buscar_atualizacoes,
    formatar_data,
)

ITENS = [
    {
        "id": "release-1",
        "tipo": "Lançamento",
        "titulo": "Nova versão v1.0.0",
        "url": "https://github.com/x/y/releases/tag/v1.0.0",
        "data": "2026-12-29T18:00:51Z",
    },
    {
        "id": "run-2",
        "tipo": "Deploy",
        "titulo": "build-windows #1 · success",
        "url": "https://github.com/x/y/actions/runs/2",
        "data": "2026-12-29T17:58:52Z",
    },
]


def test_store_adiciona_somente_novos(tmp_path):
    store = AtualizacoesStore(tmp_path / "github.json")
    assert store.listar() == []
    novos = store.adicionar_novos(ITENS)
    assert len(novos) == 2
    assert [item["id"] for item in store.listar()] == ["release-1", "run-2"]
    assert store.adicionar_novos(ITENS) == []
    assert len(store.listar()) == 2
    extra = dict(ITENS[0], id="release-9")
    assert store.adicionar_novos([extra]) == [extra]
    assert store.listar()[0]["id"] == "release-9"


def test_store_limpar(tmp_path):
    store = AtualizacoesStore(tmp_path / "github.json")
    store.adicionar_novos(ITENS)
    store.limpar()
    assert store.listar() == []
    assert len(store.adicionar_novos(ITENS)) == 2


def test_store_arquivo_invalido(tmp_path):
    caminho = tmp_path / "github.json"
    caminho.write_text("{}", encoding="utf-8")
    store = AtualizacoesStore(caminho)
    assert store.listar() == []
    assert len(store.adicionar_novos(ITENS)) == 2


def test_buscar_atualizacoes_monta_itens(monkeypatch):
    chamadas = []

    def falso(url):
        chamadas.append(url)
        if "releases" in url:
            return [
                {
                    "id": 10,
                    "tag_name": "v2.0.0",
                    "html_url": "https://github.com/a/b/releases/tag/v2.0.0",
                    "published_at": "2026-12-29T18:00:51Z",
                }
            ]
        return {
            "workflow_runs": [
                {
                    "id": 20,
                    "name": "build-windows",
                    "run_number": 3,
                    "status": "completed",
                    "conclusion": "success",
                    "html_url": "https://github.com/a/b/actions/runs/20",
                    "updated_at": "2026-12-29T18:00:51Z",
                },
                {
                    "id": 21,
                    "name": "build-windows",
                    "run_number": 4,
                    "status": "in_progress",
                    "html_url": "https://github.com/a/b/actions/runs/21",
                    "created_at": "2026-12-29T18:00:51Z",
                },
            ]
        }

    monkeypatch.setattr("core.github_updates._buscar", falso)
    itens = buscar_atualizacoes()
    assert len(chamadas) == 2
    assert REPO_PADRAO in chamadas[0]
    assert itens[0]["id"] == "release-10"
    assert itens[0]["tipo"] == "Lançamento"
    assert itens[0]["titulo"] == "Nova versão v2.0.0"
    assert itens[1]["id"] == "run-20"
    assert itens[1]["titulo"] == "build-windows #3 · success"
    assert itens[2]["titulo"].endswith("em andamento")
    assert itens[1]["url"].endswith("/20")


def test_buscar_atualizacoes_vazio(monkeypatch):
    monkeypatch.setattr("core.github_updates._buscar", lambda url: [])
    assert buscar_atualizacoes() == []


def test_formatar_data():
    assert formatar_data("2026-12-29T18:00:51Z").startswith("29/12/2026")
    assert formatar_data("invalido") == ""
    assert formatar_data("") == ""
