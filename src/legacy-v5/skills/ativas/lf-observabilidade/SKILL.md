---
name: lf-observabilidade
description: Registra falhas, exceções e ações corretivas da Le Fabrique durante o fluxo Maestri; preserva retornos e evidências em arquivos persistentes.
---
# LF — Observabilidade e erros

## Quando usar
Em toda falha de script, CLI, Git, testes, review, MCP, ClickUp, comunicação entre agentes e retorno de processo inesperado; e no fechamento de execução.

## Procedimento
1. Capturar UTC, issue_id, run_id, agent, stage, command/operation, exit_code, stdout/stderr quando disponíveis, evidências e efeito no fluxo.
2. Executar `python scripts/lf_telemetry.py event --level ERROR --agent <NOME> --stage <ETAPA> --task-id <ID> --message <MENSAGEM>` com parâmetros corretos; se o script falhar, conservar log bruto local e sinalizar.
3. Registrar em `erros.jsonl` a causa confirmada ou `causa_desconhecida`; hipótese separada de causa confirmada. Não inventar RCA.
4. Nunca armazenar tokens, senhas, dumps, PII ou comandos secretos; aplicar redaction e limitar saídas.
5. Gerar `ERROS-DA-FABRICA.md` com ID do erro, etapa, impacto, estado, retentativas e correções propostas; manter evento original append-only.
6. Em recorrência, abrir item de melhoria em `melhorias/MELHORIAS-PENDENTES.md`, com causa e teste de regressão sugerido. Não alterar arquitetura automaticamente.

## Critérios
Não esconder falhas; não marcar sucesso antes de verificar exit code ou evidência Git. Logs não substituem métricas de custo.
