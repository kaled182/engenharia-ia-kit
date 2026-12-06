# Kit de Engenharia IA

Um fluxo de trabalho reutilizável para projetos com assistentes de IA (Claude Code, Codex,
GPT e outros). O kit instala, num repositório seu:

- um `AGENTS.md` universal (papéis, validação, branches, deploy, dados pessoais);
- um `CLAUDE.md` mínimo que importa o `AGENTS.md`;
- regras por área em `.claude/rules/`, que carregam só quando a IA abre os arquivos da área;
- quatro skills em `.claude/skills/`;
- os alvos `make check-commit` e `make test-changed`, com scripts sem dependências externas.

Versão: veja `VERSION`.

## As 3 camadas de validação

| Camada | Quando | Comando | O que roda |
|---|---|---|---|
| **1. Commit** | cada commit (alvo < 20 s) | `make check-commit` | lint dos arquivos tocados; testes espelho do módulo mudado, com limite de 60 s; specs alterados |
| **2. Domínio** | ao fechar a entrega, antes do merge | `make test-changed [BASE=<sha>] [DRY=1]` | as pastas de teste dos domínios tocados desde a base; verificação de tipos se houver `tsconfig.json` |
| **3. Deploy** | uma vez por release | skill `portao-deploy` | tudo o que mudou desde produção; conferência visual se mudou UI |

A Camada 1 nunca roda pastas inteiras. Teste que passa do limite fica para a Camada 2.

## Instalar

### Com o kit clonado

```bash
git clone https://github.com/kaled182/engenharia-ia-kit.git
./engenharia-ia-kit/instalar.sh ~/projetos/meu-app --stack fastapi-vue --projeto "Meu App"
```

### Direto, por curl

```bash
curl -fsSL https://raw.githubusercontent.com/kaled182/engenharia-ia-kit/main/instalar.sh \
  | bash -s -- ~/projetos/meu-app --stack fastapi-vue
```

Sem os arquivos do kit ao lado, o script clona o repositório (`git clone --depth 1`) numa
pasta temporária. Troque a origem com `IA_KIT_REPO=<url>` e a versão com `IA_KIT_REF=<tag>`.

### Opções

| Opção | Efeito |
|---|---|
| `--stack S` | obrigatória: `fastapi-vue`, `django-vue`, `rails` ou `generico` |
| `--projeto NOME` | nome do projeto nos docs (padrão: o nome da pasta) |
| `--branch B` | branch de integração (padrão: `main`) |
| `--responsavel NOME` | quem decide o deploy (padrão: fica o marcador `{{RESPONSAVEL}}`) |
| `--init` | cria a pasta e roda `git init` se o destino não existe ou está vazio |
| `--dry-run` | mostra o que faria; não muda nada |
| `--forcar` | substitui `CLAUDE.md`, `AGENTS.md` e `.ia-kit.conf` existentes (com backup) |
| `--desinstalar` | desfaz a instalação a partir dos backups |

## Stacks

| Stack | Lint | Testes | Espelho da Camada 1 | Frontend |
|---|---|---|---|---|
| `fastapi-vue` | ruff | pytest em `backend/` | `backend/app/<d>/x.py` → `backend/tests/<d>/test_x*.py` | Vitest; `vue-tsc` só com `frontend/tsconfig.json` |
| `django-vue` | ruff | pytest-django | `apps/<app>/x.py` → `apps/<app>/tests/test_x*.py` | Vitest; `vue-tsc` só com `frontend/tsconfig.json` |
| `rails` | rubocop | rspec | `app/models/x.rb` → `spec/models/x_spec.rb` | Hotwire; comando JS vazio |
| `generico` | vazio | vazio | configure no `.ia-kit.conf` | vazio |

Um comando vazio no `.ia-kit.conf` pula o passo com aviso. Uma ferramenta ausente falha com
uma mensagem clara. Um projeto Vue em JavaScript puro (sem `tsconfig.json`) pula a
verificação de tipos com uma linha de aviso.

## O que o instalador faz

1. Confere que o destino é um repositório git (ou cria um, com `--init`).
2. Monta o kit numa pasta temporária e troca os marcadores (`{{PROJETO}}`,
   `{{BRANCH_INTEGRACAO}}`, `{{STACK}}`, `{{RESPONSAVEL}}`, `{{INDICE_RULES}}`).
3. Copia para o destino:

   | Origem no kit | Destino |
   |---|---|
   | `nucleo/AGENTS.md.tmpl`, `nucleo/CLAUDE.md.tmpl` | `AGENTS.md`, `CLAUDE.md` |
   | `nucleo/claude/`, `stacks/<s>/claude/` | `.claude/` |
   | `nucleo/scripts/` | `scripts/ia-kit/` |
   | `nucleo/makefile/ia-kit.mk` | `ia-kit.mk` |
   | `stacks/<s>/ia-kit.conf` | `.ia-kit.conf` |
   | `VERSION` | `.ia-kit-versao` |

4. **Antes de mudar um arquivo existente, copia-o** para
   `.ia-kit-backup/NNNN-<data>/arquivos/` e anota no `MANIFESTO` (criado ou alterado,
   com a soma do conteúdo novo).
5. **Makefile:** nunca o substitui. Acrescenta `include ia-kit.mk` se a linha falta.
   Sem Makefile, cria um com essa linha.
6. **.gitignore:** acrescenta `.ia-kit-backup/`. Se `.claude/` está ignorado, troca a linha
   por `.claude/*` e acrescenta `!.claude/rules/` e `!.claude/skills/`. O git não reinclui
   filhos de um diretório ignorado inteiro; por isso a troca. O resto de `.claude/`
   (por exemplo `settings.local.json`) continua ignorado.
7. Grava a versão e a stack em `.ia-kit-versao`.

A segunda corrida com as mesmas opções não muda nada nem cria backup (idempotente).

### CLAUDE.md, AGENTS.md e .ia-kit.conf existentes

> ⚠️ O kit **não substitui** estes arquivos sem `--forcar`.

- Sem `--forcar`: o arquivo seu fica intacto. A versão do kit vai ao lado:
  `CLAUDE.ia-kit.md`, `AGENTS.ia-kit.md`, `.ia-kit.conf.novo`. O instalador mostra a lista.
  Junte à mão o que quiser e apague o arquivo `.ia-kit`.
- Com `--forcar`: o original vai para o backup e a versão do kit toma o lugar.

Os outros arquivos do kit (rules, skills, scripts, `ia-kit.mk`) são substituídos com backup.
Uma rule sua com o mesmo nome de uma do kit vai para o backup: renomeie-a antes, se quiser.

## Atualizar

1. Baixe a versão nova do kit (ou use o curl de novo).
2. Rode o instalador com as mesmas opções. Veja antes com `--dry-run`.
3. Os arquivos do kit mudados vão para um backup novo. Os seus três arquivos protegidos
   recebem a versão nova ao lado (`*.ia-kit.md`, `.ia-kit.conf.novo`).
4. Compare, junte e faça o commit.

## Desinstalar

```bash
./instalar.sh ~/projetos/meu-app --desinstalar --dry-run   # veja antes
./instalar.sh ~/projetos/meu-app --desinstalar
```

- Percorre os backups do mais novo ao mais velho. Restaura cada arquivo alterado e remove
  cada arquivo criado.
- Um arquivo do kit que você mudou depois da instalação não se perde: vai para
  `.ia-kit-desinstalado-<data>/` antes da remoção.
- No fim, apaga `.ia-kit-backup/` e as pastas vazias.

## Configurar (`.ia-kit.conf`)

Formato `CHAVE="valor"`, sem expansões. O shell e o Python leem o mesmo arquivo.

| Chave | Para quê |
|---|---|
| `BRANCH_INTEGRACAO`, `BASE_CMD` | base da Camada 2 (`BASE` > `BASE_CMD` > `origin/<branch>` > `<branch>`) |
| `LINT_REGEX`, `LINT_IGNORAR`, `LINT_CMD`, `FORMAT_CHECK_CMD` | lint da Camada 1 |
| `APP_ROOT`, `TEST_ROOT`, `TEST_SUBDIR`, `SRC_EXT`, `TEST_PADRAO`, `TEST_REGEX` | espelho código → teste |
| `DOMINIO_NIVEL`, `SUBDOMINIOS`, `DOMINIOS_IGNORADOS`, `LIMITE_DOMINIO`, `TEST_GLOB` | mapa de domínios da Camada 2 |
| `BACK_CWD`, `TEST_CMD`, `LIMITE_S` | onde e como rodam os testes |
| `FRONT_ROOT`, `FRONT_SUBDOMINIOS`, `FRONT_SPEC_GLOB`, `FRONT_SPEC_REGEX`, `FRONT_CWD`, `FRONT_TEST_CMD` | frontend |
| `TYPECHECK_REGEX`, `TYPECHECK_TSCONFIG`, `TYPECHECK_CMD` | verificação de tipos (só com o tsconfig) |
| `CAMADA2_EXTRA_CMD` | um comando a mais na Camada 2 (ex.: `makemigrations --check`) |

Um domínio com mais de `LIMITE_DOMINIO` arquivos de teste não roda inteiro: a Camada 2
roda só os testes espelho dos módulos mudados e os testes alterados.

## Testar o kit

```bash
bash testes/test_instalar.sh
python3 -m unittest nucleo/scripts/test_dominios_alterados.py
shellcheck instalar.sh nucleo/scripts/*.sh testes/*.sh
```

## Estrutura

```text
instalar.sh            instalador
nucleo/                comum a todas as stacks (AGENTS, CLAUDE, skills, scripts, ia-kit.mk)
stacks/<stack>/        ia-kit.conf e .claude/rules da stack
testes/                testes do instalador
```
