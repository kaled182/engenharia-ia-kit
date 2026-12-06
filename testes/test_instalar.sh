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
unset IA_KIT_DIR IA_KIT_REPO IA_KIT_REF BASE DRY MES CLAUDE_PROJECT_DIR
export PYTHONDONTWRITEBYTECODE=1
VERSAO="$(tr -d '[:space:]' < "$KIT/VERSION")"
MARCA_HOOK=".claude/hooks/ia-kit/gatilho_skills.py"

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
           .claude/skills/portao-deploy/SKILL.md .claude/skills/arquivar-docs/SKILL.md \
           .claude/skills/design-ui-impecavel/SKILL.md .claude/skills/design-ui-impecavel/references/checklist.md \
           .claude/skills/auditoria-seguranca-mensal/SKILL.md \
           .claude/skills/auditoria-seguranca-mensal/references/relatorio.md \
           .claude/skills/tdd-e-engenharia/SKILL.md \
           .claude/hooks/ia-kit/gatilho_skills.py .claude/hooks/ia-kit/gatilhos.json .claude/settings.json \
           scripts/ia-kit/auditoria_seguranca.py scripts/ia-kit/buscar_segredos.py scripts/ia-kit/uso_skills.py \
           scripts/ia-kit/dupla_ia.py docs/ia-kit/claude-codex.md; do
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
  checar "[$s] AGENTS.md > 110 linhas" test "$(wc -l < "$d/AGENTS.md")" -le 110
  checar "[$s] versão $VERSAO não gravada" contem "$d/.ia-kit-versao" "versao=$VERSAO"
  checar "[$s] hook não é executável" test -x "$d/$MARCA_HOOK"
  checar "[$s] hook não registrado no settings.json" contem "$d/.claude/settings.json" "$MARCA_HOOK"
  checar "[$s] mapa de gatilhos não é o da stack" cmp -s "$d/.claude/hooks/ia-kit/gatilhos.json" "$KIT/stacks/$s/gatilhos.json"
  checar "[$s] .gitignore sem o log dos gatilhos" contem "$d/.gitignore" ".claude/ia-kit-gatilhos.log"
  checar "[$s] AGENTS.md sem a tabela de skills" contem "$d/AGENTS.md" "Siga o lembrete \`GATILHO:\`"
  checar "[$s] make uso-skills falhou" make -s -C "$d" uso-skills > "$T/mk.log" 2>&1
  checar "[$s] make uso-skills sem nunca lembradas" contem "$T/mk.log" "Nunca lembradas:"
  antes="$(foto "$d")"
  checar "[$s] make auditoria-seguranca DRY=1 falhou" make -s -C "$d" auditoria-seguranca DRY=1 MES=2026-02 > "$T/mk.log" 2>&1
  checar "[$s] DRY=1 sem plano" contem "$T/mk.log" "docs/auditorias/2026-02-seguranca.md (criar)"
  checar "[$s] DRY=1 sem aviso" contem "$T/mk.log" "nada foi escrito"
  checar "[$s] DRY=1 escreveu arquivos" iguais "$d" "$antes"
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
  checar "[$s] .claude/settings.json continua ignorado" sh -c "! git -C '$d' check-ignore -q .claude/settings.json"
  checar "[$s] .claude/hooks/ continua ignorado" sh -c "! git -C '$d' check-ignore -q $MARCA_HOOK"
  checar "[$s] log dos gatilhos não é ignorado" git -C "$d" check-ignore -q .claude/ia-kit-gatilhos.log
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

testar_hooks() { # settings.json existente com outros hooks; idempotência; --sem-hooks; desinstalar
  local d="$T/hooks" original antes n
  echo "• [fastapi-vue] hooks: settings.json existente, idempotência, mudança do usuário, --sem-hooks"
  repo "$d"; mkdir -p "$d/.claude"
  printf '{\n    "permissions": {"allow": ["Bash(ls)"]},\n    "hooks": {"PostToolUse": [{"matcher": "Write", "hooks": [{"type": "command", "command": "meu-hook.sh"}]}]}\n}\n' > "$d/.claude/settings.json"
  commit_tudo "$d"
  original="$(foto "$d")"
  inst "$d" --stack fastapi-vue
  checar "[hooks] perdeu o hook do usuário" contem "$d/.claude/settings.json" "meu-hook.sh"
  checar "[hooks] perdeu as permissões" contem "$d/.claude/settings.json" "Bash(ls)"
  checar "[hooks] falta detecção da dupla no SessionStart" contem "$d/.claude/settings.json" "scripts/ia-kit/dupla_ia.py"
  n="$(grep -c "$MARCA_HOOK" "$d/.claude/settings.json")"
  checar "[hooks] esperava 2 entradas do kit, achou $n" test "$n" = 2
  checar "[hooks] settings.json original sem backup" \
    sh -c "grep -q meu-hook.sh \"\$(ls -d '$d'/.ia-kit-backup/*/)arquivos/.claude/settings.json\""
  antes="$(foto "$d")"
  inst "$d" --stack fastapi-vue
  checar "[hooks] 2.ª corrida mudou arquivos" iguais "$d" "$antes"
  n="$(grep -c "$MARCA_HOOK" "$d/.claude/settings.json")"
  checar "[hooks] 2.ª corrida duplicou entradas ($n)" test "$n" = 2
  checar "[hooks] o hook não roda no projeto instalado" sh -c "echo '{\"hook_event_name\":\"PostToolUse\",\"tool_name\":\"Edit\",\"tool_input\":{\"file_path\":\"frontend/src/A.vue\"}}' | CLAUDE_PROJECT_DIR='$d' python3 '$d/$MARCA_HOOK' | grep -q 'GATILHO: design-ui-impecavel'"
  rm -f "$d/.claude/ia-kit-gatilhos.log"
  inst "$d" --desinstalar
  checar "[hooks] --desinstalar não restaurou o settings.json byte a byte" iguais "$d" "$original"

  inst "$d" --stack fastapi-vue
  python3 - "$d/.claude/settings.json" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["env"] = {"MINHA": "1"}
open(p, "w").write(json.dumps(d, indent=2) + "\n")
PY
  inst "$d" --desinstalar
  checar "[hooks] --desinstalar perdeu a mudança do usuário" contem "$d/.claude/settings.json" '"MINHA"'
  checar "[hooks] --desinstalar deixou entradas do kit" nao_contem "$d/.claude/settings.json" "$MARCA_HOOK"
  checar "[hooks] --desinstalar deixou detecção da dupla" nao_contem "$d/.claude/settings.json" "scripts/ia-kit/dupla_ia.py"
  checar "[hooks] --desinstalar perdeu o hook do usuário" contem "$d/.claude/settings.json" "meu-hook.sh"

  local e="$T/sem-hooks"
  inst "$e" --stack generico --init --sem-hooks
  checar "[--sem-hooks] criou settings.json" test ! -e "$e/.claude/settings.json"
  checar "[--sem-hooks] copiou o hook" test ! -e "$e/.claude/hooks"
  checar "[--sem-hooks] skills não instaladas" test -f "$e/.claude/skills/tdd-e-engenharia/SKILL.md"

  local f="$T/novo-hooks"
  inst "$f" --stack rails --init
  inst "$f" --desinstalar
  checar "[hooks] --desinstalar deixou settings.json criado pelo kit" test ! -e "$f/.claude"

  local g="$T/json-ruim"
  repo "$g"; mkdir -p "$g/.claude"; printf '{ quebrado\n' > "$g/.claude/settings.json"
  inst "$g" --stack generico
  checar "[hooks] JSON inválido foi alterado" contem "$g/.claude/settings.json" "{ quebrado"
  checar "[hooks] JSON inválido sem aviso" contem "$T/saida.log" "não é JSON válido"
}

testar_gatilhos_do_projeto() { # mapa de gatilhos ajustado pelo projeto sobrevive à atualização
  local d="$T/gatilhos" g=".claude/hooks/ia-kit/gatilhos.json"
  echo "• [django-vue] gatilhos.json ajustado pelo projeto fica; o do kit vai ao lado"
  repo "$d"
  inst "$d" --stack django-vue
  python3 - "$d/$g" <<'PY'
import json, sys
p = sys.argv[1]; d = json.load(open(p))
d["entradas"][0]["globs"].append("frontend/src/meu-design/**")
json.dump(d, open(p, "w"), indent=2)
PY
  commit_tudo "$d" ajuste
  inst "$d" --stack django-vue --projeto outro
  checar "[gatilhos] ajuste do projeto perdido" contem "$d/$g" "frontend/src/meu-design/**"
  checar "[gatilhos] falta a versão do kit ao lado" test -f "$d/$g.novo"
  checar "[gatilhos] sem aviso da junção" contem "$T/saida.log" "gatilhos.json → $g.novo"
  inst "$d" --stack django-vue --projeto outro --forcar
  checar "[gatilhos] --forcar não aplicou o do kit" nao_contem "$d/$g" "frontend/src/meu-design/**"
}

testar_auditoria() { # corrida real sem rede: ferramentas ausentes → pulado
  local d="$T/auditoria" valor
  echo "• [fastapi-vue] make auditoria-seguranca real e make uso-skills com log"
  repo "$d"; mkdir -p "$d/backend"
  valor="AKIA""ABCDEFGHIJKLMNOP"
  printf 'chave = "%s"\n' "$valor" > "$d/backend/config.py"
  inst "$d" --stack fastapi-vue
  conf "$d" AUDIT_CMDS "backend:ferramenta-inexistente-xyz audit;frontend:npm audit --omit=dev"
  PATH="$(printf '%s' "$PATH" | tr ':' '\n' | grep -v gitleaks | paste -sd: -)" \
    make -s -C "$d" auditoria-seguranca MES=2026-03 > "$T/mk.log" 2>&1 || true
  local rel="$d/docs/auditorias/2026-03-seguranca.md"
  checar "[auditoria] relatório não criado" test -f "$rel"
  checar "[auditoria] sem nota de ferramenta pulada" contem "$rel" "pulado: ferramenta-inexistente-xyz não instalado"
  checar "[auditoria] sem nota de pasta ausente" contem "$rel" "pulado: a pasta frontend não existe"
  if ! command -v gitleaks >/dev/null 2>&1; then
    checar "[auditoria] busca de segredos não achou a chave falsa" contem "$rel" "backend/config.py:1: chave de acesso AWS"
  fi
  checar "[auditoria] relatório imprimiu o segredo" nao_contem "$rel" "$valor"
  checar "[auditoria] saída imprimiu o segredo" nao_contem "$T/mk.log" "$valor"
  checar "[auditoria] relatório sem as seções da skill" contem "$rel" "## Cobertura por classe"
  printf '2026-12-01T10:00:00\tdesign-ui-impecavel\ta.vue\n2026-12-01T11:00:00\tdesign-ui-impecavel\tb.vue\n' > "$d/.claude/ia-kit-gatilhos.log"
  make -s -C "$d" uso-skills > "$T/mk.log" 2>&1 || true
  checar "[uso-skills] não contou o log" grep -Eq '^ +2 +design-ui-impecavel$' "$T/mk.log"
  checar "[uso-skills] não listou as nunca lembradas" contem "$T/mk.log" "portao-deploy"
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
testar_hooks
testar_gatilhos_do_projeto
testar_auditoria
testar_curl
testar_erros

echo
echo "Resultado: $PASSOU verificações passaram, $FALHOU falharam."
[ "$FALHOU" = 0 ]
