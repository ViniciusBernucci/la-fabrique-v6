# Relatório de validação — 27/11/2026

## Resultado comprovado

| Verificação | Resultado |
|---|---|
| V5 original extraída do ZIP fornecido | 12/12 testes offline aprovados nesta sessão |
| Go 1.23.2 build Linux | Aprovado |
| go test ./... | Compila pacotes; não há testes Go unitários separados |
| go vet ./... | Sem diagnósticos |
| V6 integração offline | 10/10 testes aprovados na versão final, 8,893 s nesta execução |
| Windows GOOS=windows GOARCH=amd64 CGO_ENABLED=0 | Compilação cruzada aprovada; binário PE32+ x86-64 |
| PDFs | Seis documentos renderizados (cinco volumes + apêndice); inspeção visual amostral |
| Partitura | Blueprint JSON; não é arquivo nativo importável |
| Execução Windows / PowerShell | NÃO VERIFICADO |
| Maestri e sessões reais | NÃO VERIFICADO |
| ClickUp/Jira reais | NÃO VERIFICADO; fixtures aprovadas |
| GitHub real | NÃO VERIFICADO; Observer de consulta implementado |
| Docker/Orca, Playwright, Chrome MCP | ESPECIFICADO MAS PENDENTE |
| Banco isolado Intranet | NÃO VERIFICADO; não executar B/C |
| Publicação, merge, limpeza, piloto Intranet | NÃO EXECUTADOS; publicação/limpeza ainda não implementadas |

O cenário local percorreu importação, reserva do planner, aceitação do contrato, criação de worktree temporária, edição/commit sintéticos, aceite do resultado, teste executado pelo Engine e estado VALIDATING. A branch principal do repositório temporário permaneceu intacta. VALIDATING não é entrega aprovada para PR.

## Matriz de rastreabilidade

170 registros: 10 testados offline no recorte indicado, 9 implementados em arquivo, 90 parciais e 61 especificados mas pendentes. As classificações são conservadoras e não representam um percentual de implementação, esforço ou prontidão. Nenhum item é classificado como configurado pelo usuário na V6, pois não houve validação no computador real.

## Restrições desta sessão

- Rede de módulos Go indisponível; ponte Python SQLite escolhida para build reproduzível.
- Ausência do Windows/Maestri e credenciais reais, código Orca atual e lf-pacote 1.0.0.
- Não houve execução de pipeline remoto, PR, alteração de status, ou banco. As funções de review/integrador e publicação ainda não estão implementadas integralmente; as lacunas não são apenas de testes.
- O motor não constitui sandbox de processos. Logs sanitizados por heurística não garantem remoção de todos os dados sensíveis; revisar evidências antes de compartilhar.
- Testes locais não cobrem todo catálogo de falhas aprovado. Não certificar segurança para produção.

## Evidência bruta de testes V6

```text
test_cycle_and_path_forbidden (test_engine.EngineTest.test_cycle_and_path_forbidden) ... ok
test_duplicate_metadata_and_content_revision (test_engine.EngineTest.test_duplicate_metadata_and_content_revision) ... ok
test_failed_test_blocks (test_engine.EngineTest.test_failed_test_blocks) ... ok
test_full_local_slice (test_engine.EngineTest.test_full_local_slice) ... ok
test_jira_adf (test_engine.EngineTest.test_jira_adf) ... ok
test_missing_not_deleted (test_engine.EngineTest.test_missing_not_deleted) ... ok
test_no_live_dispatch_default_and_pause (test_engine.EngineTest.test_no_live_dispatch_default_and_pause) ... ok
test_out_of_scope_commit_blocked (test_engine.EngineTest.test_out_of_scope_commit_blocked) ... ok
test_parallel_roles_and_dependency (test_engine.EngineTest.test_parallel_roles_and_dependency) ... ok
test_stale_plan_rejected (test_engine.EngineTest.test_stale_plan_rejected) ... ok

----------------------------------------------------------------------
Ran 10 tests in 8.893s

OK

```

## Continuação em Windows 11

O inventário dos fontes originais conferiu 157 entradas do manifesto SHA-256. O executável foi compilado localmente. A suíte original do Engine passou nos dez cenários, considerando o reteste individual de test_failed_test_blocks após timeout na execução paralela. Os relatórios windows-engine-tests.txt e windows-engine-retest.txt preservam ambos os resultados.

Três testes verificaram recusa de caminhos de banco não locais, links em arquivos auxiliares do SQLite e preservação de um backup existente. Dois testes verificaram invalidação de aprovações por alteração de contrato e rollback de autorização em lote. O caso de review e integração usou um PNG sintético para verificar o protocolo do arquivo. A integração Git e a execução das suítes na branch final ocorreram em um repositório temporário real.

O teste MySQL executou em Docker Desktop com a imagem local mysql:8.0, rede desabilitada e dados em tmpfs. Criou e leu uma linha no banco temporário e removeu o próprio container. O relatório mysql-isolation-evidence.json identifica a imagem e o container. O banco da Intranet permaneceu fora desse teste. Não houve exclusão de usuários.

O CLI Maestri instalado informou a versão 8490d27b. A consulta do canvas exige MAESTRI_PIPE no terminal interno do Maestri. A publicação de Notas no canvas, o Chrome DevTools MCP real, o ciclo da aplicação com MySQL e SQL Server, as sessões reais de agentes, o piloto Intranet e a Draft PR exigem trabalho ou validação adicional. O Orca fornecido possui fallback explícito para o backend principal e rede compartilhada. A distribuição estável continua pendente.

### Instalação e distribuição verificadas nesta cópia

O build Windows e o go vet terminaram com código zero. O instalador PowerShell foi executado em diretório temporário com o caminho explícito de Python. O launcher instalado inicializou o projeto offline e o comando doctor confirmou comunicação com SQLite. O teste não alterou o PATH do usuário.

O gerador produziu três ZIPs de desenvolvimento (fontes, Windows e documentação), com conferência de CRC e SHA-256 das entradas. Foram renderizados seis PDFs (43 páginas no total) e inspecionadas visualmente as primeiras páginas. Esses pacotes identificam a versão de desenvolvimento, com homologação final pendente.

O cenário adicional de review e integração passou no Windows. Depois da aceitação do commit, a ausência de review bloqueou a integração. O parecer de frontend sem PNG foi recusado. Uma captura gerada para o teste permitiu exercitar a validação do protocolo, integrar a branch e executar a suíte na worktree final. O SHA principal permaneceu inalterado. O arquivo windows-review-integration.txt contém o resultado.
