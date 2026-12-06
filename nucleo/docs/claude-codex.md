# Claude constrói; Codex/GPT revisa

## Regra padrão

Com os dois CLIs autenticados **no mesmo ambiente**, Claude implementa e corrige;
Codex/GPT revisa somente em leitura. O `AGENTS.md` define os papéis e o `CLAUDE.md`
o importa. O hook `SessionStart` lembra a regra ao iniciar ou retomar o Claude.

`make ia-status` consulta `claude auth status` e `codex login status` com limite de
tempo e mostra apenas os estados. Não imprime identidades nem credenciais. Credenciais
detectadas não comprovam conexão, saldo, cota ou acesso efetivo ao modelo.

O detector não abre outra sessão nem transfere a conversa automaticamente. Se o trabalho
começar no GPT/Codex com a dupla disponível, encaminhe a implementação ao Claude e
mantenha GPT como revisor. Pedido explícito do responsável pode mudar os papéis.

## Preparar uma vez por máquina e projeto

1. Instale e autentique Claude Code e Codex pelos instaladores oficiais.
   O plugin requer Node.js 18.18 ou posterior. O kit não instala os CLIs.
2. Na pasta do projeto, confira `make ia-status`. Os logins precisam funcionar no ambiente
   onde Claude roda: Windows, WSL, contêiner e servidor SSH podem ter sessões diferentes.
3. Execute `make instalar-plugin-codex`. Alternativamente:
   ```bash
   ./engenharia-ia-kit/instalar.sh ~/projetos/meu-app --stack fastapi-vue --com-plugin-codex
   ```
   O plugin oficial `openai/codex-plugin-cc` está fixado no commit
   `db52e28f4d9ded852ab3942cea316258ae4ef346` (manifesto 1.0.6), com escopo `project`.
   Uma configuração existente com outra origem não é substituída silenciosamente.
   Reveja o diff do `.claude/settings.json` e confie no projeto após conferi-lo.
4. Dentro do Claude Code:
   ```text
   /reload-plugins
   /codex:setup
   ```
   Se faltar login do Codex, execute `codex login` no terminal desse ambiente.
   Cada colaborador instala o plugin no próprio ambiente; versionar a configuração
   não baixa os arquivos por si só.

Não existe uma senha compartilhada. O plugin utiliza o Codex local e sua autenticação.
O uso da API e os limites da assinatura seguem a conta escolhida.

## Rotina de uma entrega

1. Abra Claude na pasta do projeto. Rode `make ia-status` se o aviso inicial não aparecer.
2. Claude implementa e executa as verificações das áreas tocadas.
3. Antes de concluir, Claude encaminha a revisão pelo terminal:
   ```bash
   make revisao-ia
   make revisao-ia BASE=origin/main  # para fixar outra base
   ```
4. Codex/GPT revisa. Claude analisa os achados, corrige os confirmados e repete os testes
   afetados. Faça no máximo uma nova revisão após correções; riscos remanescentes
   ficam registrados para decisão, sem repetição sem fim.
5. A entrega informa escopo, base, testes e pendências. Commit, push, merge e deploy
   continuam seguindo as permissões do projeto.

O comando do kit cobre **commits desde a base e alterações locais**, quando ambos
existem, em chamadas separadas. A base vem de `BASE`, depois de
`BRANCH_INTEGRACAO` em `.ia-kit.conf`, depois de `origin/main` ou `main`.
Uma base explícita inexistente falha com aviso, sem escolher outra silenciosamente.

O encaminhamento usa o CLI oficial com `--sandbox read-only`,
`--ask-for-approval never` e provedor `openai`, sem mudar a configuração persistente.
Não fixa um modelo antigo: utiliza o modelo de revisão configurado no Codex, que precisa
ser compatível com esse provedor. Endpoints ou gateways personalizados continuam
respeitados pelo Codex: o responsável deve conferir se o destino e o modelo são de fato
GPT/OpenAI. O diagnóstico de login não comprova isso. Se o acesso falhar, a revisão
fica pendente.

**Código de saída zero significa execução concluída, não aprovação.**
Os achados exigem análise. Não use esse retorno para autorizar merge ou publicação.
Revisão em leitura também pode executar ferramentas de análise; não use segredos
ou dados reais de clientes no material de teste.

## Comandos do plugin dentro do Claude

| Objetivo | Comando |
|---|---|
| Revisar mudanças ainda não commitadas | `/codex:review --wait --scope working-tree` |
| Revisar commits em relação à base | `/codex:review --background --base main` |
| Acompanhar / ler o resultado completo | `/codex:status` / `/codex:result` |
| Cancelar o trabalho | `/codex:cancel` |
| Questionar uma decisão ou risco | `/codex:adversarial-review --background <foco>` |

`/codex:review --base main` não inclui mudanças locais. Sem alvo explícito, o modo
automático do plugin escolhe alterações locais quando há arquivos modificados; caso
contrário, escolhe a branch. Para cobrir ambos, prefira `make revisao-ia`.

`/codex:review` exige acionamento pelo usuário no plugin inspecionado. O comando de
terminal do kit permite ao próprio Claude encaminhar a revisão e funciona também sem
o plugin instalado. Ambos usam o mesmo Codex local.
`/codex:rescue` e `/codex:transfer` mudam a divisão de trabalho; use quando solicitado.

## Quando algo faltar

- **Só Claude disponível:** pode implementar; registre a revisão GPT como pendente.
- **Só Codex disponível:** informe que a dupla não está ativa. Não apresente autorrevisão
  como revisão por outro construtor. Encaminhe a construção ao Claude quando disponível
  ou siga uma exceção explícita do responsável.
- **Erro ou login não confirmado:** confira os comandos de status e o ambiente;
  autentique-se e tente novamente. Não leia tokens para adivinhar o estado.
- **Claude já aberto:** recarregue os plugins e abra nova sessão. `--sem-hooks` desativa
  os lembretes; os comandos continuam disponíveis.
- **AGENTS.md/CLAUDE.md existentes:** incorpore as versões `*.ia-kit.md` geradas ao lado
  antes de esperar o novo comportamento. O instalador preserva seus arquivos.
- **Remoção:** `--desinstalar` retira arquivos e hooks do kit. A instalação externa é
  independente: `claude plugin uninstall codex@openai-codex --scope project`.
  Remova o marketplace somente se nenhum outro plugin o utilizar.
- **Atualização:** leia o diff upstream e atualize o commit fixado no kit. Uma origem
  diferente já configurada exige conciliação explícita.

O kit não ativa o `Stop` review gate. O plugin permite
`/codex:setup --enable-review-gate`, mas pode bloquear a conclusão e repetir revisões
consumindo a cota. Use somente numa sessão monitorada e desligue com
`/codex:setup --disable-review-gate`. O padrão é revisar ao fechar a entrega.

## Fontes verificadas em 6 de dezembro de 2026

- [Plugin oficial](https://github.com/openai/codex-plugin-cc)
- [Review na versão fixada](https://github.com/openai/codex-plugin-cc/blob/db52e28f4d9ded852ab3942cea316258ae4ef346/plugins/codex/commands/review.md)
- [Claude: plugins por projeto](https://code.claude.com/docs/en/plugins/cli-reference)
- [Claude: instalação por repositório](https://code.claude.com/docs/en/plugins/org#require-plugins-per-repository)
- [Claude: referência do CLI](https://code.claude.com/docs/en/cli-reference)
- [Codex: referência do CLI](https://developers.openai.com/codex/cli/reference/)
