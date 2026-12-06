#!/usr/bin/env python3
"""Junta ou tira os hooks do kit no ``.claude/settings.json`` do projeto. Só biblioteca padrão.

Use:
  python3 settings_hooks.py adicionar <settings.json>   # imprime o arquivo com os hooks do kit
  python3 settings_hooks.py remover <settings.json>     # imprime o arquivo sem os hooks do kit

- Preserva as outras chaves e os outros hooks. Não duplica entradas (idempotente).
- Quando não há nada a mudar, imprime os bytes originais, sem reformatar.
- Uma entrada é do kit quando o comando contém ``MARCA``.

Códigos de saída: 0 = ok; 3 = JSON inválido (nada impresso);
5 = ``remover`` deixou o arquivo vazio (``{}``): apague-o.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

MARCA = ".claude/hooks/ia-kit/gatilho_skills.py"
MARCA_DUPLA = "scripts/ia-kit/dupla_ia.py"
COMANDO = f'python3 "$CLAUDE_PROJECT_DIR/{MARCA}" 2>/dev/null || true'
COMANDO_DUPLA = f'python3 "$CLAUDE_PROJECT_DIR/{MARCA_DUPLA}" --raiz "$CLAUDE_PROJECT_DIR" status --hook 2>/dev/null || true'
EVENTOS = {"PostToolUse": "Edit|Write|MultiEdit", "PreToolUse": "Bash",
           "SessionStart": "startup|resume|clear|compact"}


def _do_kit(hook: object) -> bool:
    return isinstance(hook, dict) and any(m in str(hook.get("command", "")) for m in (MARCA, MARCA_DUPLA))


def _tem_kit(grupos: list, marca: str) -> bool:
    return any(isinstance(h, dict) and marca in str(h.get("command", ""))
               for g in grupos if isinstance(g, dict) for h in g.get("hooks", []))


def adicionar(dados: dict) -> bool:
    """Acrescenta os hooks do kit que faltam. Devolve True se mudou."""
    mudou = False
    hooks = dados.setdefault("hooks", {})
    for evento, matcher in EVENTOS.items():
        grupos = hooks.setdefault(evento, [])
        dupla = evento == "SessionStart"
        marca = MARCA_DUPLA if dupla else MARCA
        comando = COMANDO_DUPLA if dupla else COMANDO
        if _tem_kit(grupos, marca):
            continue
        grupos.append({"matcher": matcher,
                       "hooks": [{"type": "command", "command": comando, "timeout": 12 if dupla else 10}]})
        mudou = True
    return mudou


def remover(dados: dict) -> bool:
    """Tira só as entradas do kit e o que ficar vazio por causa delas. True se mudou."""
    hooks = dados.get("hooks")
    if not isinstance(hooks, dict):
        return False
    mudou = False
    for evento in list(hooks):
        grupos = hooks[evento]
        if not isinstance(grupos, list) or not any(_tem_kit(grupos, m) for m in (MARCA, MARCA_DUPLA)):
            continue
        novos = []
        for g in grupos:
            if isinstance(g, dict) and any(_do_kit(h) for h in g.get("hooks", [])):
                g = {**g, "hooks": [h for h in g["hooks"] if not _do_kit(h)]}
                if not g["hooks"]:
                    continue
            novos.append(g)
        mudou = True
        if novos:
            hooks[evento] = novos
        else:
            del hooks[evento]
    if mudou and not hooks:
        del dados["hooks"]
    return mudou


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("adicionar", "remover"):
        print(__doc__, file=sys.stderr)
        return 2
    acao, arq = argv[0], Path(argv[1])
    original = arq.read_text(encoding="utf-8") if arq.is_file() else ""
    try:
        dados = json.loads(original) if original.strip() else {}
    except ValueError as e:
        print(f"JSON inválido em {arq}: {e}", file=sys.stderr)
        return 3
    if not isinstance(dados, dict):
        print(f"JSON inválido em {arq}: a raiz não é um objeto", file=sys.stderr)
        return 3
    mudou = adicionar(dados) if acao == "adicionar" else remover(dados)
    if not mudou and original:
        sys.stdout.write(original)
        return 0
    if acao == "remover" and not dados:
        return 5
    sys.stdout.write(json.dumps(dados, ensure_ascii=False, indent=2) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
