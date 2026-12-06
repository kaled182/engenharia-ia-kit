#!/usr/bin/env bash
# Testes do instalador do Kit de Engenharia IA. Só bash, git, make e python3.
# Rode: bash testes/test_instalar.sh
set -euo pipefail

KIT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INST="$KIT/instalar.sh"
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
export GIT_AUTHOR_NAME=teste GIT_AUTHOR_EMAIL=teste@exemplo.invalid
export GIT_COMMITTER_NAME=teste GIT_COMMITTER_EMAIL=teste@exemplo.invalid
export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1
unset IA_KIT_DIR IA_KIT_REPO IA_KIT_REF BASE DRY

PASSOU=0 FALHOU=0
ok() { PASSOU=$((PASSOU + 1)); }
exec 3>&1
falha() { FALHOU=$((FALHOU + 1)); echo "  ✗ $*" >&3; if [ -s "$T/mk.log" ]; then sed "s/^/      /" "$T/mk.log" >&3; fi; }
checar() { local msg="$1"; shift; if "$@"; then ok; else falha "$msg"; fi; }
contem() { grep -qF -- "$2" "$1"; }
nao_contem() { ! grep -qF -- "$2" "$1"; }
foto() { (cd "$1" && find . -path ./.git -prune -o -type f -print | LC_ALL=C sort | while IFS= read -r f; do printf '%s %s\n' "$f" "$(cksum < "$f")"; done); }
iguais() { [ "$(foto "$1")" = "$2" ]; }
n_backups() { if [ -d "$1/.ia-kit-backup" ]; then find "$1/.ia-kit-backup" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' '; else echo 0; fi; }
inst() { bash "$INST" "$@" > "$T/saida.log" 2>&1; }
repo() { mkdir -p "$1"; git -C "$1" init -q -b main; }
commit_tudo() { git -C "$1" add -A; git -C "$1" commit -q -m "${2:-base}"; }
# Troca CHAVE="..." no .ia-kit.conf do destino.
conf() { local d="$1" k="$2" v="$3"; python3 - "$d/.ia-kit.conf" "$k" "$v" <<'PY'
import re, sys
p, k, v = sys.argv[1:]
t = open(p, encoding="utf-8").read()
t = re.sub(rf"^{k}=.*$", f'{k}="{v}"', t, flags=re.M)
open(p, "w", encoding="utf-8").write(t)
PY
}

testar_novo() { # stack
  local s="$1" d="$T/$1-novo" antes
  echo "• [$s] repositório novo (--init)"
  inst "$d" --stack "$s" --init --projeto Demo --branch develop
  for f in AGENTS.md CLAUDE.md Makefile .gitignore ia-kit.mk .ia-kit.conf .ia-kit-versao \
           .claude/rules/testes.md scripts/ia-kit/checar_commit.sh scripts/ia-kit/testar_alterados.sh \
           scripts/ia-kit/dominios_alterados.py scripts/ia-kit/test_dominios_alterados.py \
           .claude/skills/planejar-evolucao/SKILL.md .claude/skills/revisao-seguranca-db/SKILL.md \
           .claude/skills/portao-deploy/SKILL.md .claude/skills/arquivar-docs/SKILL.md; do
    checar "[$s] falta $f" test -f "$d/$f"
  done
  checar "[$s] checar_commit.sh não é executável" test -x "$d/scripts/ia-kit/checar_commit.sh"
  checar "[$s] CLAUDE.md sem o nome do projeto" contem "$d/CLAUDE.md" "Demo"
  checar "[$s] CLAUDE.md sem @AGENTS.md" contem "$d/CLAUDE.md" "@AGENTS.md"
  for m in '{{PROJETO}}' '{{BRANCH_INTEGRACAO}}' '{{STACK}}' '{{INDICE_RULES}}'; do
    checar "[$s] marcador $m ficou no CLAUDE.md" nao_contem "$d/CLAUDE.md" "$m"
  done
  checar "[$s] branch não renderizada no conf" contem "$d/.ia-kit.conf" 'BRANCH_INTEGRACAO="develop"'
  checar "[$s] índice de rules vazio" contem "$d/CLAUDE.md" '`testes.md`'
  checar "[$s] CLAUDE.md > 60 linhas" test "$(wc -l < "$d/CLAUDE.md")" -le 60
  checar "[$s] AGENTS.md > 100 linhas" test "$(wc -l < "$d/AGENTS.md")" -le 100
  checar "[$s] Makefile sem include" contem "$d/Makefile" "include ia-kit.mk"
  checar "[$s] .gitignore sem .ia-kit-backup/" contem "$d/.gitignore" ".ia-kit-backup/"
  checar "[$s] versão não gravada" contem "$d/.ia-kit-versao" "stack=$s"
  checar "[$s] sem manifesto" test "$(n_backups "$d")" = 1
  checar "[$s] make check-commit falhou" make -s -C "$d" check-commit > "$T/mk.log" 2>&1
  antes="$(foto "$d")"
  inst "$d" --stack "$s" --projeto Demo --branch develop
  checar "[$s] 2.ª corrida mudou arquivos" iguais "$d" "$antes"
  checar "[$s] 2.ª corrida criou backup" test "$(n_backups "$d")" = 1
  checar "[$s] 2.ª corrida não disse «Nada a fazer»" contem "$T/saida.log" "Nada a fazer"
}

testar_dry_run() {
  local s="$1" d="$T/$1-dry" antes
  echo "• [$s] --dry-run"
  repo "$d"; printf 'x\n' > "$d/LEIA.txt"; printf '# meu\n' > "$d/CLAUDE.md"; commit_tudo "$d"
  antes="$(foto "$d")"
  inst "$d" --stack "$s" --dry-run
  checar "[$s] --dry-run alterou arquivos" iguais "$d" "$antes"
  checar "[$s] --dry-run sem aviso" contem "$T/saida.log" "simulação"
  inst "$T/$1-dry-inexistente" --stack "$s" --init --dry-run
  checar "[$s] --dry-run criou a pasta" test ! -e "$T/$1-dry-inexistente"
}

testar_existente() {
  local s="$1" d="$T/$1-existente" original antes
  echo "• [$s] repositório existente com CLAUDE.md, AGENTS.md, Makefile e .claude/ ignorado"
  repo "$d"
  printf '# Meu CLAUDE\nregra antiga\n' > "$d/CLAUDE.md"
  printf '# Meus agentes\n' > "$d/AGENTS.md"
  printf 'build:\n\t@echo construindo\n' > "$d/Makefile"
  printf 'node_modules/\n.claude/\n' > "$d/.gitignore"
  mkdir -p "$d/.claude"; printf '{}\n' > "$d/.claude/settings.local.json"
  commit_tudo "$d"
  original="$(foto "$d")"

  inst "$d" --stack "$s"
  checar "[$s] CLAUDE.md original foi trocado sem --forcar" contem "$d/CLAUDE.md" "regra antiga"
  checar "[$s] AGENTS.md original foi trocado sem --forcar" contem "$d/AGENTS.md" "Meus agentes"
  checar "[$s] falta CLAUDE.ia-kit.md" contem "$d/CLAUDE.ia-kit.md" "@AGENTS.md"
  checar "[$s] falta AGENTS.ia-kit.md" test -f "$d/AGENTS.ia-kit.md"
  checar "[$s] sem nota de junção" contem "$T/saida.log" "CLAUDE.md → CLAUDE.ia-kit.md"
  checar "[$s] Makefile perdeu o alvo antigo" contem "$d/Makefile" "build:"
  checar "[$s] Makefile sem include" contem "$d/Makefile" "include ia-kit.mk"
  checar "[$s] sem backup do Makefile" cmp -s "$d/Makefile" "$d/Makefile"
  checar "[$s] backup do Makefile diferente do original" \
    sh -c "printf 'build:\n\t@echo construindo\n' | cmp -s - \"\$(ls -d '$d'/.ia-kit-backup/*/)arquivos/Makefile\""
  checar "[$s] backup do .gitignore ausente" sh -c "test -f \"\$(ls -d '$d'/.ia-kit-backup/*/)arquivos/.gitignore\""
  checar "[$s] .claude/rules/ continua ignorado" sh -c "! git -C '$d' check-ignore -q .claude/rules/testes.md"
  checar "[$s] .claude/skills/ continua ignorado" sh -c "! git -C '$d' check-ignore -q .claude/skills/portao-deploy/SKILL.md"
  checar "[$s] settings.local.json deixou de ser ignorado" git -C "$d" check-ignore -q .claude/settings.local.json
  checar "[$s] make build quebrou" make -s -C "$d" build > "$T/mk.log" 2>&1
  checar "[$s] make -n check-commit quebrou" make -s -n -C "$d" check-commit > "$T/mk.log" 2>&1

  antes="$(foto "$d")"
  inst "$d" --stack "$s"
  checar "[$s] 2.ª corrida (existente) mudou arquivos" iguais "$d" "$antes"
  checar "[$s] 2.ª corrida (existente) criou backup" test "$(n_backups "$d")" = 1

  inst "$d" --stack "$s" --forcar
  checar "[$s] --forcar não trocou o CLAUDE.md" contem "$d/CLAUDE.md" "@AGENTS.md"
  checar "[$s] --forcar não trocou o AGENTS.md" contem "$d/AGENTS.md" "Pirâmide de validação"
  checar "[$s] --forcar sem 2.º backup" test "$(n_backups "$d")" = 2
  checar "[$s] --forcar sem cópia do CLAUDE.md original" \
    sh -c "grep -q 'regra antiga' \"\$(ls -d '$d'/.ia-kit-backup/0002-*/)arquivos/CLAUDE.md\""

  inst "$d" --desinstalar --dry-run
  checar "[$s] --desinstalar --dry-run removeu o kit" test -f "$d/ia-kit.mk"
  inst "$d" --desinstalar
  checar "[$s] --desinstalar não voltou ao estado original" iguais "$d" "$original"
  for f in ia-kit.mk .ia-kit.conf .ia-kit-versao CLAUDE.ia-kit.md AGENTS.ia-kit.md .ia-kit-backup .claude/rules scripts; do
    checar "[$s] --desinstalar deixou $f" test ! -e "$d/$f"
  done
  checar "[$s] --desinstalar apagou settings.local.json" test -f "$d/.claude/settings.local.json"
}

testar_mapa() { # stack fonte teste esperado
  local s="$1" fonte="$2" teste="$3" d="$T/$1-mapa"
  echo "• [$s] Camadas 1 e 2: $fonte → $teste"
  repo "$d"
  mkdir -p "$d/$(dirname "$fonte")" "$d/$(dirname "$teste")"
  printf 'x = 1\n' > "$d/$fonte"; printf 'y = 1\n' > "$d/$teste"
  inst "$d" --stack "$s"
  conf "$d" LINT_CMD "echo LINT"; conf "$d" FORMAT_CHECK_CMD ""
  conf "$d" TEST_CMD "echo TESTE-RODOU"
  commit_tudo "$d"
  printf 'x = 2\n' >> "$d/$fonte"
  make -s -C "$d" check-commit > "$T/c1.log" 2>&1 || true
  local rel="$teste" cwd
  cwd="$(sed -n 's/^BACK_CWD="\(.*\)"$/\1/p' "$d/.ia-kit.conf")"
  if [ -n "$cwd" ] && [ "$cwd" != "." ]; then rel="${teste#"$cwd"/}"; fi
  checar "[$s] Camada 1 não achou o teste espelho ($rel)" contem "$T/c1.log" "TESTE-RODOU $rel"
  checar "[$s] Camada 1 não fez lint" contem "$T/c1.log" "LINT $fonte"
  make -s -C "$d" test-changed BASE=HEAD DRY=1 > "$T/c2.log" 2>&1 || true
  checar "[$s] Camada 2 não achou a pasta do domínio" contem "$T/c2.log" "$(dirname "$rel")"
  conf "$d" LINT_CMD "ferramenta-inexistente-xyz"
  checar "[$s] ferramenta ausente não falhou" sh -c "! make -s -C '$d' check-commit > '$T/c3.log' 2>&1"
  checar "[$s] ferramenta ausente sem aviso claro" contem "$T/c3.log" "ferramenta-inexistente-xyz não encontrado"
}

testar_tipos() { # stack: vue-tsc só com tsconfig.json
  local s="$1" d="$T/$1-tipos"
  echo "• [$s] Camada 2: verificação de tipos com e sem tsconfig.json"
  repo "$d"; mkdir -p "$d/frontend/src/views"; printf '<template/>\n' > "$d/frontend/src/views/A.vue"
  inst "$d" --stack "$s"
  conf "$d" TYPECHECK_CMD "echo VUE-TSC-RODOU"
  commit_tudo "$d"
  printf '<template><p/></template>\n' > "$d/frontend/src/views/A.vue"
  checar "[$s] sem tsconfig: Camada 2 falhou" make -s -C "$d" test-changed BASE=HEAD > "$T/t1.log" 2>&1
  checar "[$s] sem tsconfig: sem aviso de pulo" contem "$T/t1.log" "verificação de tipos pulada"
  checar "[$s] sem tsconfig: rodou vue-tsc" nao_contem "$T/t1.log" "VUE-TSC-RODOU"
  printf '{}\n' > "$d/frontend/tsconfig.json"
  checar "[$s] com tsconfig: Camada 2 falhou" make -s -C "$d" test-changed BASE=HEAD > "$T/t2.log" 2>&1
  checar "[$s] com tsconfig: vue-tsc não rodou" contem "$T/t2.log" "VUE-TSC-RODOU"
}

testar_guarda() {
  local d="$T/guarda"
  echo "• [generico] --desinstalar guarda arquivo mudado pelo usuário"
  inst "$d" --stack generico --init
  printf 'LINT_CMD="meu-lint"\n' >> "$d/.ia-kit.conf"
  inst "$d" --desinstalar
  checar "[generico] .ia-kit.conf mudado não foi guardado" \
    sh -c "grep -q meu-lint '$d'/.ia-kit-desinstalado-*/.ia-kit.conf"
  checar "[generico] .ia-kit.conf ficou" test ! -e "$d/.ia-kit.conf"
}

testar_curl() {
  local k="$T/kit-remoto" d="$T/curl-destino"
  echo "• [generico] modo curl | bash (clone do kit)"
  mkdir -p "$k"; (cd "$KIT" && tar --exclude=.git --exclude=__pycache__ -cf - .) | (cd "$k" && tar -xf -)
  repo "$k"; commit_tudo "$k"
  ( cd "$T" && IA_KIT_REPO="file://$k" bash -s -- "$d" --stack generico --init < "$INST" ) > "$T/saida.log" 2>&1
  checar "[curl] não clonou" contem "$T/saida.log" "clonando"
  checar "[curl] não instalou" test -f "$d/.claude/skills/portao-deploy/SKILL.md"
}

testar_erros() {
  echo "• erros de uso"
  checar "stack inválida aceita" sh -c "! bash '$INST' '$T' --stack cobol > /dev/null 2>&1"
  checar "sem --stack aceito" sh -c "! bash '$INST' '$T' > /dev/null 2>&1"
  mkdir -p "$T/nao-git"; printf 'x\n' > "$T/nao-git/a"
  checar "pasta não-git sem --init aceita" sh -c "! bash '$INST' '$T/nao-git' --stack generico > /dev/null 2>&1"
  checar "--init em pasta cheia aceito" sh -c "! bash '$INST' '$T/nao-git' --stack generico --init > /dev/null 2>&1"
}

for s in fastapi-vue django-vue rails generico; do
  testar_novo "$s"; testar_dry_run "$s"; testar_existente "$s"
done
testar_mapa fastapi-vue backend/app/cobranca/service.py backend/tests/cobranca/test_service.py
testar_mapa django-vue apps/billing/models.py apps/billing/tests/test_models.py
testar_mapa rails app/models/user.rb spec/models/user_spec.rb
testar_tipos fastapi-vue
testar_tipos django-vue
testar_guarda
testar_curl
testar_erros

echo
echo "Resultado: $PASSOU verificações passaram, $FALHOU falharam."
[ "$FALHOU" = 0 ]
