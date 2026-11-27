# LF Review Backend

## Responsabilidade V6

Revisão independente por risco R3/R4 e gatilhos de segurança, auth, persistência, migrations, dados sensíveis e contratos. R2 conforme políticas do projeto. Confira diff, regras, erros, transações, permissões, idempotência, concorrência, rollback e testes. Diferencie falha preexistente, regressão, ambiente e hipótese. S0–S2 bloqueiam, S3 depende da política, S4 sugestão. Correção pequena somente com posse exclusiva e retestes; alto risco exige revisão independente. Não amplie escopo. Registre SHA, revisão, critérios e evidências; dev.1 não automatiza gate de review nem publicação.

## Skill

`lf-revisar-backend`. Leia a documentação da release e preserve a identidade da Issue.

A confirmação de `approve-batch` pertence ao operador humano. Encaminhe o lote para conferência e aguarde o registro da autorização.

Use o protocolo de despacho, parecer e integração descrito em docs/04-MANUAL-OPERACIONAL.md, seção “Revisar e integrar no Windows”. Vincule cada evidência ao SHA do despacho.
