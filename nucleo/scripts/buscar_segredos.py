#!/usr/bin/env python3
"""Busca padrões comuns de segredos no código. Só biblioteca padrão; sem rede.

Imprime ``arquivo:linha: <nome do padrão>``. **Nunca imprime o valor encontrado.**
Arquivos: os do git (rastreados e novos não ignorados); fora de um repositório, a árvore toda.
Pula binários, arquivos acima de 1 MB e pastas de dependências ou de build.
Uma linha com ``ia-kit: ignorar-segredo`` fica fora (falso positivo conhecido).

Use: python3 buscar_segredos.py [raiz]
Saída: 0 = nada encontrado; 1 = possíveis segredos; 2 = erro de uso.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path

LIMITE_BYTES = 1_000_000
PASTAS_FORA = {".git", "node_modules", ".ia-kit-backup", ".venv", "venv", "dist", "build",
               "vendor", "__pycache__", ".mypy_cache", ".pytest_cache", ".tox", "coverage"}
IGNORAR = "ia-kit: ignorar-segredo"

# Os padrões são montados por partes para este arquivo não casar consigo mesmo.
PADROES: list[tuple[str, re.Pattern[str]]] = [
    ("chave de acesso AWS", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("token GitHub", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{36,}\b")),
    ("token GitLab", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("token Slack", re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}")),
    ("chave privada", re.compile("-----BEGIN " + r"(?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?"
                                 + "PRIVATE " + "KEY-----")),
    ("chave de API Google", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("chave Stripe", re.compile(r"\b[sr]k_" + r"live_[0-9A-Za-z]{20,}\b")),
    ("chave de API sk-", re.compile(r"\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}")),
    ("JWT", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}")),
    ("URL com senha", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s:/@$]+:[^\s:/@${}<>]{6,}@[^\s/]+")),
    ("atribuição de segredo", re.compile(
        r"(?i)\b(?:password|passwd|senha|secret|api[_-]?key|access[_-]?token|auth[_-]?token"
        r"|client[_-]?secret)\b[\"']?\s*[:=]\s*[\"'][^\"'\s$]{8,}[\"']")),
]


def arquivos(raiz: Path) -> list[Path]:
    r = subprocess.run(["git", "ls-files", "-z", "-co", "--exclude-standard"], cwd=raiz,
                       capture_output=True, check=False)
    if r.returncode == 0:
        nomes = [n for n in r.stdout.decode("utf-8", "replace").split("\0") if n]
        return [raiz / n for n in nomes if not (set(Path(n).parts) & PASTAS_FORA)]
    saida = []
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = [s for s in subpastas if s not in PASTAS_FORA]
        saida += [Path(pasta) / n for n in nomes]
    return saida


def texto(arq: Path) -> str | None:
    try:
        if not arq.is_file() or arq.stat().st_size > LIMITE_BYTES:
            return None
        dados = arq.read_bytes()
    except OSError:
        return None
    if b"\0" in dados[:8192]:
        return None
    return dados.decode("utf-8", "replace")


def buscar(raiz: Path) -> list[tuple[str, int, str]]:
    """Lista (arquivo relativo, linha, nome do padrão). Sem o valor."""
    achados = []
    for arq in sorted(arquivos(raiz)):
        conteudo = texto(arq)
        if conteudo is None:
            continue
        rel = arq.relative_to(raiz).as_posix()
        for n, linha in enumerate(conteudo.splitlines(), 1):
            if IGNORAR in linha:
                continue
            for nome, padrao in PADROES:
                if padrao.search(linha):
                    achados.append((rel, n, nome))
                    break
    return achados


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print(__doc__, file=sys.stderr)
        return 2
    raiz = Path(argv[0] if argv else ".").resolve()
    if not raiz.is_dir():
        print(f"✗ pasta não existe: {raiz}", file=sys.stderr)
        return 2
    achados = buscar(raiz)
    for rel, n, nome in achados:
        print(f"{rel}:{n}: {nome}")
    if not achados:
        print("Nenhum padrão de segredo encontrado.")
        return 0
    print(f"{len(achados)} possíveis segredos em {len({a[0] for a in achados})} arquivos. "
          f"Confira cada um; falso positivo: acrescente «{IGNORAR}» na linha.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
