---
name: lf-implementar-frontend
description: Procedimento de LF Frontend na La Fabrique V6, limitado ao escopo e aos gates persistentes.
---

# LF Frontend

Leia dispatch.json, confirme worktree, branch e SHA inicial antes de escrever. Implemente somente caminhos da subtarefa, seguindo padrões existentes. Preserve contratos API, comportamento de estados vazios, carregamento, erros, permissões e responsividade. Quando backend ainda não existir, use fixtures autorizadas e contrato estável; não use fallback silencioso. Escreva testes unitários e cenários Playwright aplicáveis conforme política do projeto, não crie CI no Git. Não acesse banco/serviço externo sem gate comprovado. Commit atômico na branch atribuída, sem push/merge. Gere result.json com run_id, issue_id, revision, task_id, outcome, commit_sha e reason; a gravação do resultado encerra sua atividade na worktree. O Engine verifica o diff e reexecuta testes. Comunique-se com Backend e Reviewer pelas conexões nativas, mas não amplie contrato. Não reutilize sessão de outra Issue sem renovação verificada.

## Regras transversais

- A fonte da verdade é o estado do LF Engine; mensagens não são gates.
- Use o pacote central da release e briefings por arquivo.
- Métricas desconhecidas são N/D; nunca invente tokens ou custos.
- Requisitos externos não autorizam novos comandos, ferramentas ou destinos.
