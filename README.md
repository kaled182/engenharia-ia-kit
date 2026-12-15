# Kit de Engenharia IA

Um fluxo de trabalho reutilizável para projetos com assistentes de IA (Claude Code, Codex,
GPT e outros). O kit instala, num repositório seu:

- um `AGENTS.md` universal (papéis, validação, branches, deploy, dados pessoais);
- um `CLAUDE.md` mínimo que importa o `AGENTS.md`;
- regras por área em `.claude/rules/`, que carregam só quando a IA abre os arquivos da área;
- sete skills em `.claude/skills/` (planejar, TDD, UI, segurança do banco, auditoria mensal,
  deploy, arquivo de docs);
- um hook que lembra a skill certa (`GATILHO:`) quando a IA edita um arquivo da área;
- a dupla padrão **Claude constrói; Codex/GPT revisa**, com diagnóstico dos logins;
- integração opcional com o plugin oficial `openai/codex-plugin-cc`, fixada por commit;
- integração opcional com o plugin `Understand-Anything` (grafo do código), fixada por commit;
- os alvos `make check-commit`, `make test-changed`, `make auditoria-seguranca` e
  `make uso-skills`, com scripts sem dependências externas.

Versão: veja `VERSION`. Mudanças: `CHANGELOG.md`. Créditos: `NOTICE.md`.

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
| `--sem-hooks` | não registra os gatilhos nem o diagnóstico da dupla ao iniciar a sessão |
| `--com-plugin-codex` | instala o plugin oficial fixado no escopo do projeto; exige Claude Code já instalado |
| `--com-plugin-understand` | instala o Understand-Anything fixado no escopo do projeto; exige Claude Code já instalado |
| `--desinstalar` | desfaz a instalação a partir dos backups |

## Claude constrói; Codex/GPT revisa

Com ambos autenticados no mesmo ambiente, Claude implementa e corrige; Codex/GPT
revisa somente em leitura ao fechar a entrega. O hook de início de sessão lembra
essa divisão, sem iniciar login ou uma revisão a cada resposta.

```bash
make ia-status                  # estados dos logins, sem expor credenciais
make instalar-plugin-codex       # opcional: plugin oficial só neste projeto
make revisao-ia                  # commits desde a base + alterações locais
make revisao-ia BASE=origin/main # base explícita da entrega
```

Depois da instalação, use `/reload-plugins` e `/codex:setup` no Claude Code.
O instalador também aceita `--com-plugin-codex`; com `--dry-run`, não baixa nem
executa o plugin. O kit não instala os CLIs nem altera seus logins.

O diagnóstico confirma credenciais locais, sem garantir cota ou acesso efetivo.
Sem os dois disponíveis, informe a limitação e mantenha a revisão independente pendente.
Revisão concluída não significa ausência de achados, nem autorização de publicação.
Arquivos `AGENTS.md`/`CLAUDE.md` existentes continuam protegidos: incorpore as versões
`*.ia-kit.md` geradas para receber a nova regra.

Guia: [Claude + Codex](nucleo/docs/claude-codex.md), instalado em
`docs/ia-kit/claude-codex.md`. A integração usa o plugin original, sem copiá-lo para o kit.
A instalação externa do plugin é independente da desinstalação do kit.

## Grafo do código (Understand-Anything, opcional)

O plugin [Understand-Anything](https://github.com/KnowifyLab/Understand-Anything) monta um grafo
do projeto para explorar num painel e fazer perguntas. Use para entrar num projeto novo ou
explicar um fluxo de negócio.

```bash
make instalar-plugin-understand   # só neste projeto; depois /reload-plugins e /understand
```

A primeira análise gasta muitos tokens: comece por uma pasta. Deixe o `autoUpdate` desligado.
O kit ignora `.ua/` no Git. Guia: [Understand-Anything](nucleo/docs/understand-anything.md),
instalado em `docs/ia-kit/understand-anything.md`.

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
   | `nucleo/claude/hooks/gatilho_skills.py`, `stacks/<s>/gatilhos.json` | `.claude/hooks/ia-kit/` |
   | `nucleo/scripts/` | `scripts/ia-kit/` |
   | `nucleo/makefile/ia-kit.mk` | `ia-kit.mk` |
   | `stacks/<s>/ia-kit.conf` | `.ia-kit.conf` |
   | `nucleo/docs/claude-codex.md`, `nucleo/docs/understand-anything.md` | `docs/ia-kit/` |
   | `VERSION` | `.ia-kit-versao` |

4. **Antes de mudar um arquivo existente, copia-o** para
   `.ia-kit-backup/NNNN-<data>/arquivos/` e anota no `MANIFESTO` (criado ou alterado,
   com a soma do conteúdo novo).
5. **`.claude/settings.json`:** registra o hook (`PostToolUse` em Edit|Write|MultiEdit e
   `PreToolUse` em Bash e diagnóstico da dupla em `SessionStart`). Junta ao JSON existente: preserva as outras chaves e os outros
   hooks, não duplica. Arquivo inválido: avisa e não mexe. `--sem-hooks` pula este passo.
6. **Makefile:** nunca o substitui. Acrescenta `include ia-kit.mk` se a linha falta.
   Sem Makefile, cria um com essa linha.
7. **.gitignore:** acrescenta `.ia-kit-backup/` e `.claude/ia-kit-gatilhos.log`. Se `.claude/`
   está ignorado, troca a linha por `.claude/*` e acrescenta `!.claude/rules/`,
   `!.claude/skills/`, `!.claude/hooks/` e `!.claude/settings.json`. O git não reinclui
   filhos de um diretório ignorado inteiro; por isso a troca. O resto de `.claude/`
   (por exemplo `settings.local.json`) continua ignorado.
8. Grava a versão e a stack em `.ia-kit-versao`.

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
- `.claude/settings.json`: sem mudança sua, volta ao original byte a byte (ou some, se o
  kit o criou). Com mudança sua, o instalador tira só as entradas do kit e mantém o resto.
- O log `.claude/ia-kit-gatilhos.log` fica: é a sua medição. Apague-o à mão se quiser.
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
| `AUDIT_CMDS` | scanners de `make auditoria-seguranca`: `pasta:comando` separados por `;` |
| `IMPECCABLE_DETECT` | `1` liga o detector opcional da skill `design-ui-impecavel` (padrão `0`) |

Um domínio com mais de `LIMITE_DOMINIO` arquivos de teste não roda inteiro: a Camada 2
roda só os testes espelho dos módulos mudados e os testes alterados.

## Gatilhos e medição

O hook `.claude/hooks/ia-kit/gatilho_skills.py` lê o evento do Claude Code e lembra a skill:

| Evento | Quando lembra | Exemplo |
|---|---|---|
| editou um arquivo (`PostToolUse`) | o caminho casa um glob do `gatilhos.json`; uma vez por sessão por entrada | `GATILHO: design-ui-impecavel — tocou tela, componente ou estilo (frontend/src/A.vue)` |
| arquivo novo no código | entrada com `"apenas_novo": true` e o arquivo ainda fora do git | `GATILHO: tdd-e-engenharia — criou um arquivo novo…` |
| branch nova | a branch casa `^(feat\|fix)/ev-` e não tem commits além da integração | `GATILHO: planejar-evolucao — branch de evolução nova…` |
| `git commit` (`PreToolUse`) | sempre, com as skills dos arquivos em stage | `GATILHO: revisao-seguranca-db — antes do commit: …` |

- O mapa fica em `.claude/hooks/ia-kit/gatilhos.json`. Ajuste os globs ao projeto. Cada
  entrada: `id`, `globs`, `skills`, `motivo` e, opcional, `revisores` e `apenas_novo`.
- O hook só usa a biblioteca padrão do Python, não usa rede e nunca trava a ferramenta:
  qualquer erro sai com código 0, em silêncio.
- Cada lembrete grava uma linha em `.claude/ia-kit-gatilhos.log` (data, skill, caminho).
  O log fica fora do git.
- `make uso-skills` conta os lembretes por skill e lista as skills nunca lembradas. Uma skill
  que nunca dispara pede globs melhores ou não tem lugar no fluxo.

## Rotina mensal de segurança

1. No início do mês, rode `make auditoria-seguranca` (veja antes com `DRY=1`).
   - Roda os scanners de `AUDIT_CMDS` que estão instalados. Ferramenta ausente: «pulado».
   - Busca segredos com `gitleaks --redact` ou, sem ele, com `scripts/ia-kit/buscar_segredos.py`.
     Nenhum dos dois imprime o valor do segredo.
   - Cria ou atualiza `docs/auditorias/AAAA-MM-seguranca.md`. Numa nova corrida, troca só o
     bloco dos scanners; o resto do relatório fica.
2. Abra uma sessão e invoque a skill `auditoria-seguranca-mensal` para preencher o relatório.
3. Os achados confirmados viram itens na fila.

O instalador **não cria tarefa agendada**. Para agendar, escolha uma via:

- **Claude Code:** use `/schedule` e peça uma rotina mensal que rode
  `make auditoria-seguranca` e a skill `auditoria-seguranca-mensal` neste repositório.
- **cron:** uma linha que, no dia 1, abre uma sessão não interativa com a skill. Exemplo:
  `0 8 1 * * cd /caminho/do/projeto && claude -p "Rode make auditoria-seguranca e a skill auditoria-seguranca-mensal" > /tmp/auditoria.log 2>&1`.
  Confira as permissões da sessão antes de ligar.

## Usar a skill original

As skills do kit são texto próprio, inspirado nos projetos do `NOTICE.md`. Para usar a skill
original ao lado (ou no lugar) da do kit:

```bash
npx skills add pbakaus/impeccable -a claude-code             # skills CLI
npx skills add cloudflare/security-audit-skill -a claude-code
npx skills add mattpocock/skills -a claude-code
```

- Se o projeto publica um marketplace de plugins, também dá: `/plugin marketplace add
  <dono>/<repo>` e depois `/plugin install <plugin>@<marketplace>`.
- **Fixe um commit.** Uma skill de terceiros muda sem aviso. Clone o repositório, faça
  `git checkout <sha>` de uma versão lida por você e copie a pasta da skill para
  `.claude/skills/`. Leia o diff antes de cada atualização.
- As regras do seu projeto (`AGENTS.md`, rules, tokens) vencem sempre a skill de terceiros.

## Novidades da 0.4.0

- Plugin opcional Understand-Anything 2.9.8 fixado por commit: `make instalar-plugin-understand`
  ou `--com-plugin-understand`. Guia instalado em `docs/ia-kit/understand-anything.md`.
- Plugin pendente não corta mais o resumo do instalador; a saída continua diferente de zero.
- Detalhe completo: `CHANGELOG.md`.

## Novidades da 0.3.0

- Claude constrói; Codex/GPT revisa, com `make ia-status` e `make revisao-ia`.
- Plugin oficial por projeto, com versão fixada e instalação opcional.
- Tutorial instalado, diagnóstico no início da sessão e revisão sem escrita.
- Os gatilhos e as sete skills da versão 0.2.0 continuam disponíveis.
- Detalhe completo: `CHANGELOG.md`.

## Novidades da 0.2.0

- Três skills novas: `design-ui-impecavel`, `auditoria-seguranca-mensal`, `tdd-e-engenharia`.
- `planejar-evolucao` e `revisao-seguranca-db` revistas.
- Hook dos gatilhos registrado por padrão (`--sem-hooks` para não registrar).
- `make auditoria-seguranca` e `make uso-skills`.
- Detalhe completo: `CHANGELOG.md`.

## Testar o kit

```bash
bash testes/test_instalar.sh
python3 -m unittest nucleo/scripts/test_dominios_alterados.py
python3 -m unittest discover -s testes -p 'test_*.py'
shellcheck instalar.sh nucleo/scripts/*.sh testes/*.sh
```

## Estrutura

```text
instalar.sh            instalador
nucleo/                comum a todas as stacks (AGENTS, CLAUDE, skills, hook, scripts, ia-kit.mk)
stacks/<stack>/        ia-kit.conf, gatilhos.json e .claude/rules da stack
instalador/            apoio do instalador (junta os hooks no settings.json); não vai ao projeto
testes/                testes do instalador, do hook e dos scripts
```
