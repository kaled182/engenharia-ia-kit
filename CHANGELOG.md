# Changelog

Formato: uma seção por versão, da mais nova à mais velha.

## 0.4.0 — 2026-12-15

- Plugin opcional [Understand-Anything](https://github.com/KnowifyLab/Understand-Anything)
  (MIT), release 2.9.8 fixada no commit `b861852dda79273bd9d2e01c3160d42e2df510d2`:
  `make instalar-plugin-understand` ou `instalar.sh --com-plugin-understand`, só no projeto.
  As releases 2.10.x (15/12, com envio do grafo à nuvem) ficam de fora até terem duas semanas.
- Hooks do plugin lidos nesse commit: só agem com `autoUpdate` ligado no `.ua/config.json`
  (desligado por padrão); sem telemetria. O guia manda deixá-lo desligado.
- Guia instalado em `docs/ia-kit/understand-anything.md`. O `.gitignore` recebe `.ua/` e
  `.understand-anything/`.
- `dupla_ia.py instalar-plugin --plugin codex|understand`: o mesmo instalador verificado
  (origem e commit no marketplace, versão ativa no projeto) serve aos dois plugins.
- Correção (P3 da 0.3.0): plugin pendente não corta o resumo do `instalar.sh` pelo `set -e`;
  a saída continua diferente de zero.

## 0.3.0 — 2026-12-06

- Dupla padrão: Claude implementa e corrige; Codex/GPT revisa somente em leitura.
- `make ia-status` e hook `SessionStart`: estado dos logins sem expor credenciais.
- `make revisao-ia [BASE=<ref>]`: cobre commits e alterações locais separadamente,
  usando o provedor OpenAI sem mudar a configuração persistente do Codex.
- Plugin oficial `openai/codex-plugin-cc`, versão 1.0.6 fixada por commit:
  `make instalar-plugin-codex` ou `instalar.sh --com-plugin-codex`, só no projeto.
- Guia instalado em `docs/ia-kit/claude-codex.md`, com uso, limites e solução de problemas.
- O kit não ativa o review gate de Stop, não faz login e não instala os CLIs.
  Revisão concluída não significa ausência de achados nem autorização de publicação.
- A base da revisão segue a ordem da Camada 2 (`origin/<ramo>` antes de `<ramo>`): commits
  locais sem push entram na revisão. Ramo configurado e ausente é erro, sem desvio para
  `main`. O `.ia-kit.conf` aceita aspas simples e valores sem aspas; o `BASE_CMD` nunca é
  executado pela revisão (aviso para usar `BASE=`).

## 0.2.0 — 2026-12-06

### Novo

- Skill `design-ui-impecavel`: regra zero (os tokens do projeto mandam), fundamentos,
  estados, responsivo, foco, movimento, crítica P0–P3 e rotina de auditoria. Checklist de
  padrões amadores em `references/checklist.md`. Detector opcional
  (`IMPECCABLE_DETECT="1"`).
- Skill `auditoria-seguranca-mensal`: reconhecimento, caça guiada por cobertura (19 classes),
  achado só com rastro fonte → sumidouro, verificação por outro agente, severidade
  probabilidade × impacto, reforço ≠ vulnerabilidade. Modelo do relatório mensal.
- Skill `tdd-e-engenharia`: vermelho → verde → refatorar, bug com teste que reproduz,
  fatias verticais, escada da menor mudança, atalhos marcados, erros explícitos,
  autorrevisão em dois eixos.
- Hook `.claude/hooks/ia-kit/gatilho_skills.py`: lembra a skill (`GATILHO:`) ao editar um
  arquivo da área e antes do `git commit`. Mapa por stack em `gatilhos.json`. Registra cada
  lembrete em `.claude/ia-kit-gatilhos.log`. Nunca trava a ferramenta.
- O instalador registra o hook no `.claude/settings.json` por padrão (junta o JSON, preserva
  os outros hooks, sem duplicar). Opção `--sem-hooks` para não registrar.
- `make auditoria-seguranca [MES=AAAA-MM] [DRY=1]`: scanners da stack (`AUDIT_CMDS`),
  segredos por `gitleaks --redact` ou por `buscar_segredos.py`, relatório em
  `docs/auditorias/AAAA-MM-seguranca.md`.
- `make uso-skills`: lembretes por skill e skills nunca lembradas.
- `NOTICE.md` com os créditos dos projetos que inspiraram as skills.

### Mudou

- `planejar-evolucao`: escada «já existe?», perguntas antes do desenho, fatia vertical como
  unidade do plano, teste de cada fatia definido no plano.
- `revisao-seguranca-db`: seção de autenticação e API; achado com rastro completo,
  verificador ≠ quem achou, severidade probabilidade × impacto, reforço ≠ vulnerabilidade.
- `AGENTS.md`: tabela «momento do fluxo → skill obrigatória» e a regra «siga o `GATILHO:`».
- `.gitignore`: ignora `.claude/ia-kit-gatilhos.log`. Com `.claude/` ignorado, reinclui
  também `.claude/hooks/` e `.claude/settings.json`.
- `--desinstalar`: se você mudou o `.claude/settings.json` depois da instalação, tira só as
  entradas do kit e mantém as suas.

## 0.1.0

- Primeira versão: `AGENTS.md` universal, `CLAUDE.md` mínimo, rules por stack
  (`fastapi-vue`, `django-vue`, `rails`, `generico`), skills `planejar-evolucao`,
  `revisao-seguranca-db`, `portao-deploy`, `arquivar-docs`.
- Validação em 3 camadas: `make check-commit`, `make test-changed`, skill `portao-deploy`.
- Instalador com backup e manifesto, `--dry-run`, `--forcar`, `--desinstalar`, idempotente,
  `*.ia-kit.md` ao lado de `CLAUDE.md`/`AGENTS.md` existentes.
