#!/usr/bin/env bash
# Camada 1 do Kit de Engenharia IA: o checkpoint de CADA commit (alvo < 20 s).
#
# Olha só o que mudou face ao HEAD (preparado, não preparado e arquivos novos):
#   1. LINT_CMD e FORMAT_CHECK_CMD nos arquivos que casam com LINT_REGEX;
#   2. TEST_CMD só nos testes que CORRESPONDEM ao módulo mudado: os testes alterados e os
#      TEST_PADRAO da pasta espelho (TEST_ROOT/<caminho>[/TEST_SUBDIR]), com limite LIMITE_S;
#   3. FRONT_TEST_CMD só nos specs alterados.
# Proibido aqui: pastas inteiras, outros domínios, navegador, verificação de tipos.
# Sem hook bloqueante: quem commita roda `make check-commit`.
#
# Configuração: .ia-kit.conf (ou IA_KIT_CONF). Use: make check-commit
set -euo pipefail

RAIZ="${RAIZ:-$(git rev-parse --show-toplevel)}"
cd "$RAIZ"
CONF="${IA_KIT_CONF:-.ia-kit.conf}"
[ -f "$CONF" ] || { echo "✗ check-commit: falta $CONF (rode o instalador do kit)." >&2; exit 2; }
# shellcheck source=/dev/null
. "$(cd "$(dirname "$CONF")" && pwd)/$(basename "$CONF")"

LINT_REGEX="${LINT_REGEX:-}"; LINT_IGNORAR="${LINT_IGNORAR-^(scripts/ia-kit|\.claude/hooks/ia-kit)/}"; LINT_CMD="${LINT_CMD:-}"; FORMAT_CHECK_CMD="${FORMAT_CHECK_CMD:-}"
APP_ROOT="${APP_ROOT:-}"; TEST_ROOT="${TEST_ROOT:-}"; TEST_SUBDIR="${TEST_SUBDIR:-}"
SRC_EXT="${SRC_EXT:-}"; TEST_PADRAO="${TEST_PADRAO:-}"; TEST_REGEX="${TEST_REGEX:-}"
BACK_CWD="${BACK_CWD:-.}"; TEST_CMD="${TEST_CMD:-}"
FRONT_SPEC_REGEX="${FRONT_SPEC_REGEX:-}"; FRONT_CWD="${FRONT_CWD:-.}"; FRONT_TEST_CMD="${FRONT_TEST_CMD:-}"
LIMITE_S="${LIMITE_S:-60}"

# Caminho relativo à pasta onde o comando corre.
rel() { if [ "$1" = "." ] || [ -z "$1" ]; then printf '%s\n' "$2"; else printf '%s\n' "${2#"$1"/}"; fi; }
# Corre um comando (string com palavras) numa pasta, com os arquivos como argumentos.
correr() {
  local pasta="$1" cmd_txt="$2"; shift 2
  local -a cmd
  read -r -a cmd <<< "$cmd_txt"
  (
    cd "$pasta"
    if ! command -v "${cmd[0]}" >/dev/null 2>&1; then
      echo "✗ ${cmd[0]} não encontrado: instale-o ou ajuste o comando no $CONF." >&2; exit 127
    fi
    "${cmd[@]}" "$@"
  )
}

mudados=()
while IFS= read -r f; do [ -n "$f" ] && [ -f "$f" ] && mudados+=("$f"); done < <(
  { git diff --name-only HEAD 2>/dev/null || git diff --name-only --cached; git ls-files --others --exclude-standard; } | sort -u)
if [ "${#mudados[@]}" -eq 0 ]; then echo "check-commit: nada mudou face ao HEAD."; exit 0; fi

rc=0
inicio=$(date +%s)

# 1. Lint e formato.
lint=()
if [ -n "$LINT_REGEX" ]; then
  for f in "${mudados[@]}"; do
    if [ -n "$LINT_IGNORAR" ] && [[ "$f" =~ $LINT_IGNORAR ]]; then continue; fi
    if [[ "$f" =~ $LINT_REGEX ]]; then lint+=("$f"); fi
  done
fi
if [ "${#lint[@]}" -gt 0 ]; then
  if [ -n "$LINT_CMD" ]; then echo "→ lint (${#lint[@]} arquivos): $LINT_CMD"; correr . "$LINT_CMD" "${lint[@]}" || rc=1; fi
  if [ -n "$FORMAT_CHECK_CMD" ]; then echo "→ formato: $FORMAT_CHECK_CMD"; correr . "$FORMAT_CHECK_CMD" "${lint[@]}" || rc=1; fi
else
  echo "→ lint: nenhum arquivo casa com LINT_REGEX."
fi

# 2. Testes correspondentes: os alterados + TEST_PADRAO na pasta espelho.
testes=()
if [ -n "$TEST_REGEX" ]; then
  for f in "${mudados[@]}"; do if [[ "$f" =~ $TEST_REGEX ]]; then testes+=("$f"); fi; done
fi
if [ -n "$APP_ROOT" ] && [ -n "$TEST_PADRAO" ]; then
  shopt -s nullglob
  for f in "${mudados[@]}"; do
    case "$f" in "$APP_ROOT"/*) ;; *) continue ;; esac
    if [ -n "$SRC_EXT" ] && [ "${f##*.}" != "$SRC_EXT" ]; then continue; fi
    nome=$(basename "$f"); mod="${nome%.*}"
    [ "$mod" = "__init__" ] && continue
    relpasta=$(dirname "${f#"$APP_ROOT"/}")
    pasta="${TEST_ROOT:-$APP_ROOT}/$relpasta"; [ "$relpasta" = "." ] && pasta="${TEST_ROOT:-$APP_ROOT}"
    [ -n "$TEST_SUBDIR" ] && pasta="$pasta/$TEST_SUBDIR"
    padrao="${TEST_PADRAO//\{mod\}/$mod}"
    # shellcheck disable=SC2206  # o glob é intencional
    for t in "$pasta"/$padrao; do [ -f "$t" ] && testes+=("$t"); done
  done
  shopt -u nullglob
fi
sel=()
if [ "${#testes[@]}" -gt 0 ]; then
  while IFS= read -r t; do [ -n "$t" ] && sel+=("$(rel "$BACK_CWD" "$t")"); done < <(printf '%s\n' "${testes[@]}" | sort -u)
fi

if [ "${#sel[@]}" -eq 0 ]; then
  echo "→ testes: nenhum teste correspondente."
elif [ -z "$TEST_CMD" ]; then
  echo "→ testes: TEST_CMD vazio no $CONF; pulei ${#sel[@]} testes."
else
  echo "→ testes correspondentes (limite ${LIMITE_S} s): ${sel[*]}"
  t=0
  if command -v timeout >/dev/null 2>&1; then
    read -r -a cmd <<< "$TEST_CMD"
    (cd "$BACK_CWD" && timeout "$LIMITE_S" "${cmd[@]}" "${sel[@]}") || t=$?
  else
    echo "  (sem o comando timeout: corre sem limite)"
    correr "$BACK_CWD" "$TEST_CMD" "${sel[@]}" || t=$?
  fi
  if [ "$t" = 124 ]; then
    echo "⚠️  os testes correspondentes passaram de ${LIMITE_S} s: ficam para a Camada 2 (make test-changed)."
  elif [ "$t" != 0 ]; then rc=1; fi
fi

# 3. Specs do frontend alterados.
front=()
if [ -n "$FRONT_SPEC_REGEX" ]; then
  for f in "${mudados[@]}"; do if [[ "$f" =~ $FRONT_SPEC_REGEX ]]; then front+=("$(rel "$FRONT_CWD" "$f")"); fi; done
fi
if [ "${#front[@]}" -gt 0 ]; then
  if [ -n "$FRONT_TEST_CMD" ]; then
    echo "→ specs alterados: ${front[*]}"; correr "$FRONT_CWD" "$FRONT_TEST_CMD" "${front[@]}" || rc=1
  else
    echo "→ specs: FRONT_TEST_CMD vazio; pulei ${#front[@]} specs."
  fi
fi

echo "check-commit: $(( $(date +%s) - inicio )) s, $( [ "$rc" = 0 ] && echo OK || echo FALHOU )"
exit "$rc"
