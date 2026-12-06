#!/usr/bin/env python3
"""Roda os scanners de segurança disponíveis e prepara o relatório mensal. Só biblioteca padrão.

- Scanners da stack: ``AUDIT_CMDS`` do ``.ia-kit.conf``, entradas ``pasta:comando``
  separadas por ``;`` (ex.: ``backend:pip-audit;frontend:npm audit --omit=dev``).
  Pasta ausente, ferramenta não instalada ou projeto sem manifesto (``package.json``,
  ``Gemfile``) → «pulado», com o motivo.
- Segredos: ``gitleaks`` (com ``--redact``) se instalado; senão ``buscar_segredos.py``.
  Nenhum dos dois imprime o valor do segredo.
- Relatório: ``docs/auditorias/AAAA-MM-seguranca.md``, a partir do modelo da skill
  ``auditoria-seguranca-mensal``. Se já existe, troca só o bloco dos scanners.

Use: python3 auditoria_seguranca.py [--raiz R] [--conf C] [--mes AAAA-MM] [--dry]
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from datetime import date, datetime
from pathlib import Path

INICIO = "<!-- ia-kit:scanners:inicio -->"
FIM = "<!-- ia-kit:scanners:fim -->"
MODELO = Path(".claude/skills/auditoria-seguranca-mensal/references/relatorio.md")
MODELO_MINIMO = (
    "# Auditoria de segurança — @@MES@@\n\n> Gerado em @@DATA@@.\n\n"
    f"## Scanners\n\n{INICIO}\n{FIM}\n"
)
MANIFESTOS = {"npm": "package.json", "npx": "package.json", "pnpm": "package.json",
              "yarn": "package.json", "bundle": "Gemfile"}
TIMEOUT_S = 900
LINHAS_TRECHO = 30


def ler_conf(caminho: Path) -> dict[str, str]:
    """CHAVE="valor" ou CHAVE='valor'; comentários e linhas vazias ignorados."""
    conf: dict[str, str] = {}
    if not caminho.is_file():
        return conf
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        m = re.match(r"""\s*([A-Z_][A-Z0-9_]*)=(?:"(.*)"|'(.*)'|(.*))\s*$""", linha)
        if m and not linha.lstrip().startswith("#"):
            conf[m.group(1)] = next(g for g in m.groups()[1:] if g is not None)
    return conf


def passos(raiz: Path, conf: dict[str, str]) -> list[dict]:
    """Lista os passos: nome, pasta, comando (lista) ou motivo do pulo."""
    saida = []
    for item in (conf.get("AUDIT_CMDS") or "").split(";"):
        item = item.strip()
        if not item:
            continue
        m = re.match(r"([^\s:]+):(.*)$", item)
        pasta, cmd = (m.group(1), m.group(2).strip()) if m else (".", item)
        palavras = cmd.split()
        if not palavras:
            continue
        p = {"nome": palavras[0] if palavras[0] not in ("npm", "bundle") else " ".join(palavras[:2]),
             "pasta": pasta, "cmd": palavras}
        manifesto = MANIFESTOS.get(palavras[0])
        if not (raiz / pasta).is_dir():
            p["pulado"] = f"a pasta {pasta} não existe"
        elif shutil.which(palavras[0]) is None:
            p["pulado"] = f"{palavras[0]} não instalado"
        elif manifesto and not (raiz / pasta / manifesto).is_file():
            p["pulado"] = f"sem {manifesto} em {pasta}"
        saida.append(p)
    if shutil.which("gitleaks"):
        saida.append({"nome": "gitleaks", "pasta": ".",
                      "cmd": ["gitleaks", "detect", "--no-git", "--redact", "-v", "--source", "."]})
    else:
        busca = Path(__file__).resolve().parent / "buscar_segredos.py"
        saida.append({"nome": "buscar_segredos (gitleaks não instalado)", "pasta": ".",
                      "cmd": [sys.executable, str(busca), "."]})
    return saida


def rodar(raiz: Path, p: dict) -> None:
    try:
        r = subprocess.run(p["cmd"], cwd=raiz / p["pasta"], capture_output=True, text=True,
                           timeout=TIMEOUT_S, check=False)
        p["rc"], p["saida"] = r.returncode, (r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        p["rc"], p["saida"] = -1, f"tempo esgotado ({TIMEOUT_S} s)"
    except OSError as e:
        p["rc"], p["saida"] = -1, f"não rodou: {e}"


def bloco(ps: list[dict], mes: str) -> str:
    linhas = [INICIO, f"Rodado em {datetime.now():%Y-%m-%d %H:%M} (mês {mes}).", "",
              "| Scanner | Pasta | Resultado |", "|---|---|---|"]
    for p in ps:
        if "pulado" in p:
            res = f"pulado: {p['pulado']}"
        elif p.get("rc") == 0:
            res = "ok, sem achados"
        else:
            res = f"achados ou erro (rc={p.get('rc')}): leia o trecho"
        linhas.append(f"| `{p['nome']}` | `{p['pasta']}` | {res} |")
    for p in ps:
        if "pulado" in p or p.get("rc") == 0:
            continue
        trecho = [ln[:200] for ln in p.get("saida", "").splitlines()[-LINHAS_TRECHO:]]
        linhas += ["", f"### `{p['nome']}` (últimas {LINHAS_TRECHO} linhas)", "", "```text",
                   *trecho, "```"]
    linhas.append(FIM)
    return "\n".join(linhas)


def escrever(raiz: Path, arq: Path, mes: str, conteudo_bloco: str) -> None:
    if arq.is_file():
        texto = arq.read_text(encoding="utf-8")
    else:
        modelo = raiz / MODELO
        texto = modelo.read_text(encoding="utf-8") if modelo.is_file() else MODELO_MINIMO
        texto = texto.replace("@@MES@@", mes).replace("@@DATA@@", date.today().isoformat())
    if INICIO in texto and FIM in texto:
        antes, resto = texto.split(INICIO, 1)
        depois = resto.split(FIM, 1)[1]
        texto = antes + conteudo_bloco + depois
    else:
        texto = texto.rstrip("\n") + "\n\n## Scanners\n\n" + conteudo_bloco + "\n"
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_text(texto, encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Auditoria de segurança mensal (scanners).")
    ap.add_argument("--raiz", default=".")
    ap.add_argument("--conf", default="")
    ap.add_argument("--mes", default="")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args(argv)
    raiz = Path(a.raiz).resolve()
    mes = a.mes or date.today().strftime("%Y-%m")
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", mes):
        print(f"✗ MES inválido: {mes} (use AAAA-MM).", file=sys.stderr)
        return 2
    conf = ler_conf(Path(a.conf) if a.conf else raiz / ".ia-kit.conf")
    arq = raiz / "docs" / "auditorias" / f"{mes}-seguranca.md"
    rel = arq.relative_to(raiz).as_posix()
    ps = passos(raiz, conf)
    print(f"Auditoria de segurança {mes}")
    for p in ps:
        if "pulado" in p:
            print(f"  pulado: {p['nome']} — {p['pulado']}")
        elif a.dry:
            print(f"  rodaria: {' '.join(p['cmd'])}  (em {p['pasta']})")
        else:
            print(f"  rodando: {' '.join(p['cmd'])}  (em {p['pasta']})", flush=True)
            rodar(raiz, p)
            print(f"    rc={p['rc']}")
    if a.dry:
        print(f"Relatório: {rel} ({'atualizar' if arq.is_file() else 'criar'})")
        print("(DRY=1: nada foi escrito)")
        return 0
    escrever(raiz, arq, mes, bloco(ps, mes))
    print(f"Relatório: {rel}")
    print("Próximo passo: preencha as seções com a skill auditoria-seguranca-mensal.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
