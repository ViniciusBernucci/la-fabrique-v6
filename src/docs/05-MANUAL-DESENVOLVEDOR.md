# Manual do desenvolvedor da fábrica

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

## Estrutura real da dev.1

```text
cmd/lf/main.go            interface CLI
internal/engine/engine.go config, contratos, sync, planning
internal/engine/tasks.go  reserva de subtarefa, aceite e retestes
internal/engine/git.go    worktree, Git gate, testes, observer
internal/engine/quality.go gate local e recuperação
internal/engine/log.go    captura limitada e sanitização
scripts/store.py         SQLite transacional
scripts/intake.py        adaptadores read-only ClickUp/Jira
scripts/clickup_v5.py    funções de leitura reaproveitadas
scripts/backup.py        SQLite backup API
installer/               scripts PowerShell
roles/ skills/ prompts/  instruções ativas V6
schemas/ templates/      formato JSON e blueprint
legacy-v5/               fonte histórica, não instalar ativa
tests/test_engine.py      integração offline temporária
```

A arquitetura alvo separa Scheduler, Dispatcher, Resource Manager, Recovery, Environment, Tests, Git, Observer, Telemetry, Maintenance e Maestri. A implementação dev.1 agrupa parte dessas funções no pacote Go `internal/engine`, com Python stdlib para SQLite. Não há driver Go externo porque o proxy de módulos estava inacessível. Essa ponte é uma decisão de implementação não prevista explicitamente e deverá ser reavaliada em release futura. O estado SQLite não pode ser modificado por agentes.

## Build local

Linux/macOS com Go 1.23 e Python 3.10+:

```bash
go test ./...
go build -o bin/lf ./cmd/lf
python3 -S -m unittest discover -s tests -v
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -o bin/lf.exe ./cmd/lf
```

Windows com Go instalado, no PowerShell:

```powershell
go test ./...
go build -o bin/lf.exe ./cmd/lf
python -S -m unittest discover -s tests -v
```

O binário distribuído Windows foi compilado em Linux; só teste de execução nativo comprova instalação. Não há CI no Git. As suítes automatizadas são locais. O projeto fonte não inclui repositório `.git`; inicialize localmente quando decidir versionar (`git init`), sem adicionar remoto automaticamente. Não versione `bin/`, SQLite, credentials ou logs.

## Modelo transacional

`issues`: estado, hashes, revisão, elegibilidade e contrato. `revisions`: snapshot original por revisão. `tasks`: definição e estado de subtarefa por revisão. `jobs`: tentativa, role, timestamps e resultado. `task_runs`: vínculo de job e subtarefa. `resources`: reserva por run. `events`: trilha de auditoria. `control`: pausa, origem e verificação concorrente. SQLite WAL e `BEGIN IMMEDIATE` serializam reservas e alterações. Índice parcial impede duas tentativas RUNNING da mesma role por projeto. Locks por worktree, path e recurso compartilhado protegem o declarado; não são sandbox OS.

O processo Go comunica JSON por stdin/stdout com Python, sem interpolar SQL. Configuração local é confiável; PRD, descrição e comentários são dados não confiáveis. Nenhum comando proveniente de PRD é executado. Arquivos operacionais JSON/Markdown são projeções, não substituem transação. A versão dev.1 não tem migrações de banco; não reutilize state.sqlite3 de uma release incompatível.

## Contrato e gates

`ValidatePlan` exige schema_version=1, Issue/revisão/source_hash, risco válido, resumo, subtarefas, paths seguros, suites cadastradas e CA cobertos. Verifica DAG e CA IDs textuais. `VerifyBases` compara SHA com base local configurada. `BeginTask` cria worktree e reserva role/recursos; `AcceptTask` verifica o resultado, o commit efetivo e delta desde início, executa testes independentes e conclui ou bloqueia. `GitGate` rejeita mudanças não commitadas, arquivos proibidos, binários/grandes sem validação e padrões básicos de segredo. Não é SAST completo nem scanner infalível. `Quality` retesta e lista gates ainda pendentes, sempre `remote_publication_allowed=false`.

## Interfaces externas e limites

ClickUp: funções de leitura API v2/v3 reaproveitadas da V5, filtro literal e ID; Jira Cloud: enhanced search `GET /rest/api/3/search/jql` com cursor, ADF original. Links Jira externos não são seguidos. Origens diferentes não se misturam na mesma base. Referência oficial: [Jira search](https://developer.atlassian.com/cloud/jira/platform/rest/v3/api-group-issue-search/). GitHub Observer consulta [REST pulls](https://docs.github.com/en/rest/pulls/pulls); confirma somente estado reportado e identidade, sem confirmação de branch remota. Maestri: `ask` por caminho, apenas planejamento e mediante verificação real. Nenhum desses endpoints foi chamado com credenciais reais neste ambiente.

## Trabalho pendente para satisfazer o escopo integral

| Frente | Critério necessário |
|---|---|
| Maestri | Help real; sessão/cwd/presets/roles, conexão, Nota, Andar, Portal, Partitura verificáveis; binding por Issue e fallback. |
| Engine | Loop contínuo com sync periódico/final; jobs de todas as etapas; heartbeat, checkpoints, recuperação limitada, priorização CORRECAO_PR; concorrência configurável; scheduler adaptativo. |
| Environment | Fonte Orca e lf-pacote atual; adaptadores Compose/processos; cache; ports; preflight e DB real comprovado; stop/destroy idempotente. |
| Qualidade | Baseline, Playwright A/B/C, login DPAPI, testes de rede/contrato, Chrome MCP, review independente e ciclos de correção; evidências por SHA final. |
| Git/integração | Branch final mono/multirepo, integração e conflitos, retestes, docs e push de SHA aprovado, criação/reutilização Draft PR, publicação idempotente; nenhuma auto-merge. |
| Observer | Confirmar commit resultante na branch remota, todas PRs; archive transactional e cleanup CAS de recursos próprios, retenção e manutenção. |
| Telemetria | Heartbeat, métricas reais das CLIs, eventos e fontes, custo contábil opcional, relatórios e benchmark por versão. |
| Instalação | Execução Windows, onboarding completo, validação de permissões, release/update/rollback, exportação/restore do projeto e Partitura nativa. |

## Validação e manutenção

Use a matriz de rastreabilidade CSV como backlog verificável, sem marcar tarefa como concluída só por existir uma skill. Antes de qualquer release, revisar segurança, testar falhas, rodar suíte offline e piloto real na Intranet sob políticas aprovadas. Requisitos V6-157, V6-159, V6-160 e V6-169 ainda não cumpridos. A dev.1 é fonte de desenvolvimento, não sistema completo. A própria La Fabrique pode ser cadastrada futuramente como projeto separado; nunca permitir que agentes alterem executável ativo ou relaxem gates unilateralmente.

## Gerar manuais e testar uma distribuição no Windows

Em um checkout limpo, compile com `go build -o bin/lf.exe ./cmd/lf` e execute `python -m unittest discover -s tests -v`. O teste de review usa uma captura sintética e valida o protocolo do arquivo. O teste MySQL é independente e requer Docker Desktop local.

Para gerar PDFs, use PowerShell 7 com ConvertFrom-Markdown e Chrome instalados. Execute `.\scripts\Build-Manuals.ps1 -OutputDir ".\build\pdf"`. Para montar os arquivos SOURCE, WINDOWS e DOCUMENTACAO, execute `python .\scripts\package_release.py --source "." --pdf-dir ".\build\pdf" --output ".\build\distribuicao"`. Escolha um diretório de saída novo. O gerador verifica novamente os hashes de cada entrada após fechar os ZIPs. A geração dos ZIPs é uma operação de build. A homologação da release depende das evidências da matriz.
