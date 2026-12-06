#!/usr/bin/env python3
"""Hook dos gatilhos de skills do Kit de Engenharia IA. Só biblioteca padrão; sem rede.

Lê do stdin o JSON que o Claude Code manda ao hook e devolve um lembrete
(``hookSpecificOutput.additionalContext``) com linhas ``GATILHO: <skill> — <motivo>``:

- ``PostToolUse`` em Edit|Write|MultiEdit: casa o arquivo editado com o mapa
  ``gatilhos.json`` (na mesma pasta deste script). Cada entrada lembra uma vez por sessão.
  Uma entrada com ``"apenas_novo": true`` só casa arquivo ainda fora do git.
  O bloco ``branch`` lembra quando a branch atual casa o padrão e ainda não tem commits
  além da branch de integração (``BRANCH_INTEGRACAO`` do ``.ia-kit.conf``).
- ``PreToolUse`` em Bash com ``git commit``: lista as skills e os revisores dos arquivos
  em stage. Lembra em cada commit.

Cada lembrete vira uma linha em ``.claude/ia-kit-gatilhos.log`` (data, skill, caminho),
para medir o uso (``make uso-skills``).

Nunca bloqueia: qualquer erro sai com código 0 e sem imprimir nada.
Variáveis: ``CLAUDE_PROJECT_DIR`` (raiz do projeto), ``IA_KIT_GATILHOS_DIR`` (pasta do
controle de repetição por sessão; padrão: a pasta temporária do sistema).
"""

from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

PASTA = Path(__file__).resolve().parent
MAPA = PASTA / "gatilhos.json"
LOG_RELATIVO = Path(".claude") / "ia-kit-gatilhos.log"
FERRAMENTAS_EDICAO = {"Edit", "Write", "MultiEdit", "NotebookEdit"}
GIT_TIMEOUT_S = 2
_COMMIT = re.compile(
    r"(?:^|[\s;&|(])git(?:\s+-[cC]\s+\S+|\s+--?[\w-]+(?:=\S+)?)*\s+commit(?:\s|$)"
)
_cache: dict[str, re.Pattern[str]] = {}


def raiz_do_projeto() -> Path:
    """$CLAUDE_PROJECT_DIR quando existe; senão a pasta acima de .claude/hooks/ia-kit/."""
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env and Path(env).is_dir():
        return Path(env)
    return PASTA.parents[2]


def glob_para_regex(glob: str) -> re.Pattern[str]:
    """Glob com ``**`` → regex ancorada ao caminho inteiro."""
    if glob in _cache:
        return _cache[glob]
    partes: list[str] = []
    i, n = 0, len(glob)
    while i < n:
        if glob.startswith("**", i):
            i += 2
            if i < n and glob[i] == "/":
                partes.append("(?:.*/)?")
                i += 1
            else:
                partes.append(".*")
            continue
        c = glob[i]
        partes.append("[^/]*" if c == "*" else "[^/]" if c == "?" else re.escape(c))
        i += 1
    _cache[glob] = re.compile("".join(partes) + r"\Z")
    return _cache[glob]


def relativo(caminho: str, raiz: Path) -> str:
    """Caminho relativo à raiz, com ``/``; "" se fica fora do projeto."""
    if not caminho:
        return ""
    p = Path(caminho) if os.path.isabs(caminho) else raiz / caminho
    for base in {raiz, raiz.resolve()}:
        for cand in (Path(os.path.normpath(p)), p.resolve()):
            with contextlib.suppress(ValueError):
                rel = cand.relative_to(base).as_posix()
                if rel and not rel.startswith(".."):
                    return rel
    return ""


def git(raiz: Path, *args: str) -> tuple[int, str]:
    r = subprocess.run(
        ["git", *args], cwd=raiz, capture_output=True, text=True,
        timeout=GIT_TIMEOUT_S, check=False,
    )
    return r.returncode, r.stdout


def rastreado(raiz: Path, rel: str) -> bool:
    return git(raiz, "ls-files", "--error-unmatch", "--", rel)[0] == 0


def casar(rel: str, mapa: dict, novo: object) -> list[dict]:
    """Entradas cujo glob casa o caminho. ``novo``: bool, ou função chamada só se preciso."""
    saida = []
    for e in mapa.get("entradas", []):
        if not any(glob_para_regex(g).match(rel) for g in e.get("globs", [])):
            continue
        if e.get("apenas_novo") and not (novo() if callable(novo) else novo):
            continue
        saida.append(e)
    return saida


def branch_integracao(raiz: Path) -> str:
    conf = raiz / ".ia-kit.conf"
    with contextlib.suppress(OSError):
        for linha in conf.read_text(encoding="utf-8").splitlines():
            m = re.match(r"""\s*BRANCH_INTEGRACAO=["']?([^"'\s]*)""", linha)
            if m and m.group(1) and "{{" not in m.group(1):
                return m.group(1)
    return "main"


def branch_sem_commits(raiz: Path, regra: dict) -> bool:
    """A branch atual casa o padrão e não tem commits além da integração."""
    if not regra.get("padrao"):
        return False
    rc, atual = git(raiz, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0 or not re.search(regra["padrao"], atual.strip()):
        return False
    b = branch_integracao(raiz)
    for base in (f"origin/{b}", b):
        rc, n = git(raiz, "rev-list", "--count", f"{base}..HEAD")
        if rc == 0:
            return n.strip() == "0"
    return False


def _arquivo_sessao(session_id: str) -> Path | None:
    seguro = re.sub(r"[^A-Za-z0-9_.-]", "_", session_id or "")
    if not seguro.strip("."):
        return None
    pasta = Path(os.environ.get("IA_KIT_GATILHOS_DIR") or tempfile.gettempdir())
    return pasta / f"ia-kit-gatilhos-{seguro}.json"


def ja_lembrados(session_id: str) -> set[str]:
    arq = _arquivo_sessao(session_id)
    if arq is None:
        return set()
    try:
        return set(json.loads(arq.read_text()))
    except (OSError, ValueError, TypeError):
        return set()


def marcar(session_id: str, ids: set[str]) -> None:
    arq = _arquivo_sessao(session_id)
    if arq is None or not ids:
        return
    with contextlib.suppress(OSError):
        arq.write_text(json.dumps(sorted(ja_lembrados(session_id) | ids)))


def registrar(raiz: Path, linhas: list[tuple[str, str]]) -> None:
    """Uma linha por lembrete: data<TAB>skill<TAB>caminho."""
    if not linhas:
        return
    agora = datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    with contextlib.suppress(OSError):
        log = raiz / LOG_RELATIVO
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            for skill, caminho in linhas:
                f.write(f"{agora}\t{skill}\t{caminho}\n")


def _linhas(entrada: dict, sufixo: str) -> list[str]:
    motivo = entrada.get("motivo", entrada.get("id", ""))
    saida = [f"GATILHO: {s} — {motivo}{sufixo}" for s in entrada.get("skills", [])]
    if entrada.get("revisores"):
        saida.append(f"GATILHO: revisores — {', '.join(entrada['revisores'])}{sufixo}")
    return saida


def na_edicao(dados: dict, raiz: Path, mapa: dict) -> tuple[str, list[tuple[str, str]]]:
    entrada = dados.get("tool_input") or {}
    rel = relativo(entrada.get("file_path") or entrada.get("notebook_path") or "", raiz)
    if not rel:
        return "", []
    sessao = dados.get("session_id") or ""
    vistos = ja_lembrados(sessao)
    achadas = [e for e in casar(rel, mapa, lambda: not rastreado(raiz, rel))
               if e.get("id") not in vistos]
    regra = mapa.get("branch") or {}
    if regra and "branch" not in vistos and branch_sem_commits(raiz, regra):
        achadas.append({"id": "branch", **regra})
    marcar(sessao, {e.get("id", "") for e in achadas})
    textos, log = [], []
    for e in achadas:
        textos += _linhas(e, f" ({rel})")
        log += [(s, rel) for s in e.get("skills", [])]
    return "\n".join(textos), log


def no_commit(raiz: Path, mapa: dict) -> tuple[str, list[tuple[str, str]]]:
    rc, saida = git(raiz, "diff", "--cached", "--name-status")
    pares = [ln.split("\t") for ln in saida.splitlines() if "\t" in ln] if rc == 0 else []
    skills: dict[str, str] = {}
    revisores: list[str] = []
    for par in pares:
        estado, rel = par[0], par[-1]
        for e in casar(rel, mapa, estado.startswith("A")):
            for s in e.get("skills", []):
                skills.setdefault(s, e.get("motivo", e.get("id", "")))
            revisores += [r for r in e.get("revisores", []) if r not in revisores]
    textos = [f"GATILHO: {s} — antes do commit: {m}" for s, m in skills.items()]
    if revisores:
        textos.append(f"GATILHO: revisores — antes do commit: {', '.join(revisores)}")
    return "\n".join(textos), [(s, "git commit") for s in skills]


def processar(dados: dict) -> tuple[str, str]:
    """Devolve (evento, texto); texto "" quando não há nada a lembrar."""
    evento = dados.get("hook_event_name", "")
    ferramenta = dados.get("tool_name", "")
    raiz = raiz_do_projeto()
    texto, log = "", []
    if evento == "PostToolUse" and ferramenta in FERRAMENTAS_EDICAO:
        texto, log = na_edicao(dados, raiz, json.loads(MAPA.read_text(encoding="utf-8")))
    elif evento == "PreToolUse" and ferramenta == "Bash":
        comando = (dados.get("tool_input") or {}).get("command") or ""
        if _COMMIT.search(comando):
            texto, log = no_commit(raiz, json.loads(MAPA.read_text(encoding="utf-8")))
    registrar(raiz, log)
    return evento, texto


def main() -> int:
    # O hook nunca trava a ferramenta: qualquer erro sai 0, em silêncio.
    with contextlib.suppress(Exception):
        dados = json.loads(sys.stdin.read() or "{}")
        if isinstance(dados, dict):
            evento, texto = processar(dados)
            if texto:
                saida = {"hookSpecificOutput": {"hookEventName": evento,
                                                "additionalContext": texto}}
                sys.stdout.write(json.dumps(saida, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
