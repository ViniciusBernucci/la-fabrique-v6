# Benchmark da Le Fabrique

**Gerado em UTC:** 2026-11-26T21:09:26+00:00  
**Execuções iniciadas:** 3  
**Finalizadas:** 1  
**Com falha:** 0  
**Com cobrança API efetivamente informada:** 0  
**Total cobrado por API informado (USD):** 0.000000  

> Atenção: valores sem medição são N/D; a soma acima cobre somente custos informados e NÃO é o custo total da fábrica. Custos de assinaturas CLI não são custos unitários por tarefa.

| Run | Issue | Agente | Etapa | Duração (s) | Resultado | API faturada (USD) | Tokens entrada/saída |
|---|---|---|---|---:|---|---:|---|
| LF-20261126T200305-bec59ed0 |  | Intake | publicar-ficharios | N/D | EM ANDAMENTO | N/D | N/D |
| LF-20261126T204705-bdd02dfe |  | Maestro | publicar-ficharios | 780.0 | BLOCKED | N/D | N/D |
| LF-20261126T210710-94e8536f |  | Maestro | resync-e-ficharios | N/D | EM ANDAMENTO | N/D | N/D |

## Comparação por agente, provedor e modelo

| Agente | Provedor | Modelo | Runs | Falhas | Tempo médio (s) | Cobrança API informada (USD) | Amostras com custo | Tokens entrada/saída medidos |
|---|---|---|---:|---:|---:|---:|---:|---|
| Intake | OpenAI | N/D | 1 | 0 | N/D | 0.000000 | 0/1 | N/D |
| Maestro | Anthropic | claude-opus-5 | 2 | 0 | 780.0 | 0.000000 | 0/2 | N/D |

### Como interpretar
- **N/D significa ausência de medição**, não custo zero.
- Compare tarefas equivalentes; risco, escopo e retrabalho afetam a média.
- Custo estimado e rateio de assinatura ficam no CSV por execução, separados da cobrança API real.
- Não inferir custo por tarefa a partir dos anéis de uso do Maestri.

