#!/usr/bin/env bash
# Camada 2 do Kit de Engenharia IA: os testes dos DOMÍNIOS tocados desde a base.
#
# Base: BASE (variável ou `make test-changed BASE=<sha>`) > saída de BASE_CMD >
#       origin/BRANCH_INTEGRACAO > BRANCH_INTEGRACAO.
# Corre: TEST_CMD nas pastas dos domínios; FRONT_TEST_CMD nos domínios do frontend;
#        TYPECHECK_CMD se o frontend mudou E existe o tsconfig.json (TYPECHECK_TSCONFIG);
#        CAMADA2_EXTRA_CMD se definido.
# DRY=1 mostra só a seleção. Use: make test-changed [BASE=<sha>] [DRY=1]
set -euo pipefail

RAIZ="${RAIZ:-$(git rev-parse --show-toplevel)}"
cd "$RAIZ"
CONF="${IA_KIT_CONF:-.ia-kit.conf}"
[ -f "$CONF" ] || { echo "✗ test-changed: falta $CONF (rode o instalador do kit)." >&2; exit 2; }
CONF_ABS="$(cd "$(dirname "$CONF")" && pwd)/$(basename "$CONF")"
BASE_ARG="${BASE:-}"
# shellcheck source=/dev/null
. "$CONF_ABS"
AQUI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

BRANCH_INTEGRACAO="${BRANCH_INTEGRACAO:-main}"; BASE_CMD="${BASE_CMD:-}"
BACK_CWD="${BACK_CWD:-.}"; TEST_CMD="${TEST_CMD:-}"
FRONT_ROOT="${FRONT_ROOT:-}"; FRONT_CWD="${FRONT_CWD:-.}"; FRONT_TEST_CMD="${FRONT_TEST_CMD:-}"
TYPECHECK_REGEX="${TYPECHECK_REGEX:-}"; TYPECHECK_CMD="${TYPECHECK_CMD:-}"
TYPECHECK_TSCONFIG="${TYPECHECK_TSCONFIG:-$FRONT_CWD/tsconfig.json}"
CAMADA2_EXTRA_CMD="${CAMADA2_EXTRA_CMD:-}"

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

B="$BASE_ARG"
if [ -z "$B" ] && [ -n "$BASE_CMD" ]; then B="$(bash -c "$BASE_CMD" 2>/dev/null || true)"; fi
if [ -z "$B" ]; then
  if git rev-parse --verify --quiet "origin/$BRANCH_INTEGRACAO^{commit}" >/dev/null; then
    B="origin/$BRANCH_INTEGRACAO"; else B="$BRANCH_INTEGRACAO"; fi
fi
git rev-parse --verify --quiet "$B^{commit}" >/dev/null \
  || { echo "✗ test-changed: a base «$B» não existe." >&2; exit 2; }

SEL=$(python3 "$AQUI/dominios_alterados.py" back --raiz "$RAIZ" --base "$B" --conf "$CONF_ABS") \
  || { echo "✗ test-changed: o mapa de domínios falhou." >&2; exit 2; }
FRONT_SEL=$(python3 "$AQUI/dominios_alterados.py" front --raiz "$RAIZ" --base "$B" --conf "$CONF_ABS") \
  || { echo "✗ test-changed: o mapa do frontend falhou." >&2; exit 2; }

back=(); front=()
while IFS= read -r l; do
  case "$l" in "") ;; "#grande "*) echo "⚠️  domínio grande, vai pelo espelho: ${l#\#grande }" ;; *) back+=("$l") ;; esac
done <<< "$SEL"
while IFS= read -r l; do [ -n "$l" ] && front+=("$l"); done <<< "$FRONT_SEL"

echo "test-changed (vs $B):"
echo "  backend:  ${back[*]:-(nada)}"
echo "  frontend: ${front[*]:-(nada)}"

ALT=$( { git diff --name-only "$B"; git ls-files --others --exclude-standard; } | sort -u)
tipos="não"
if [ -n "$TYPECHECK_CMD" ] && [ -n "$TYPECHECK_REGEX" ] && printf '%s\n' "$ALT" | grep -qE "$TYPECHECK_REGEX"; then
  if [ -f "$TYPECHECK_TSCONFIG" ]; then tipos="sim"; else tipos="sem-tsconfig"; fi
fi
if [ -n "${DRY:-}" ]; then echo "  verificação de tipos: $tipos"; echo "  (DRY=1: só a seleção)"; exit 0; fi

rc=0
if [ "${#back[@]}" -gt 0 ]; then
  if [ -n "$TEST_CMD" ]; then correr "$BACK_CWD" "$TEST_CMD" "${back[@]}" || rc=1
  else echo "  (TEST_CMD vazio no $CONF: pulei o backend)"; fi
fi
if [ "${#front[@]}" -gt 0 ]; then
  if [ -n "$FRONT_TEST_CMD" ]; then correr "$FRONT_CWD" "$FRONT_TEST_CMD" "${front[@]}" || rc=1
  else echo "  (FRONT_TEST_CMD vazio no $CONF: pulei o frontend)"; fi
fi
case "$tipos" in
  sim) echo "→ verificação de tipos: $TYPECHECK_CMD"; correr "$FRONT_CWD" "$TYPECHECK_CMD" || rc=1 ;;
  sem-tsconfig) echo "→ verificação de tipos pulada: sem $TYPECHECK_TSCONFIG (projeto em JavaScript)." ;;
esac
if [ -n "$CAMADA2_EXTRA_CMD" ]; then echo "→ extra: $CAMADA2_EXTRA_CMD"; bash -c "$CAMADA2_EXTRA_CMD" || rc=1; fi

echo "test-changed: $( [ "$rc" = 0 ] && echo OK || echo FALHOU )"
exit "$rc"
