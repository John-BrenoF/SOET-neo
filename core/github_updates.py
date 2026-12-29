import json
import urllib.request
from datetime import datetime
from pathlib import Path

from core.json_file import ler_json, salvar_json

REPO_PADRAO = "John-BrenoF/SOET-neo"
TIMEOUT_SEGUNDOS = 8
LIMITE_ITENS = 5


def _buscar(url):
    requisicao = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "SOET",
        },
    )
    with urllib.request.urlopen(requisicao, timeout=TIMEOUT_SEGUNDOS) as resposta:
        return json.loads(resposta.read().decode("utf-8"))


def buscar_atualizacoes(repo=REPO_PADRAO):
    releases = _buscar(
        f"https://api.github.com/repos/{repo}/releases?per_page={LIMITE_ITENS}"
    )
    runs = _buscar(
        f"https://api.github.com/repos/{repo}/actions/runs?per_page={LIMITE_ITENS}"
    )
    itens = []
    for release in releases or []:
        tag = release.get("tag_name") or release.get("name") or ""
        itens.append(
            {
                "id": f"release-{release.get('id')}",
                "tipo": "Lançamento",
                "titulo": f"Nova versão {tag}",
                "url": release.get("html_url")
                or f"https://github.com/{repo}/releases",
                "data": release.get("published_at") or release.get("created_at") or "",
            }
        )
    for run in (runs or {}).get("workflow_runs", []):
        nome = run.get("name") or "workflow"
        numero = run.get("run_number") or 0
        if run.get("status") == "completed":
            situacao = run.get("conclusion") or "concluído"
        else:
            situacao = "em andamento"
        itens.append(
            {
                "id": f"run-{run.get('id')}",
                "tipo": "Deploy",
                "titulo": f"{nome} #{numero} · {situacao}",
                "url": run.get("html_url")
                or f"https://github.com/{repo}/actions",
                "data": run.get("updated_at") or run.get("created_at") or "",
            }
        )
    return itens


def formatar_data(iso):
    try:
        momento = datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return ""
    return momento.astimezone().strftime("%d/%m/%Y %H:%M")


class AtualizacoesStore:
    def __init__(self, caminho):
        self.caminho = Path(caminho)

    def listar(self):
        dados = ler_json(self.caminho, [])
        if not isinstance(dados, list):
            return []
        return [item for item in dados if isinstance(item, dict)]

    def adicionar_novos(self, itens):
        atuais = self.listar()
        conhecidos = {str(item.get("id")) for item in atuais}
        novos = [
            item for item in itens if str(item.get("id")) not in conhecidos
        ]
        if novos:
            salvar_json(self.caminho, novos + atuais)
        return novos

    def limpar(self):
        salvar_json(self.caminho, [])
