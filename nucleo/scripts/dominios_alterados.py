#!/usr/bin/env python3
"""Camada 2 do Kit de Engenharia IA: os testes dos DOMÍNIOS tocados.

Só biblioteca padrão. Lê as regras do ``.ia-kit.conf`` (formato CHAVE="valor").

- ``back``: para cada arquivo alterado em ``APP_ROOT/<dominio>/...`` (e para cada teste
  alterado em ``TEST_ROOT/<dominio>/...``) devolve a pasta de testes do domínio:
  ``TEST_ROOT/<dominio>[/TEST_SUBDIR]``. O domínio são os ``DOMINIO_NIVEL`` primeiros níveis.
  Um domínio listado em ``SUBDOMINIOS`` desce mais um nível; um arquivo solto nele escolhe
  só os testes soltos da pasta. Domínios em ``DOMINIOS_IGNORADOS`` não escolhem pasta.
  Um domínio com mais de ``LIMITE_DOMINIO`` arquivos de teste não entra inteiro: sai a linha
  ``#grande <dominio> <n>`` e, a seguir, só os testes espelho dos módulos alterados
  (``TEST_PADRAO``) e os testes alterados desse domínio.
  Imprime caminhos relativos a ``BACK_CWD``.
- ``front``: as pastas de domínio de ``FRONT_ROOT`` tocadas que têm specs
  (``FRONT_SPEC_GLOB``). Um domínio em ``FRONT_SUBDOMINIOS`` desce mais um nível.
  Imprime caminhos relativos a ``FRONT_CWD``.

Base: ``--base`` > variável ``BASE`` > ``origin/<BRANCH_INTEGRACAO>`` > ``<BRANCH_INTEGRACAO>``.

Use: python3 dominios_alterados.py back|front [--raiz R] [--base B] [--conf C] [--limite N]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

PADROES: dict[str, str] = {
    "BRANCH_INTEGRACAO": "main",
    "APP_ROOT": "",
    "TEST_ROOT": "",
    "TEST_SUBDIR": "",
    "SRC_EXT": "",
    "TEST_GLOB": "test_*.py",
    "TEST_PADRAO": "test_{mod}*.py",
    "DOMINIO_NIVEL": "1",
    "SUBDOMINIOS": "",
    "DOMINIOS_IGNORADOS": "",
    "LIMITE_DOMINIO": "150",
    "BACK_CWD": ".",
    "FRONT_ROOT": "",
    "FRONT_SUBDOMINIOS": "",
    "FRONT_SPEC_GLOB": "**/*.spec.ts",
    "FRONT_CWD": ".",
}


def ler_conf(caminho: Path | None) -> dict[str, str]:
    """Lê CHAVE="valor" (aspas simples ou duplas). Ignora comentários e linhas vazias."""
    conf = dict(PADROES)
    if caminho is None or not caminho.is_file():
        return conf
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        conf[chave.strip()] = valor
    return conf


def _lista(valor: str) -> set[str]:
    return {v.strip() for v in valor.split(",") if v.strip()}


def _sem_barra(valor: str) -> str:
    valor = valor.strip().strip("/")
    return "" if valor in ("", ".") else valor


@dataclass
class Regras:
    app_root: str
    test_root: str
    test_subdir: str
    src_ext: str
    test_glob: str
    test_padrao: str
    nivel: int
    subdominios: set[str] = field(default_factory=set)
    ignorados: set[str] = field(default_factory=set)
    limite: int = 150
    back_cwd: str = ""
    front_root: str = ""
    front_subdominios: set[str] = field(default_factory=set)
    front_spec_glob: str = "**/*.spec.ts"
    front_cwd: str = ""

    @classmethod
    def de_conf(cls, conf: dict[str, str]) -> Regras:
        return cls(
            app_root=_sem_barra(conf["APP_ROOT"]),
            test_root=_sem_barra(conf["TEST_ROOT"]),
            test_subdir=_sem_barra(conf["TEST_SUBDIR"]),
            src_ext=conf["SRC_EXT"].lstrip("."),
            test_glob=conf["TEST_GLOB"] or "test_*.py",
            test_padrao=conf["TEST_PADRAO"] or "test_{mod}*.py",
            nivel=max(1, int(conf["DOMINIO_NIVEL"] or "1")),
            subdominios=_lista(conf["SUBDOMINIOS"]),
            ignorados=_lista(conf["DOMINIOS_IGNORADOS"]),
            limite=int(conf["LIMITE_DOMINIO"] or "150"),
            back_cwd=_sem_barra(conf["BACK_CWD"]),
            front_root=_sem_barra(conf["FRONT_ROOT"]),
            front_subdominios=_lista(conf["FRONT_SUBDOMINIOS"]),
            front_spec_glob=conf["FRONT_SPEC_GLOB"] or "**/*.spec.ts",
            front_cwd=_sem_barra(conf["FRONT_CWD"]),
        )


def alterados(raiz: Path, base: str) -> list[str]:
    """Os arquivos alterados face a ``base`` mais os novos não ignorados."""

    def git(*args: str) -> list[str]:
        return subprocess.run(
            ["git", "-C", str(raiz), *args], check=True, capture_output=True, text=True
        ).stdout.split()

    return sorted(set(git("diff", "--name-only", base)) | set(git("ls-files", "--others", "--exclude-standard")))


def _partes(caminho: str, raiz: str) -> list[str] | None:
    if not raiz:
        return caminho.split("/")
    if caminho.startswith(raiz + "/"):
        return caminho[len(raiz) + 1 :].split("/")
    return None


def dominio_back(caminho: str, r: Regras) -> str | None:
    """``APP_ROOT/cobranca/x.py`` → ``cobranca``. Num subdomínio ``s``: ``s/sub`` ou
    ``s/.`` (arquivo solto). Fora de um domínio ou ignorado → ``None``."""
    for raiz in (r.app_root, r.test_root):
        partes = _partes(caminho, raiz)
        if partes is not None:
            break
    else:
        return None
    if len(partes) <= r.nivel:
        return None
    dominio = partes[: r.nivel]
    topo = "/".join(dominio)
    if partes[0] in r.ignorados or topo in r.ignorados or any(p.startswith(("_", ".")) for p in dominio):
        return None
    if topo in r.subdominios:
        resto = partes[r.nivel :]
        if r.test_subdir and resto and resto[0] == r.test_subdir:
            resto = resto[1:]
        return f"{topo}/." if len(resto) <= 1 else f"{topo}/{resto[0]}"
    return topo


def _pasta_testes(raiz: Path, r: Regras, dominio: str) -> Path:
    base = raiz / r.test_root if r.test_root else raiz
    pasta = base / dominio.removesuffix("/.")
    return pasta / r.test_subdir if r.test_subdir else pasta


def testes_do_dominio(raiz: Path, r: Regras, dominio: str) -> list[Path]:
    pasta = _pasta_testes(raiz, r, dominio)
    if not pasta.is_dir():
        return []
    achados = pasta.glob(r.test_glob) if dominio.endswith("/.") else pasta.rglob(r.test_glob)
    return sorted(p for p in achados if p.is_file())


def _rel(raiz: Path, cwd: str, p: Path) -> str:
    return str(p.relative_to(raiz / cwd if cwd else raiz))


def _espelho(raiz: Path, r: Regras, dominio: str, arquivos: list[str]) -> list[Path]:
    """Os testes ``TEST_PADRAO`` dos módulos alterados do domínio e os testes alterados dele."""
    pasta = _pasta_testes(raiz, r, dominio)
    saida: set[Path] = set()
    for a in arquivos:
        if dominio_back(a, r) != dominio:
            continue
        p = raiz / a
        if p.match(r.test_glob) and p.is_file():
            saida.add(p)
        elif not r.src_ext or a.endswith("." + r.src_ext):
            mod = Path(a).stem
            if mod != "__init__" and pasta.is_dir():
                saida.update(t for t in pasta.rglob(r.test_padrao.replace("{mod}", mod)) if t.is_file())
    return sorted(saida)


def selecao_back(raiz: Path, arquivos: list[str], r: Regras) -> list[str]:
    linhas: list[str] = []
    for dominio in sorted({d for a in arquivos if (d := dominio_back(a, r))}):
        testes = testes_do_dominio(raiz, r, dominio)
        if not testes:
            continue
        if len(testes) > r.limite:
            linhas.append(f"#grande {dominio} {len(testes)}")
            linhas.extend(_rel(raiz, r.back_cwd, t) for t in _espelho(raiz, r, dominio, arquivos))
        elif dominio.endswith("/."):
            linhas.extend(_rel(raiz, r.back_cwd, t) for t in testes)
        else:
            linhas.append(_rel(raiz, r.back_cwd, _pasta_testes(raiz, r, dominio)))
    return linhas


def dominio_front(caminho: str, r: Regras) -> str | None:
    if not r.front_root:
        return None
    partes = _partes(caminho, r.front_root)
    if partes is None:
        return None
    if len(partes) >= 3 and partes[0] in r.front_subdominios:
        return f"{partes[0]}/{partes[1]}"
    if len(partes) >= 2 and partes[0] not in r.front_subdominios:
        return partes[0]
    return None


def selecao_front(raiz: Path, arquivos: list[str], r: Regras) -> list[str]:
    saida: list[str] = []
    for dominio in sorted({d for a in arquivos if (d := dominio_front(a, r))}):
        pasta = raiz / r.front_root / dominio
        if pasta.is_dir() and any(p.is_file() for p in pasta.glob(r.front_spec_glob)):
            saida.append(_rel(raiz, r.front_cwd, pasta))
    return saida


def resolver_base(raiz: Path, arg: str | None, branch: str) -> str:
    if arg:
        return arg
    if os.environ.get("BASE"):
        return os.environ["BASE"]
    remota = f"origin/{branch}"
    ok = subprocess.run(
        ["git", "-C", str(raiz), "rev-parse", "--verify", "--quiet", remota + "^{commit}"],
        capture_output=True,
    )
    return remota if ok.returncode == 0 else branch


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Camada 2: testes dos domínios tocados.")
    p.add_argument("modo", choices=("back", "front"))
    p.add_argument("--raiz", default=".")
    p.add_argument("--base")
    p.add_argument("--conf", help="padrão: <raiz>/.ia-kit.conf")
    p.add_argument("--limite", type=int)
    a = p.parse_args(argv)
    raiz = Path(a.raiz).resolve()
    conf = ler_conf(Path(a.conf) if a.conf else raiz / ".ia-kit.conf")
    regras = Regras.de_conf(conf)
    if a.limite is not None:
        regras.limite = a.limite
    base = resolver_base(raiz, a.base, conf["BRANCH_INTEGRACAO"])
    try:
        arquivos = alterados(raiz, base)
    except subprocess.CalledProcessError as erro:
        print(f"✗ git falhou com a base «{base}»: {erro.stderr.strip()}", file=sys.stderr)
        return 2
    if a.modo == "back":
        linhas = selecao_back(raiz, arquivos, regras) if regras.app_root or regras.test_root else []
    else:
        linhas = selecao_front(raiz, arquivos, regras)
    if linhas:
        print("\n".join(linhas))
    return 0


if __name__ == "__main__":
    sys.exit(main())
