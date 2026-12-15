#!/usr/bin/env python3
"""Dupla Claude construtor / Codex revisor. Apenas biblioteca padrão."""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

PLUGIN_REF = "db52e28f4d9ded852ab3942cea316258ae4ef346"
PLUGIN_REPO = "openai/codex-plugin-cc"
PLUGIN = "codex@openai-codex"
PLUGIN_VERSION = "1.0.6"
# Plugins opcionais, fixados por commit. Trocar de versão: release com ≥ 2 semanas,
# ler hooks e scripts do plugin nesse commit e atualizar ref, versão e testes juntos.
PLUGINS = {
    "codex": {
        "marketplace": "openai-codex", "repo": PLUGIN_REPO, "ref": PLUGIN_REF,
        "id": PLUGIN, "versao": PLUGIN_VERSION, "alvo": "make instalar-plugin-codex",
        "depois": "Dentro do Claude, execute /reload-plugins e /codex:setup.",
        "rodape": "O kit não alterou logins nem ativou o review gate de Stop.",
        "conferir": "Confira /plugin e /codex:setup.",
    },
    "understand": {
        "marketplace": "understand-anything", "repo": "KnowifyLab/Understand-Anything",
        "ref": "b861852dda79273bd9d2e01c3160d42e2df510d2",
        "id": "understand-anything@understand-anything", "versao": "2.9.8",
        "alvo": "make instalar-plugin-understand",
        "depois": "Dentro do Claude, execute /reload-plugins. O /understand exige Node.js 22+ e pnpm 10+.",
        "rodape": "O kit não rodou /understand nem ligou o autoUpdate. Guia: docs/ia-kit/understand-anything.md.",
        "conferir": "Confira /plugin.",
    },
}
ROTULOS = {
    "autenticado": "autenticado",
    "nao_autenticado": "não autenticado",
    "ausente": "CLI ausente",
    "nao_confirmado": "não confirmado",
}


def consultar_login(nome: str, raiz: Path) -> str:
    cli = shutil.which(nome)
    if not cli:
        return "ausente"
    args = ["auth", "status"] if nome == "claude" else ["login", "status"]
    try:
        p = subprocess.run(
            [cli, *args], cwd=raiz, stdin=subprocess.DEVNULL, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=4, check=False,
        )
        if nome == "codex":
            return {0: "autenticado", 1: "nao_autenticado"}.get(p.returncode, "nao_confirmado")
        dados = json.loads(p.stdout)
        if not isinstance(dados, dict):
            return "nao_confirmado"
        if p.returncode == 0 and dados.get("loggedIn") is True:
            return "autenticado"
        if p.returncode in (0, 1) and dados.get("loggedIn") is False:
            return "nao_autenticado"
    except (OSError, ValueError, subprocess.TimeoutExpired):
        pass
    return "nao_confirmado"


def estado(raiz: Path) -> dict:
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futuros = {nome: pool.submit(consultar_login, nome, raiz) for nome in ("claude", "codex")}
        logins = {nome: futuro.result() for nome, futuro in futuros.items()}
    dupla = all(v == "autenticado" for v in logins.values())
    return {"logins": logins, "dupla_ativa": dupla,
            "construtor": "Claude" if dupla else None,
            "revisor": "Codex/GPT" if dupla else None}


def mostrar_status(raiz: Path, como_json: bool = False, hook: bool = False) -> int:
    dados = estado(raiz)
    texto = " · ".join(f"{n}: {ROTULOS[v]}" for n, v in dados["logins"].items())
    if dados["dupla_ativa"]:
        texto += ("\nDUPLA IA: Claude implementa e corrige; Codex/GPT revisa somente em leitura. "
                  "Antes de entregar, execute make revisao-ia e trate os achados; "
                  "não substitua a revisão por autorrevisão.")
    else:
        texto += ("\nDupla indisponível: informe a limitação e a revisão independente pendente. "
                  "Não afirme que os dois participaram.")
    texto += "\nLogin local não comprova cota, rede ou modelo. Guia: docs/ia-kit/claude-codex.md."
    if hook:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "SessionStart", "additionalContext": texto,
        }}, ensure_ascii=False))
    elif como_json:
        print(json.dumps(dados, ensure_ascii=False))
    else:
        print(texto)
    return 0


def git(raiz: Path, *args: str) -> str:
    try:
        p = subprocess.run(
            ["git", "-C", str(raiz), *args], stdin=subprocess.DEVNULL, capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=10, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as e:
        raise ValueError("Não foi possível consultar o Git deste projeto.") from e
    if p.returncode:
        raise ValueError("Git não confirmou o repositório, HEAD ou a base informada.")
    return p.stdout.strip()


def _ler_conf(raiz: Path, chave: str) -> str:
    """Lê `CHAVE="v"`, `CHAVE='v'` ou `CHAVE=v` do .ia-kit.conf, sem o executar."""
    conf = raiz / ".ia-kit.conf"
    if not conf.is_file():
        return ""
    padrao = re.compile(
        r"\s*" + re.escape(chave) + r"""\s*=\s*(?:"([^"\n]*)"|'([^'\n]*)'|([^\s#"']*))\s*(?:#.*)?"""
    )
    for linha in conf.read_text(encoding="utf-8").splitlines():
        m = padrao.fullmatch(linha)
        if m:
            return next((g for g in m.groups() if g is not None), "").strip()
    return ""


def _verificar(raiz: Path, nome: str) -> str:
    if nome.startswith("-") or "\x00" in nome:
        raise ValueError("Base inválida. Informe uma referência Git.")
    return git(raiz, "rev-parse", "--verify", "--end-of-options", nome + "^{commit}")


def resolver_base(raiz: Path, explicita: str | None) -> tuple[str, str]:
    """Mesma ordem da Camada 2 (testar_alterados.sh), sem executar o BASE_CMD.

    BASE explícita > origin/BRANCH_INTEGRACAO > BRANCH_INTEGRACAO > origin/main > main.
    A base remota vem antes da local: commits locais ainda sem push entram na revisão.
    """
    nome = (explicita or "").strip()
    if nome:
        return nome, _verificar(raiz, nome)
    if _ler_conf(raiz, "BASE_CMD"):
        print(
            "Aviso: BASE_CMD não é executado pela revisão. Para a mesma base da Camada 2, "
            "use make revisao-ia BASE=<sha>.",
            file=sys.stderr,
        )
    ramo = _ler_conf(raiz, "BRANCH_INTEGRACAO")
    # Ramo configurado e ausente é erro, nunca um desvio calado para main.
    candidatas = [f"origin/{ramo}", ramo] if ramo else ["origin/main", "main"]
    for candidata in candidatas:
        if candidata.startswith("-") or "\x00" in candidata:
            raise ValueError("Base inválida. Informe uma referência Git.")
        try:
            return candidata, _verificar(raiz, candidata)
        except ValueError:
            continue
    if ramo:
        raise ValueError(f"A base «{ramo}» de BRANCH_INTEGRACAO não existe (nem origin/{ramo}).")
    raise ValueError("Nenhuma base encontrada. Informe --base ou BRANCH_INTEGRACAO em .ia-kit.conf.")


def revisar(raiz: Path, base: str | None) -> int:
    if consultar_login("codex", raiz) != "autenticado":
        print("Revisão pendente: Codex ausente ou login não confirmado. Rode make ia-status.", file=sys.stderr)
        return 1
    try:
        topo = Path(git(raiz, "rev-parse", "--show-toplevel")).resolve()
        nome, sha = resolver_base(topo, base)
        head = git(topo, "rev-parse", "--verify", "HEAD")
        commits = int(git(topo, "rev-list", "--count", sha + ".." + head))
        sujo = bool(git(topo, "status", "--porcelain", "--untracked-files=normal"))
    except (OSError, ValueError) as e:
        print(f"Revisão pendente: {e}", file=sys.stderr)
        return 1
    alvos = []
    if commits:
        alvos.append(["--base", sha])
    if sujo:
        alvos.append(["--uncommitted"])
    if not alvos:
        print("Nenhuma alteração desde a base; nenhuma revisão foi executada.")
        return 0
    cli = shutil.which("codex")
    if not cli:
        print("Revisão pendente: o executável Codex deixou de estar disponível.", file=sys.stderr)
        return 1
    print(f"Revisão em leitura: base {nome} ({sha[:12]}), HEAD {head[:12]}.", flush=True)
    print("Provedor: openai; modelo e endpoint seguem a configuração local do Codex.", flush=True)
    for alvo in alvos:
        descricao = "commits desde a base" if alvo[0] == "--base" else "alterações locais, incluindo arquivos novos"
        print(f"Codex/GPT: revisando {descricao}.", flush=True)
        try:
            p = subprocess.run(
                [cli, "-c", 'model_provider="openai"', "--sandbox", "read-only",
                 "--ask-for-approval", "never", "review", *alvo],
                cwd=topo, stdin=subprocess.DEVNULL, timeout=900, check=False,
            )
        except (OSError, subprocess.TimeoutExpired):
            print("Revisão pendente: Codex não concluiu. Não haverá repetição automática.", file=sys.stderr)
            return 1
        if p.returncode:
            print(f"Revisão pendente: Codex terminou com código {p.returncode}.", file=sys.stderr)
            return 1
    print("Revisão concluída; isso não significa aprovação. Analise e trate os achados antes de entregar.")
    return 0


def listar_cli(cli: str, raiz: Path, args: list[str]) -> list:
    p = subprocess.run(
        [cli, *args, "--json"], cwd=raiz, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=20, check=False,
    )
    if p.returncode:
        raise ValueError("Não foi possível consultar os plugins. Confira a versão do Claude Code.")
    try:
        dados = json.loads(p.stdout)
    except ValueError:
        raise ValueError("Claude não retornou o JSON esperado. Atualize o CLI e tente novamente.") from None
    if not isinstance(dados, list):
        raise ValueError("Formato de plugins não reconhecido. Confira a versão do Claude Code.")
    return dados


def instalar_plugin(raiz: Path, nome: str = "codex") -> int:
    spec = PLUGINS[nome]
    cli = shutil.which("claude")
    if not cli:
        print(f"Claude Code não encontrado. Instale o CLI; depois rode {spec['alvo']}.", file=sys.stderr)
        return 1
    try:
        topo = Path(git(raiz, "rev-parse", "--show-toplevel")).resolve()
        arq = topo / ".claude/settings.json"
        dados = json.loads(arq.read_text(encoding="utf-8")) if arq.is_file() else {}
        if not isinstance(dados, dict):
            raise ValueError("settings.json deve ser um objeto JSON.")
        mercados = dados.get("extraKnownMarketplaces", {})
        if not isinstance(mercados, dict):
            raise ValueError("extraKnownMarketplaces inválido; confira a configuração existente.")
        atual = mercados.get(spec["marketplace"])
        fonte = {"source": "github", "repo": spec["repo"], "ref": spec["ref"]}
        if atual is not None and (not isinstance(atual, dict) or atual.get("source") != fonte):
            raise ValueError(f"Marketplace {spec['marketplace']} já usa outra origem ou versão; concilie antes de instalar.")
        comandos = []
        if atual is None:
            comandos.append(["plugin", "marketplace", "add",
                             spec["repo"] + "#" + spec["ref"], "--scope", "project"])
        comandos.append(["plugin", "install", spec["id"], "--scope", "project"])
        for args in comandos:
            if args[:2] == ["plugin", "install"]:
                fontes = listar_cli(cli, topo, ["plugin", "marketplace", "list"])
                if not any(isinstance(f, dict) and f.get("name") == spec["marketplace"]
                           and f.get("source") == "github" and f.get("repo") == spec["repo"]
                           and f.get("ref") == spec["ref"] for f in fontes):
                    raise ValueError("Marketplace efetivo não confirmou a origem e o commit fixado; concilie a configuração.")
            p = subprocess.run(
                [cli, *args], cwd=topo, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=120, check=False,
            )
            if p.returncode:
                raise ValueError(f"Instalação pelo Claude falhou (código {p.returncode}); confira o CLI e a conexão.")
        instalados = listar_cli(cli, topo, ["plugin", "list"])
        if not any(isinstance(p, dict) and p.get("id") == spec["id"] and p.get("scope") == "project"
                   and p.get("enabled") is True and p.get("version") == spec["versao"]
                   and not p.get("errors") and isinstance(p.get("projectPath"), str)
                   and Path(p["projectPath"]).resolve() == topo for p in instalados):
            raise ValueError(f"A instalação não confirmou o plugin {spec['versao']} ativo neste projeto. {spec['conferir']}")
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        # Não repassar stdout/stderr do CLI: podem incluir dados da conta.
        mensagem = str(e) if isinstance(e, ValueError) else "Não foi possível concluir a instalação pelo Claude."
        print(f"Plugin pendente: {mensagem}", file=sys.stderr)
        return 1
    print(f"Plugin {spec['versao']} confirmado no projeto. {spec['depois']}")
    print(spec["rodape"])
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="acao", required=True)
    status = sub.add_parser("status", help="Diagnóstico sem identidades ou credenciais.")
    modo = status.add_mutually_exclusive_group()
    modo.add_argument("--json", action="store_true")
    modo.add_argument("--hook", action="store_true")
    review = sub.add_parser("revisar", help="Revisar commits e alterações locais em leitura.")
    review.add_argument("--base")
    plug = sub.add_parser("instalar-plugin", help="Instalação opcional no escopo do projeto.")
    plug.add_argument("--plugin", choices=sorted(PLUGINS), default="codex")
    args = parser.parse_args(argv)
    raiz = args.raiz.resolve()
    if not raiz.is_dir():
        print("A pasta do projeto não existe.", file=sys.stderr)
        return 2
    if args.acao == "status":
        return mostrar_status(raiz, args.json, args.hook)
    if args.acao == "revisar":
        return revisar(raiz, args.base)
    return instalar_plugin(raiz, args.plugin)


if __name__ == "__main__":
    raise SystemExit(main())
