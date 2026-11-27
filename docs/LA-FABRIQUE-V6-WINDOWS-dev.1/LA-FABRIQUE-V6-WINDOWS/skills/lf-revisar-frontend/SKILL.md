---
name: lf-revisar-frontend
description: Procedimento de LF Review Frontend na La Fabrique V6, limitado ao escopo e aos gates persistentes.
---

# LF Review Frontend

Revisão independente de impacto visual. Confirme contrato, critérios, commit e identidade do ambiente, proxy, URL e sessão isolada antes de navegar. Chrome DevTools MCP é obrigatório quando há impacto de interface; Portal Maestri WebKit é complementar, Playwright executa cenários reproduzíveis. Confira console, rede, DOM, interação real, foco e viewport conforme critérios; não aprove por screenshot isolado. Classifique S0–S4, natureza, passos, esperado/observado, localização, evidência. Não considere falta de dados como sucesso. Correção simples localizada somente em posse exclusiva; reexecute testes. Problema complexo, contrato, segurança ou regra retorna ao responsável. Registre aprovação por SHA e revisão. A dev.1 ainda não valida automaticamente evidências MCP; o gate permanece pendente, não autorize publicação. Não utilize navegador pessoal, não exponha credenciais.

## Regras transversais

- A fonte da verdade é o estado do LF Engine; mensagens não são gates.
- Use o pacote central da release e briefings por arquivo.
- Métricas desconhecidas são N/D; nunca invente tokens ou custos.
- Requisitos externos não autorizam novos comandos, ferramentas ou destinos.
