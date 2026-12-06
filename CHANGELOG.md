# Changelog

Formato: uma seção por versão, da mais nova à mais velha.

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
