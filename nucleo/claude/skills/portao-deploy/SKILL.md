---
name: portao-deploy
description: Camada 3 da validação, o portão antes do deploy. Use quando o responsável manda implantar, publicar, subir, fazer deploy, release ou "manda para produção", e antes de qualquer comando de deploy. Não use para push: a palavra de deploy não autoriza push.
---

# Portão do deploy (Camada 3)

> ⚠️ Deploy só com a palavra do responsável. Push só com a palavra de push.
> Uma não vale pela outra (`AGENTS.md` §5).

## 1. Listar o que vai

1. Confirme a árvore limpa: `git status`.
2. Descubra o SHA em produção (`<sha-prod>`).
3. Confirme que o HEAD contém a produção: `git merge-base --is-ancestor <sha-prod> HEAD`.
   Se falhar, integre a produção primeiro. Nunca contorne.
4. Liste os commits: `git log --oneline <sha-prod>..HEAD`.
5. Liste as migrações novas. Mais de uma? Confirme a ordem.

## 2. Testar desde produção

1. Rode os domínios tocados desde produção, com saída em arquivo:
   `make test-changed BASE=<sha-prod> > /tmp/portao.log 2>&1; echo "rc=$?"`
2. Leia o arquivo. Anote passou/falhou por domínio.
3. Muitos domínios? Parta a corrida em paralelo, um grupo de pastas por processo.
4. A suíte completa só a pedido do responsável.

## 3. Conferir a UI (se mudou)

- Abra as telas tocadas em desktop (1280 px) e celular (390 px).
- Confira tema claro e escuro, se o projeto tem os dois.
- Apague capturas e harness temporários no fim.

## 4. Implantar

- Rode o comando de deploy do projeto em background, com saída em arquivo.
- Migração nova: confirme que aplicou antes de reiniciar os workers.

## 5. Verificar a saúde

| Verificação | Meta |
|---|---|
| SHA em produção | igual ao HEAD implantado |
| Migração | versão do banco igual à última migração |
| Erros e 5xx no log desde o arranque | 0 |
| Workers e filas | todos respondem |

## 6. Limpar e registrar

1. Limpe cache de build, imagens velhas e arquivos temporários (mantenha as de reversão).
2. Registre nos itens o SHA que subiu.
3. Escreva o registro: data, SHA, migrações, erros, "sem push" se não houve push.
4. **Nunca** faça `git push` sem a palavra do responsável.
