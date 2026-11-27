# Manual técnico de arquitetura e funcionamento

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

![Arquitetura-alvo da La Fabrique V6](diagrams/arquitetura.png){width=96%}


## 1. Instalação e organização

A fábrica é um produto independente e versionado, compartilhado por projetos. O estado operacional não pertence aos repositórios de produto. O projeto contém apenas seu código, testes permitidos e documentação permanente. A instalação guarda releases, configurações, worktrees, cache, backups e evidências. O Setup faz onboarding interativo, identifica repositórios e serviços e valida políticas uma vez. Não se confunde existência de configuração com instalação efetiva.

**Dev.1:** `lf project init`, `lf doctor`, configuração JSON e scripts PowerShell preparados; Windows ainda não testado. O instalador não remove V5. O launcher vincula projeto a uma release. A ponte SQLite usa Python nativo, decisão técnica motivada pela indisponibilidade de dependências Go externas neste ambiente.

**Rastreabilidade:** V6-001 a V6-006. Consulte a matriz de decisões no apêndice.

## 2. Autonomia e segurança

O usuário inicia o lote. O motor deve aceitar tarefas elegíveis sem autorização individual, aplicar gates técnicos e continuar quando uma Issue estiver bloqueada. A autonomia não amplia permissões: merge humano, sem main push, force push, alteração de status externo ou CI. Uma correção de PR tem prioridade na próxima vaga sem preempção. Falhas recuperáveis têm tentativas limitadas; depois do escalonamento, bloquear apenas o trabalho afetado. A decisão de negócio essencial não pode ser inventada.

**Dev.1:** `pause`, `resume`, `retry` antes de implementação e `recover`. Locks não são liberados por timeout ou leitura da tela. As permissões de sandbox do Maestri ainda precisam ser validadas; a mesma conta de OS pode modificar arquivos operacionais, portanto a CLI não é fronteira de segurança contra código malicioso.

**Rastreabilidade:** V6-007 a V6-014. Consulte a matriz de decisões no apêndice.

## 3. Arquitetura de agentes

Oito papéis de IA: Setup, Maestro, Tech Lead, Frontend, Backend, Review Frontend, Review Backend e Integrador. Os seis componentes determinísticos principais são Engine, Intake, Environment, Tests, Observer e Telemetry; Git e Maintenance são módulos internos. O Maestro trata exceções, não repete transições. O Setup provisiona projetos. O Tech Lead converte demanda em contrato, FE/BE implementam, reviews independentes avaliam e Integrador trata semântica/documentação. Modelos e assinaturas devem ser configuráveis. Sessões por Issue devem renovar ao mudar de tarefa; fallback preserva checkpoint sem cobrar API silenciosamente.

**Dev.1:** oito arquivos de responsabilidade e onze skills (incluindo PRD, observabilidade e benchmark), briefings por arquivo; renovação e fallback ainda não implementados. As skills antigas ficam apenas em `legacy-v5/` para auditoria.

**Rastreabilidade:** V6-015 a V6-021. Consulte a matriz de decisões no apêndice.

## 4. Intake, PRDs e contratos

![Fluxo de entrada e planejamento](diagrams/entrada.png){width=86%}

ClickUp: workspace 90132843215, ID numérico do responsável confirmado no onboarding, status literal EM PROGRESSO, incluir subtarefas. Jira Cloud: site e JQL explicitamente configurados. A normalização preserva texto integral e ADF original. PRD embutido deve ser reconhecido por cabeçalhos/CA; ausência de reconhecimento não é ausência do PRD. Apenas documentos ClickUp internos reconhecidos são consultados pelo adaptador. PRD simples é proporcional ao risco; ambiguidade essencial bloqueia. Metadados não invalidam automaticamente o plano; alteração de conteúdo cria nova revisão e impede aceite de resultado obsoleto. Um snapshot incompleto não autoriza exclusão.

**Dev.1:** `lf sync`, fixtures ClickUp/Jira, hashes separados, proteção de identidade de origem e fixture, consulta direta conservadora de ClickUp ausente. Jira usa enhanced search com paginação; reconciliação de JQL e documentos externos complexos são pendentes. Replanejamento semântico focalizado não está automatizado. O contrato JSON inclui base SHA, subtarefas, DAG, caminhos, recursos, testes e CA; o motor rejeita ciclos, IDs duplicados e caminhos proibidos. O planner não altera código.

**Rastreabilidade:** V6-022 a V6-031. Consulte a matriz de decisões no apêndice.

## 5. LF Engine

![Estados implementados e etapas-alvo](diagrams/estados.png){width=78%}

O núcleo transacional é a autoridade dos estados. SQLite armazena Issues, revisões, subtarefas, jobs, recursos e eventos. `IMPORTED` admite planejamento; `READY` exige contrato válido; `IN_DEVELOPMENT` tem subtarefas reservadas; `VALIDATING` exige conclusão local. Resultados de versão antiga tornam-se supersedidos. `BLOCKED`, `PAUSED` e `RECONCILE_REQUIRED` não significam entrega. O scheduler alvo distribui por prioridade, dependências, vagas e recursos; nenhum retorno de `ask` prova conclusão.

**Dev.1:** Go seleciona planejamento por prioridade/antiguidade; SQLite reserva roles e recursos atomicamente, tarefas por comando, e verifica dependências. `lf run` realiza somente despacho de planejamento quando habilitado; não é motor autônomo integral. `lf recover` consome artefatos existentes e preserva locks de sessões incertas. Heartbeat, timeout de subprocessos filhos, política adaptativa, loop completo de reviews e fila contínua de correções faltam.

**Rastreabilidade:** V6-032 a V6-042. Consulte a matriz de decisões no apêndice.

## 6. Worktrees, dependências e paralelismo

![Separação de trilhas](diagrams/paralelo.png){width=82%}

Cada especialidade usa worktree própria e chave de Issue estável. Em monorepo, branches temporárias convergem na branch final; em multirepo, uma PR por repo e uma entrega lógica. Revisor recebe posse exclusiva, sem concorrência de escrita. O Tech Lead declara caminhos e recursos; a fábrica evita conflitos de prefixos e recursos declarados. A base é fixa durante execução; integração atualiza base em checkpoint e retesta. Dependências devem ser preparadas antecipadamente por lockfile/runtime/plataforma; não compartilhar `node_modules` mutável.

**Dev.1:** `lf worktree` e `lf next-task` criam worktrees externas, validam raiz, branch, base e Git common dir. FE e BE reservam vagas independentes, incluindo mesma Issue se recursos não conflitam. Alteração de base bloqueia. Não há cache, atualização automática de base, preparação antecipada nem transferência de posse para revisão.

**Rastreabilidade:** V6-043 a V6-053. Consulte a matriz de decisões no apêndice.

## 7. Docker e infraestrutura

![Adaptadores e gate de ambiente](diagrams/ambiente.png){width=85%}

O alvo é suportar Orca, Compose e processos locais com ciclo discover/prepare/start/verify/stop/destroy. A documentação Orca indica pareamento por basename, FE Windows em 4201–4210, BE 9081–9090, fallback para 9080 e rede Docker compartilhada. Os scripts copiam `.env` do principal e compartilham bases; por isso não garantem isolamento de dados. São referências documentadas, não verificação atual. Não iniciar Orca sem auditar scripts reais e efetiva configuração do banco. Gates: mounts, SHA servido, proxy IPv4 correto, healthcheck, propriedade de PID/container/porta, banco local comprovado e permissões. Escrita requer base isolada; GET sozinho não prova leitura. Não usar `docker system prune`.

**Dev.1:** somente Git worktree e declaração `environment_adapter`; nenhum provisionamento Docker/banco ou alocação de portas executável. `environment_verified` não substitui a prova. A fábrica não deve executar testes B/C enquanto o verificador real não existir.

**Rastreabilidade:** V6-054 a V6-066. Consulte a matriz de decisões no apêndice.

## 8. Testes automatizados e testes de tela

![Estratégia de testes](diagrams/testes.png){width=91%}

A: fixtures interceptadas, bloquear requests não previstos. B: FE/BE reais, leitura em banco local efetivamente read-only. C: E2E com banco local descartável e dados sintéticos. O Tech Lead define CA e suítes; implementadores criam testes; LF Tests executa independentemente. TDD é preferível em bugs e regras críticas. Lint, build, unitários, contrato, regressão e visual são proporcionais. Playwright automatiza, Chrome DevTools MCP explora, Portal Maestri complementa. Browser de uso pessoal proibido. Baselines distinguem falhas preexistentes; retestes instáveis limitados e registrados. **Sem CI no Git.** Testes locais não devem ser enviados ao repositório da Intranet.

**Dev.1:** catálogo `test_suites` permite somente comandos unit/fixture previamente revisados como locais seguros. Executa argv sem shell, captura duração, exit code, hash do stream, log sanitizado e SHA; verifica worktree antes/depois. A sanitização não é prova de ausência de PII. Não há sandbox de rede nem Playwright real instalado neste ambiente. `lf quality` retesta tracks e relata gates pendentes, jamais libera publicação. O script DPAPI cifra usuário e senha, mas runner de login ainda pendente. Hash de senha seria inadequado para preencher login; DPAPI é reversível somente no contexto autorizado.

**Rastreabilidade:** V6-067 a V6-082. Consulte a matriz de decisões no apêndice.

## 9. Reviews e ciclos de correção

R1 baixo, R2 moderado, R3 alto, R4 crítico. Backend review obrigatório por R3/R4 e gatilhos sensíveis; Frontend com impacto visual obrigatório via Chrome DevTools MCP. A sessão do revisor é independente. S0 crítico, S1 alto, S2 médio bloqueiam; S3 depende de política, S4 sugestão. Pequena correção pode ser feita pelo revisor em posse exclusiva e retestada. Mudança semântica, contrato ou risco elevado exige retorno e independência. Três rodadas iniciais, terceira escalada; não debater indefinidamente. Correções de PR preservam branch e PR. Não refatorar fora de escopo; registrar sugestão.

**Dev.1:** regras nas responsabilidades e identificação conservadora de review no quality (toda trilha FE, R3/R4 e paths sensíveis). Não existe dispatcher de review/correção nem validação MCP automática; não aceite um relatório de agente como gate definitivo.

**Rastreabilidade:** V6-083 a V6-095. Consulte a matriz de decisões no apêndice.

## 10. Git, integração e documentação

LF Git deve executar fetch, criação de branches, commits controlados, integração, push e PRs de forma determinística; Integrador IA só para conflito semântico, documentação ou alto risco. Uma PR por repo e ciclo; mesma branch/PR na correção. A ordem depende do contrato (ex.: API compatível antes do consumidor). Commits atômicos conforme convenção, evidências e telemetria fora do produto. Gate de segurança barra credenciais, CI, logs, cache, arquivos operacionais e alterações fora do contrato. Merge humano exclusivo, sem force push.

**Dev.1:** `GitGate` verifica commit ancestral da base, status limpo, diff, paths permitidos e padrões básicos de segredo. O gate é pós-commit local, não hook precommit nem gate de push. Integração de branches, análise SAST completa, criação/atualização Draft PR e publicação de SHA final não foram implementadas. `allow_remote_publication` permanece falso; não existe comando `publish`.

**Rastreabilidade:** V6-096 a V6-108. Consulte a matriz de decisões no apêndice.

## 11. Observer, entregas e limpeza

![Observer e limpeza — desenho-alvo](diagrams/observer.png){width=75%}

Observer consulta a cada hora pelo agendador do SO e manualmente. Confirma GitHub MERGED, base correta, commit de integração presente e todas PRs da entrega, suportando squash/rebase. PR fechada sem merge preserva trabalho. Gate de limpeza exige ausência de jobs, alterações locais e commits adicionais, propriedade e arquivo íntegro. Arquivar ano/mês/Issue com índice; Nota permanece no caminho estável. Remoção remota desabilitada por padrão, especialmente em repos que o usuário não administra. Nunca apagar recursos compartilhados. Logs têm retenção por importância, backups consistentes e manutenção preventiva.

**Dev.1:** `lf observer` consulta PRs registradas manualmente em JSON, classifica merge reportado ainda não verificado na branch remota, PR aberta ou fechada sem merge. Não marca DELIVERED, não arquiva e não remove recursos. Script de agendamento horário Windows preparado, não registrado/testado aqui. `lf backup` usa SQLite backup API e integrity_check.

**Rastreabilidade:** V6-109 a V6-122. Consulte a matriz de decisões no apêndice.

## 12. Maestri: Canvas, Partituras, Andares

![Blueprint de organização visual](diagrams/canvas.png){width=86%}

Workspace administrativo com Setup; operacional por projeto com 13 estações: Maestro, Engine, Intake, Tech Lead, Frontend, Backend, Review FE, Review BE, Environment, Tests, Integrador, Git e Observer. Térreo é linha de produção, Andares são representações dos ambientes se a CLI permitir vincular worktrees existentes. Priorize cabos nativos para diálogo FE/BE e handoff, não para transições oficiais. Onze Fichários e notas `LF-ISSUE-ID.md` em caminho fixo. Portal por Issue isolado, navegador Chrome externo para MCP e Playwright separado. Partitura salva pela UI quando compatível; estações preservam identidade visual e renovam sessão. O manual III detalha montagem.

**Dev.1:** blueprint JSON é somente plano visual, não um formato nativo importável. Notas/relatórios gerados no disco; movimentação automática, Andares, renovação, Portal reset e exportação de Partitura não estão comprovados. A documentação oficial consultada confirma conexões, contas, terminais e Portais em geral, não a sintaxe específica da instalação.

**Rastreabilidade:** V6-123 a V6-135. Consulte a matriz de decisões no apêndice.

## 13. Observabilidade e benchmark

Cinco dimensões: produtividade, consumo, qualidade, autonomia, infraestrutura. Medir duração de parede e de agentes separadamente; caminho crítico e espera. Por agente, comando, tentativa, Issue, lote, projeto, versão e provedor. Comparar tarefas equivalentes; não converter assinatura em custo API. Rateio mensal é apenas estimativa. Classificar fonte MEASURED, PROVIDER_REPORTED, DERIVED, ESTIMATED, AGENT_REPORTED, UNAVAILABLE. N/D não é zero. Merge humano separado das intervenções evitáveis. Falhas com sintoma, causa comprovada, hipótese, evidência e recuperação. Propostas de melhoria não alteram a versão ativa sem aprovação.

**Dev.1:** eventos SQLite, timestamps de jobs, logs/resultados de teste e `LF-BENCHMARK.md` com duração derivada, N/D para tokens/cobrança. Ainda faltam coleta real das CLIs, relatórios consolidados, classificação completa de incidentes e comparativos. Baseline V5: três runs iniciados, um finalizado, nenhum custo API informado, tokens N/D; sete intervenções numa tarefa observada (não média).

**Rastreabilidade:** V6-136 a V6-151. Consulte a matriz de decisões no apêndice.

## 14. Consolidação e distribuição

A V6 alvo mantém todo o escopo em único ciclo de implementação, instalação limpa (sem migrador), sem laboratório independente. Piloto diretamente na Intranet somente quando segurança e capacidades reais estiverem comprovadas. A definição de pronto inclui instalação, integração ClickUp/Jira/GitHub/Maestri, isolamento, testes, Draft PR, Observer, benchmark, manuais e piloto. Versionamento semântico e backup. A própria fábrica pode desenvolver futuras versões em repositório separado, nunca modificar release ativa. Matriz de rastreabilidade e validação local obrigatórias.

**Dev.1:** entrega de desenvolvimento incompleta, não release estável/candidata integral. O escopo aprovado é preservado nesta especificação; as decisões 157, 159, 160 e 169 não estão satisfeitas. A fonte ZIP, binário Windows compilado e manuais são artefatos reais; não há piloto, Partitura nativa ou integração remota comprovada. Consulte o relatório de validação e os bloqueios antes de instalar.

**Rastreabilidade:** V6-152 a V6-170. Consulte a matriz de decisões no apêndice.

## Evidência do adaptador Orca fornecido

Execute no PowerShell `python ".\scripts\audit_orca.py" "C:\Users\vinicius.silva\Desktop\La Fabrique V6\docs\orca-worktrees"` a partir da raiz dos fontes. O diagnóstico lê o Compose e os scripts e relata o arquivo e a linha de cada achado. A saída registra separadamente a localidade do banco e o isolamento de escrita.

O material examinado usa a porta 9080 quando falta o backend irmão, encaminha a rota /intranet para um endereço sem a porta da Issue e conecta o backend a uma rede Docker externa. A opção de reanexar também encerra um processo a partir de um PID salvo. Para os testes de escrita da Intranet, essas características mantêm o ambiente bloqueado. A resposta de um daemon Docker local comprova apenas acesso ao daemon.
