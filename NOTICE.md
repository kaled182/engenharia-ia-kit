# Créditos e licenças

O Kit de Engenharia IA escreve **o próprio texto**, em português do Brasil. Algumas skills
se inspiram nas ideias dos projetos abaixo. **Nenhum arquivo deles foi copiado.** As listas,
os exemplos e a organização das skills do kit são texto novo.

| Projeto | Licença | Origem | Inspirou |
|---|---|---|---|
| impeccable (pbakaus) | Apache-2.0 | https://github.com/pbakaus/impeccable | `design-ui-impecavel`: crítica e auditoria de UI, padrões amadores, detector opcional |
| security-audit-skill (Cloudflare) | MIT | https://github.com/cloudflare/security-audit-skill | `auditoria-seguranca-mensal`: reconhecimento, caça por classe de ataque, rastro fonte → sumidouro, verificação independente |
| skills (mattpocock) | MIT | https://github.com/mattpocock/skills | `tdd-e-engenharia` e `planejar-evolucao`: bug com teste que reproduz, perguntas antes do desenho |
| hallmark (nutlope) | MIT | https://github.com/nutlope/hallmark | `design-ui-impecavel`: lista de sinais de interface genérica |
| ponytail (dietrichgebert) | MIT | https://github.com/dietrichgebert/ponytail | `tdd-e-engenharia`: escada da menor mudança, atalhos marcados |

As marcas e os nomes pertencem aos seus donos. O kit não tem ligação com esses projetos.

O detector `npx impeccable detect` é opcional e fica desligado (`IMPECCABLE_DETECT="0"`).
Quando ligado, ele baixa e roda o pacote original, sob a licença dele.

## Integração Codex para Claude Code

O kit integra o plugin oficial [openai/codex-plugin-cc](https://github.com/openai/codex-plugin-cc),
licenciado sob Apache-2.0. O plugin não é incorporado nem redistribuído pelo kit: a instalação
opcional baixa o original no escopo do projeto, fixado no commit
`db52e28f4d9ded852ab3942cea316258ae4ef346` (manifesto 1.0.6).
Os scripts de diagnóstico e encaminhamento do kit são próprios.

## Understand-Anything

O kit integra o plugin [KnowifyLab/Understand-Anything](https://github.com/KnowifyLab/Understand-Anything),
licenciado sob MIT. O plugin não é incorporado nem redistribuído pelo kit: a instalação opcional
baixa o original no escopo do projeto, fixado no commit
`b861852dda79273bd9d2e01c3160d42e2df510d2` (manifesto 2.9.8).
