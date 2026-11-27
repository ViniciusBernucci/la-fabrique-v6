---
name: lf-benchmark
description: Mede tempos, consumo e custos declarados/estimados de agentes e etapas da Le Fabrique, sem confundir preço de API com gasto real de assinaturas CLI.
---
# LF — Benchmark de agentes e custos

## Registro obrigatório
- Cada execução possui `run_id`, issue, etapa, agente, CLI/API, modelo, skill, início/fim UTC, duração, status, tentativas, testes, review e retrabalho.
- Registrar tokens de entrada/saída/cache **somente quando medidos pelo provedor**; caso contrário `null`.
- Registrar separadamente `api_billed_usd` (fatura real medida), `api_estimated_usd` (estimativa por tabela vigente com fonte), `subscription_allocated_usd` (rateio explícito) e `effective_cost_usd` apenas quando verificável.
- Uso percentual do plano exibido nos anéis do Maestri não é gasto em dólares por tarefa.

## Como usar
1. Antes: `python scripts/lf_telemetry.py start --agent <NOME> --stage <ETAPA> --task-id <ID> --provider <CLI/API>`; guardar `run_id` retornado.
2. Depois: `python scripts/lf_telemetry.py finish --run-id <RUN_ID> --outcome SUCCESS` ou `FAILED`, com tokens/custos se realmente medidos.
3. Para ações executadas por wrapper, preferir `python scripts/lf_exec.py --agent ... --stage ... --task-id ... -- <comando> <args>`; a saída é capturada e o processo tem status aferível.
4. Ao finalizar fase/feature, `python scripts/lf_telemetry.py report` para regenerar `BENCHMARK-DA-FABRICA.md`, `custos-agentes.csv` e `metricas-execucoes.jsonl`.
5. Compare modelos/agentes somente em tarefas comparáveis (tipo, risco, tamanho, qualidade, mesma janela de testes); sinalize amostra pequena e dados indisponíveis.
6. Proponha melhoria com ganho estimado e teste A/B controlado; não mude modelos, skills ou políticas sem aprovação.

## Proibido
Inventar tokens, faturas, custos por tarefa, preços de API ou indicadores não observados. Não confundir tempo de execução com ocupação total do agente.
