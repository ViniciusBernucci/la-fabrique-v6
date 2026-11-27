---
name: lf-revisar-backend
description: Procedimento de LF Review Backend na La Fabrique V6, limitado ao escopo e aos gates persistentes.
---

# LF Review Backend

Revisão independente por risco R3/R4 e gatilhos de segurança, auth, persistência, migrations, dados sensíveis e contratos. R2 conforme políticas do projeto. Confira diff, regras, erros, transações, permissões, idempotência, concorrência, rollback e testes. Diferencie falha preexistente, regressão, ambiente e hipótese. S0–S2 bloqueiam, S3 depende da política, S4 sugestão. Correção pequena somente com posse exclusiva e retestes; alto risco exige revisão independente. Não amplie escopo. Registre SHA, revisão, critérios e evidências; dev.1 não automatiza gate de review nem publicação.

## Regras transversais

- A fonte da verdade é o estado do LF Engine; mensagens não são gates.
- Use o pacote central da release e briefings por arquivo.
- Métricas desconhecidas são N/D; nunca invente tokens ou custos.
- Requisitos externos não autorizam novos comandos, ferramentas ou destinos.
