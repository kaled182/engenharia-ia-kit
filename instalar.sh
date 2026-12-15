#!/usr/bin/env bash
# Instalador do Kit de Engenharia IA.
#
# Use:
#   ./instalar.sh <destino> --stack fastapi-vue|django-vue|rails|generico
#                 [--projeto NOME] [--branch main] [--responsavel NOME]
#                 [--init] [--dry-run] [--forcar] [--sem-hooks] [--com-plugin-codex]
#                 [--com-plugin-understand]
#   ./instalar.sh <destino> --desinstalar [--dry-run]
#   curl -fsSL https://raw.githubusercontent.com/kaled182/engenharia-ia-kit/main/instalar.sh \
#     | bash -s -- <destino> --stack fastapi-vue
#
# Variáveis: IA_KIT_REPO (URL do clone quando o kit não está ao lado do script),
#            IA_KIT_REF (branch ou tag do clone), IA_KIT_DIR (pasta do kit já baixado).
set -euo pipefail
shopt -u patsub_replacement 2>/dev/null || true

IA_KIT_REPO="${IA_KIT_REPO:-https://github.com/kaled182/engenharia-ia-kit.git}"
STACKS="fastapi-vue django-vue rails generico"
PROTEGIDOS="CLAUDE.md AGENTS.md .ia-kit.conf"
SETTINGS=".claude/settings.json"

DESTINO="" STACK="" PROJETO="" BRANCH="main" RESPONSAVEL=""
DRY=0 FORCAR=0 DESINSTALAR=0 INIT=0 SEM_HOOKS=0 COM_PLUGIN_CODEX=0 COM_PLUGIN_UNDERSTAND=0
KIT="" TMP_KIT="" STAGE="" BACKUP_DIR=""
N_CRIADOS=0 N_ALTERADOS=0 LADO_A_LADO=()

uso() {
  sed -n '2,14p' "${BASH_SOURCE[0]:-/dev/null}" 2>/dev/null | sed 's/^# \{0,1\}//' || true
  echo "Stacks: $STACKS"
}
erro() { echo "✗ $*" >&2; exit 2; }
info() { echo "$*"; }
acao() { if [ "$DRY" = 1 ]; then echo "  [simulação] $*"; else echo "  $*"; fi; }
limpar_tmp() { if [ -n "$TMP_KIT" ]; then rm -rf "$TMP_KIT"; fi; if [ -n "$STAGE" ]; then rm -rf "$STAGE"; fi; }
trap limpar_tmp EXIT

soma() { cksum < "$1" | awk '{print $1 "-" $2}'; }

ler_args() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --stack) STACK="${2:-}"; shift 2 ;;
      --stack=*) STACK="${1#*=}"; shift ;;
      --projeto) PROJETO="${2:-}"; shift 2 ;;
      --projeto=*) PROJETO="${1#*=}"; shift ;;
      --branch) BRANCH="${2:-}"; shift 2 ;;
      --branch=*) BRANCH="${1#*=}"; shift ;;
      --responsavel) RESPONSAVEL="${2:-}"; shift 2 ;;
      --responsavel=*) RESPONSAVEL="${1#*=}"; shift ;;
      --dry-run) DRY=1; shift ;;
      --forcar) FORCAR=1; shift ;;
      --desinstalar) DESINSTALAR=1; shift ;;
      --init) INIT=1; shift ;;
      --sem-hooks) SEM_HOOKS=1; shift ;;
      --com-plugin-codex) COM_PLUGIN_CODEX=1; shift ;;
      --com-plugin-understand) COM_PLUGIN_UNDERSTAND=1; shift ;;
      -h|--help) uso; exit 0 ;;
      -*) erro "opção desconhecida: $1" ;;
      *) [ -z "$DESTINO" ] || erro "destino repetido: $1"; DESTINO="$1"; shift ;;
    esac
  done
  [ -n "$DESTINO" ] || { uso; erro "falta o <destino>."; }
  if [ "$DESINSTALAR" = 0 ]; then
    [ -n "$STACK" ] || erro "falta --stack ($STACKS)."
    case " $STACKS " in *" $STACK "*) ;; *) erro "stack desconhecida: $STACK ($STACKS)." ;; esac
    [ -n "$BRANCH" ] || erro "--branch vazio."
  fi
}

localizar_kit() {
  local d=""
  if [ -n "${IA_KIT_DIR:-}" ]; then d="$IA_KIT_DIR"
  elif [ -n "${BASH_SOURCE[0]:-}" ] && [ -f "${BASH_SOURCE[0]}" ]; then d="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi
  if [ -n "$d" ] && [ -f "$d/nucleo/AGENTS.md.tmpl" ]; then KIT="$d"; return; fi
  command -v git >/dev/null || erro "git não encontrado."
  TMP_KIT="$(mktemp -d)"
  info "→ kit não está ao lado do script: clonando $IA_KIT_REPO"
  if [ -n "${IA_KIT_REF:-}" ]; then git clone -q --depth 1 --branch "$IA_KIT_REF" "$IA_KIT_REPO" "$TMP_KIT/kit"
  else git clone -q --depth 1 "$IA_KIT_REPO" "$TMP_KIT/kit"; fi
  [ -f "$TMP_KIT/kit/nucleo/AGENTS.md.tmpl" ] || erro "o clone não contém o kit."
  KIT="$TMP_KIT/kit"
}

preparar_destino() {
  if [ ! -d "$DESTINO" ]; then
    [ "$INIT" = 1 ] || erro "o destino não existe: $DESTINO (use --init para criar)."
    acao "criar a pasta $DESTINO"
    if [ "$DRY" = 1 ]; then return; fi
    mkdir -p "$DESTINO"
  fi
  DESTINO="$(cd "$DESTINO" && pwd)"
  if ! git -C "$DESTINO" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    [ "$INIT" = 1 ] || erro "o destino não é um repositório git: $DESTINO (use --init numa pasta vazia)."
    [ -z "$(ls -A "$DESTINO")" ] || erro "--init só numa pasta vazia: $DESTINO."
    acao "git init em $DESTINO"
    if [ "$DRY" = 0 ]; then git -C "$DESTINO" init -q; fi
  fi
}

# --- Montagem: o kit renderizado numa pasta temporária, com os caminhos finais. ---

renderizar() {
  local arq="$1" txt
  txt="$(cat "$arq"; printf x)"; txt="${txt%x}"
  txt="${txt//\{\{PROJETO\}\}/$PROJETO}"
  txt="${txt//\{\{BRANCH_INTEGRACAO\}\}/$BRANCH}"
  txt="${txt//\{\{STACK\}\}/$STACK}"
  if [ -n "$RESPONSAVEL" ]; then txt="${txt//\{\{RESPONSAVEL\}\}/$RESPONSAVEL}"; fi
  if [ -n "${INDICE:-}" ]; then txt="${txt//\{\{INDICE_RULES\}\}/$INDICE}"; fi
  printf '%s' "$txt" > "$arq"
}

indice_rules() {
  local f nome globs
  for f in "$STAGE"/.claude/rules/*.md; do
    [ -f "$f" ] || continue
    nome="$(basename "$f")"
    globs="$(awk 'NR==1&&/^---/{fm=1;next} fm&&/^---/{exit} fm&&/^ *- /{sub(/^ *- */,""); gsub(/"/,""); printf "%s`%s`", (n++?", ":""), $0}' "$f")"
    printf -- '- `%s` — %s\n' "$nome" "${globs:-sempre}"
  done
}

montar() {
  STAGE="$(mktemp -d)"
  mkdir -p "$STAGE/.claude" "$STAGE/scripts/ia-kit" "$STAGE/docs/ia-kit"
  cp "$KIT/nucleo/docs/claude-codex.md" "$KIT/nucleo/docs/understand-anything.md" "$STAGE/docs/ia-kit/"
  cp "$KIT/nucleo/AGENTS.md.tmpl" "$STAGE/AGENTS.md"
  cp "$KIT/nucleo/CLAUDE.md.tmpl" "$STAGE/CLAUDE.md"
  cp -R "$KIT/nucleo/claude/." "$STAGE/.claude/"
  if [ -d "$KIT/stacks/$STACK/claude" ]; then cp -R "$KIT/stacks/$STACK/claude/." "$STAGE/.claude/"; fi
  local s
  for s in "$KIT"/nucleo/scripts/*.sh "$KIT"/nucleo/scripts/*.py; do cp "$s" "$STAGE/scripts/ia-kit/"; done
  # Hook dos gatilhos: .claude/hooks/ia-kit/, com o mapa da stack (--sem-hooks: não vai).
  rm -rf "$STAGE/.claude/hooks"
  if [ "$SEM_HOOKS" = 0 ]; then
    mkdir -p "$STAGE/.claude/hooks/ia-kit"
    cp "$KIT/nucleo/claude/hooks/gatilho_skills.py" "$STAGE/.claude/hooks/ia-kit/"
    cp "$KIT/stacks/$STACK/gatilhos.json" "$STAGE/.claude/hooks/ia-kit/gatilhos.json"
  fi
  cp "$KIT/nucleo/makefile/ia-kit.mk" "$STAGE/ia-kit.mk"
  cp "$KIT/stacks/$STACK/ia-kit.conf" "$STAGE/.ia-kit.conf"
  printf 'versao=%s\nstack=%s\n' "$(tr -d '[:space:]' < "$KIT/VERSION")" "$STACK" > "$STAGE/.ia-kit-versao"
  INDICE="$(indice_rules)"
  local f
  while IFS= read -r f; do renderizar "$f"; done < <(find "$STAGE" -type f \( -name '*.md' -o -name '.ia-kit.conf' \))
}

# --- Aplicação com backup e manifesto. ---

abrir_backup() {
  [ -z "$BACKUP_DIR" ] || return 0
  local raiz="$DESTINO/.ia-kit-backup" n=1 ultimo
  if [ -d "$raiz" ]; then
    ultimo="$(find "$raiz" -mindepth 1 -maxdepth 1 -type d -name '[0-9][0-9][0-9][0-9]-*' | sed 's#.*/##' | sort | tail -n 1)"
    if [ -n "$ultimo" ]; then n=$((10#${ultimo%%-*} + 1)); fi
  fi
  BACKUP_DIR="$raiz/$(printf '%04d' "$n")-$(date +%Y%m%dT%H%M%S)"
  if [ "$DRY" = 0 ]; then mkdir -p "$BACKUP_DIR/arquivos"; : > "$BACKUP_DIR/MANIFESTO"; fi
}

registrar() { # tipo caminho
  [ "$DRY" = 0 ] || return 0
  printf '%s\t%s\t%s\n' "$1" "$2" "$(soma "$DESTINO/$2")" >> "$BACKUP_DIR/MANIFESTO"
}

escrever() { # origem caminho_relativo
  local src="$1" rel="$2" dst="$DESTINO/$2"
  if [ -f "$dst" ] && cmp -s "$src" "$dst"; then return 0; fi
  abrir_backup
  if [ -f "$dst" ]; then
    acao "alterar $rel (cópia em ${BACKUP_DIR#"$DESTINO"/})"
    N_ALTERADOS=$((N_ALTERADOS + 1))
    if [ "$DRY" = 0 ]; then
      mkdir -p "$(dirname "$BACKUP_DIR/arquivos/$rel")"; cp -p "$dst" "$BACKUP_DIR/arquivos/$rel"
      cp "$src" "$dst"; registrar alterado "$rel"
    fi
  else
    acao "criar $rel"
    N_CRIADOS=$((N_CRIADOS + 1))
    if [ "$DRY" = 0 ]; then mkdir -p "$(dirname "$dst")"; cp "$src" "$dst"; registrar criado "$rel"; fi
  fi
  case "$rel" in scripts/ia-kit/*.sh|scripts/ia-kit/*.py|.claude/hooks/ia-kit/*.py) [ "$DRY" = 1 ] || chmod 755 "$dst" ;; esac
}

nome_lado_a_lado() { # CLAUDE.md → CLAUDE.ia-kit.md; .ia-kit.conf → .ia-kit.conf.novo
  case "$1" in *.md) printf '%s\n' "${1%.md}.ia-kit.md" ;; *) printf '%s\n' "$1.novo" ;; esac
}

aplicar_arquivos() {
  local rel dst lado
  while IFS= read -r rel; do
    dst="$DESTINO/$rel"
    case " $PROTEGIDOS " in
      *" $rel "*)
        if [ -f "$dst" ] && ! cmp -s "$STAGE/$rel" "$dst" && [ "$FORCAR" = 0 ]; then
          lado="$(nome_lado_a_lado "$rel")"
          escrever "$STAGE/$rel" "$lado"
          LADO_A_LADO+=("$rel → $lado")
          continue
        fi ;;
    esac
    escrever "$STAGE/$rel" "$rel"
  done < <(cd "$STAGE" && find . -type f | sed 's#^\./##' | sort)
}

aplicar_makefile() {
  local mk="" c tmp
  for c in Makefile makefile GNUmakefile; do if [ -f "$DESTINO/$c" ]; then mk="$c"; fi; done
  tmp="$(mktemp)"
  if [ -z "$mk" ]; then
    printf '# Makefile do projeto. Alvos do Kit de Engenharia IA em ia-kit.mk.\ninclude ia-kit.mk\n' > "$tmp"
    escrever "$tmp" Makefile
  elif ! grep -Eq '^[[:space:]]*-?include[[:space:]]+(\./)?ia-kit\.mk[[:space:]]*$' "$DESTINO/$mk"; then
    cat "$DESTINO/$mk" > "$tmp"
    [ -z "$(tail -c 1 "$tmp")" ] || echo >> "$tmp"
    printf '\n# Kit de Engenharia IA: check-commit, test-changed, auditoria-seguranca, uso-skills.\ninclude ia-kit.mk\n' >> "$tmp"
    escrever "$tmp" "$mk"
    if grep -Eq '^(check-commit|test-changed|auditoria-seguranca|uso-skills)[[:space:]]*:' "$DESTINO/$mk"; then
      echo "  ⚠️  $mk já define um alvo do kit (check-commit, test-changed, auditoria-seguranca, uso-skills): o make vai avisar de receita repetida. Remova uma."
    fi
  fi
  rm -f "$tmp"
}

aplicar_gitignore() {
  local tmp gi="$DESTINO/.gitignore"
  tmp="$(mktemp)"
  if [ -f "$gi" ]; then cat "$gi" > "$tmp"; fi
  # Um diretório ignorado inteiro (.claude/) não deixa reincluir filhos: troque por .claude/*.
  awk '{ if ($0 ~ /^\/?\.claude\/?$/) { p = ($0 ~ /^\//) ? "/" : ""; print p ".claude/*" } else print }' "$tmp" > "$tmp.2"
  mv "$tmp.2" "$tmp"
  if [ -s "$tmp" ] && [ -n "$(tail -c 1 "$tmp")" ]; then echo >> "$tmp"; fi
  if ! grep -qx '\.ia-kit-backup/' "$tmp"; then
    printf '# Kit de Engenharia IA\n.ia-kit-backup/\n.ia-kit-desinstalado-*/\n' >> "$tmp"
  fi
  grep -qxF '.claude/ia-kit-gatilhos.log' "$tmp" || printf '.claude/ia-kit-gatilhos.log\n' >> "$tmp"
  # Grafo do Understand-Anything: local, grande e regenerável.
  grep -qxF '.ua/' "$tmp" || printf '.ua/\n' >> "$tmp"
  grep -qxF '.understand-anything/' "$tmp" || printf '.understand-anything/\n' >> "$tmp"
  if grep -Eq '^/?\.claude/\*\*?$' "$tmp"; then
    local l
    for l in '!.claude/rules/' '!.claude/rules/**' '!.claude/skills/' '!.claude/skills/**' \
             '!.claude/hooks/' '!.claude/hooks/**' '!.claude/settings.json'; do
      grep -qxF -- "$l" "$tmp" || printf '%s\n' "$l" >> "$tmp"
    done
  fi
  escrever "$tmp" .gitignore
  rm -f "$tmp"
  if [ "$DRY" = 0 ] && git -C "$DESTINO" check-ignore -q .claude/rules/x.md 2>/dev/null; then
    echo "  ⚠️  .claude/rules/ continua ignorado (regra fora do .gitignore da raiz?). Confira: git check-ignore -v .claude/rules/x.md"
  fi
}

aplicar_settings() { # registra o hook no .claude/settings.json (junta, sem duplicar)
  [ "$SEM_HOOKS" = 0 ] || return 0
  if ! command -v python3 >/dev/null 2>&1; then
    echo "  ⚠️  python3 não encontrado: hooks não registrados em $SETTINGS."; return 0
  fi
  local tmp rc=0
  tmp="$(mktemp)"
  python3 "$KIT/instalador/settings_hooks.py" adicionar "$DESTINO/$SETTINGS" > "$tmp" || rc=$?
  if [ "$rc" = 0 ]; then
    escrever "$tmp" "$SETTINGS"
  else
    echo "  ⚠️  $SETTINGS não é JSON válido: hooks não registrados. Corrija o arquivo e rode de novo."
  fi
  rm -f "$tmp"
}

aplicar_plugin_codex() {
  [ "$COM_PLUGIN_CODEX" = 1 ] || return 0
  if [ "$DRY" = 1 ]; then
    acao "instalar plugin Codex oficial fixado no projeto (sem instalar CLIs ou fazer login)"
    return 0
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    echo "  ⚠️  Kit gravado; plugin pendente: instale python3 e rode make instalar-plugin-codex." >&2
    return 1
  fi
  if ! python3 "$KIT/nucleo/scripts/dupla_ia.py" --raiz "$DESTINO" instalar-plugin; then
    echo "  ⚠️  Kit gravado; plugin pendente. Corrija o aviso e rode make instalar-plugin-codex." >&2
    return 1
  fi
}

aplicar_plugin_understand() {
  [ "$COM_PLUGIN_UNDERSTAND" = 1 ] || return 0
  if [ "$DRY" = 1 ]; then
    acao "instalar plugin Understand-Anything fixado no projeto (sem rodar /understand)"
    return 0
  fi
  if ! command -v python3 >/dev/null 2>&1; then
    echo "  ⚠️  Kit gravado; plugin pendente: instale python3 e rode make instalar-plugin-understand." >&2
    return 1
  fi
  if ! python3 "$KIT/nucleo/scripts/dupla_ia.py" --raiz "$DESTINO" instalar-plugin --plugin understand; then
    echo "  ⚠️  Kit gravado; plugin pendente. Corrija o aviso e rode make instalar-plugin-understand." >&2
    return 1
  fi
}

instalar() {
  localizar_kit
  preparar_destino
  [ -n "$PROJETO" ] || PROJETO="$(basename "$DESTINO")"
  info "Kit de Engenharia IA $(tr -d '[:space:]' < "$KIT/VERSION") → $DESTINO (stack $STACK, branch $BRANCH)"
  montar
  aplicar_arquivos
  aplicar_settings
  aplicar_makefile
  aplicar_gitignore
  local rc_plugin=0
  aplicar_plugin_codex || rc_plugin=1
  aplicar_plugin_understand || rc_plugin=1
  if [ $((N_CRIADOS + N_ALTERADOS)) = 0 ]; then info "Nada a fazer: o kit já está instalado e igual."; return "$rc_plugin"; fi
  info "Resumo: $N_CRIADOS criados, $N_ALTERADOS alterados.${BACKUP_DIR:+ Backup e manifesto: ${BACKUP_DIR#"$DESTINO"/}}"
  if [ "${#LADO_A_LADO[@]}" -gt 0 ]; then
    info ""
    info "⚠️  Arquivos seus preservados. A versão do kit ficou ao lado:"
    printf '     %s\n' "${LADO_A_LADO[@]}"
    info "   Junte à mão o que quiser e apague o arquivo .ia-kit. Para substituir de vez: --forcar"
    info "   (o original vai para o backup)."
  fi
  if [ "$DRY" = 0 ]; then
    local resto
    resto="$(cd "$DESTINO" && grep -rhoE '\{\{[A-Z0-9_]+\}\}' AGENTS*.md CLAUDE*.md .claude/rules .claude/skills 2>/dev/null | sort -u | tr '\n' ' ' || true)"
    if [ -n "$resto" ]; then info ""; info "Preencha os marcadores que ficaram: $resto"; fi
    if [ "$SEM_HOOKS" = 0 ]; then
      info "Hooks dos gatilhos em $SETTINGS (lembretes GATILHO:). Para não os registrar: --sem-hooks."
    fi
    info "Dupla padrão: Claude constrói; Codex/GPT revisa. Confira os logins com 'make ia-status'."
    info "Plugin opcional: 'make instalar-plugin-codex'. Guia: docs/ia-kit/claude-codex.md."
    info "Grafo do código (opcional): 'make instalar-plugin-understand'. Guia: docs/ia-kit/understand-anything.md."
    info "Próximo passo: ajuste .ia-kit.conf e rode 'make check-commit'."
  else
    info "(--dry-run: nada foi alterado)"
  fi
  # Plugin pendente não desfaz o kit, mas a saída fica diferente de zero (depois do resumo).
  return "$rc_plugin"
}

tirar_hooks() { # tipo pasta_do_backup: o usuário mudou o settings.json; tira só o que é do kit
  local tipo="$1" d="$2" tmp rc=0
  [ -n "$KIT" ] || localizar_kit
  tmp="$(mktemp)"
  python3 "$KIT/instalador/settings_hooks.py" remover "$DESTINO/$SETTINGS" > "$tmp" || rc=$?
  case "$rc" in
    0) acao "tirar os hooks do kit de $SETTINGS (o resto fica)"
       if [ "$DRY" = 0 ] && ! cmp -s "$tmp" "$DESTINO/$SETTINGS"; then cat "$tmp" > "$DESTINO/$SETTINGS"; fi ;;
    5) if [ "$tipo" = alterado ]; then acao "restaurar $SETTINGS"; [ "$DRY" = 1 ] || cp -p "$d/arquivos/$SETTINGS" "$DESTINO/$SETTINGS"
       else acao "remover $SETTINGS (ficou vazio)"; [ "$DRY" = 1 ] || rm -f "$DESTINO/$SETTINGS"; fi ;;
    *) echo "  ⚠️  $SETTINGS inválido: tire à mão as entradas com .claude/hooks/ia-kit/ e scripts/ia-kit/dupla_ia.py." ;;
  esac
  rm -f "$tmp"
}

desinstalar() {
  [ -d "$DESTINO" ] || erro "o destino não existe: $DESTINO."
  DESTINO="$(cd "$DESTINO" && pwd)"
  local raiz="$DESTINO/.ia-kit-backup" guarda dirs d tipo rel ck
  [ -d "$raiz" ] || erro "sem .ia-kit-backup em $DESTINO: nada a desinstalar."
  guarda="$DESTINO/.ia-kit-desinstalado-$(date +%Y%m%dT%H%M%S)"
  dirs="$(find "$raiz" -mindepth 1 -maxdepth 1 -type d -name '[0-9][0-9][0-9][0-9]-*' | sort -r)"
  [ -n "$dirs" ] || erro "nenhum backup com manifesto em $raiz."
  info "Desinstalar o kit de $DESTINO (do backup mais novo ao mais velho)"
  while IFS= read -r d; do
    [ -f "$d/MANIFESTO" ] || continue
    while IFS=$'\t' read -r tipo rel ck; do
      [ -n "$rel" ] || continue
      if [ -f "$DESTINO/$rel" ] && [ "$(soma "$DESTINO/$rel")" != "$ck" ]; then
        acao "guardar $rel (mudou depois da instalação) em ${guarda#"$DESTINO"/}"
        if [ "$DRY" = 0 ]; then mkdir -p "$(dirname "$guarda/$rel")"; cp -p "$DESTINO/$rel" "$guarda/$rel"; fi
      fi
      if [ "$rel" = "$SETTINGS" ] && [ -f "$DESTINO/$rel" ] && [ "$(soma "$DESTINO/$rel")" != "$ck" ]; then
        tirar_hooks "$tipo" "$d"; continue
      fi
      case "$tipo" in
        criado) acao "remover $rel"; [ "$DRY" = 1 ] || rm -f "$DESTINO/$rel" ;;
        alterado) acao "restaurar $rel"; [ "$DRY" = 1 ] || cp -p "$d/arquivos/$rel" "$DESTINO/$rel" ;;
      esac
    done < <(sed -n '1!G;h;$p' "$d/MANIFESTO")
  done <<< "$dirs"
  if [ "$DRY" = 1 ]; then info "(--dry-run: nada foi alterado)"; return; fi
  for d in .claude/skills .claude/rules .claude/hooks .claude scripts/ia-kit scripts docs/ia-kit; do
    if [ -d "$DESTINO/$d" ]; then find "$DESTINO/$d" -depth -type d -empty -delete 2>/dev/null || true; fi
  done
  rm -rf "$raiz"
  info "Kit removido. Os arquivos originais voltaram."
  if [ -d "$guarda" ]; then info "⚠️  Arquivos que você mudou depois da instalação: ${guarda#"$DESTINO"/}"; fi
}

ler_args "$@"
if [ "$DESINSTALAR" = 1 ]; then desinstalar; else instalar; fi
