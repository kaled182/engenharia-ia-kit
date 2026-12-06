#!/usr/bin/env python3
"""Conta os lembretes de cada skill no log dos gatilhos. Só biblioteca padrão.

Lê ``.claude/ia-kit-gatilhos.log`` (linhas ``data<TAB>skill<TAB>caminho``, gravadas pelo
hook ``.claude/hooks/ia-kit/gatilho_skills.py``) e lista as skills de ``.claude/skills/``
que nunca foram lembradas.

Use: python3 uso_skills.py [--raiz R] [--log ARQUIVO]
"""

from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

LOG = Path(".claude") / "ia-kit-gatilhos.log"


def contar(log: Path) -> tuple[Counter[str], str, str]:
    """(contagem por skill, primeira data, última data)."""
    contagem: Counter[str] = Counter()
    datas: list[str] = []
    for linha in log.read_text(encoding="utf-8", errors="replace").splitlines():
        partes = linha.split("\t")
        if len(partes) >= 2 and partes[1].strip():
            contagem[partes[1].strip()] += 1
            datas.append(partes[0])
    return contagem, (min(datas) if datas else ""), (max(datas) if datas else "")


def skills_instaladas(raiz: Path) -> list[str]:
    pasta = raiz / ".claude" / "skills"
    if not pasta.is_dir():
        return []
    return sorted(p.parent.name for p in pasta.glob("*/SKILL.md"))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Uso das skills pelos gatilhos.")
    ap.add_argument("--raiz", default=".")
    ap.add_argument("--log", default="")
    a = ap.parse_args(argv)
    raiz = Path(a.raiz).resolve()
    log = Path(a.log) if a.log else raiz / LOG
    contagem: Counter[str] = Counter()
    if log.is_file():
        contagem, primeira, ultima = contar(log)
        print(f"Lembretes por skill ({log.name}, de {primeira or '—'} a {ultima or '—'}):")
        for skill, n in contagem.most_common():
            print(f"  {n:6d}  {skill}")
        if not contagem:
            print("  (log vazio)")
    else:
        print(f"Sem registro de gatilhos ainda: {log} não existe.")
    nunca = [s for s in skills_instaladas(raiz) if s not in contagem]
    print("Nunca lembradas: " + (", ".join(nunca) if nunca else "nenhuma"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
