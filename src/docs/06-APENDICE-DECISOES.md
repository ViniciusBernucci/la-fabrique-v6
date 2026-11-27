# Apêndice — Registro das decisões e rastreabilidade

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

Legenda: TESTADO OFFLINE refere-se somente ao recorte efetivamente coberto; IMPLEMENTADO NO ARQUIVO não é comprovação de execução no Windows; PARCIAL não satisfaz integralmente a decisão; PENDENTE permanece no escopo aprovado. A matriz CSV é a versão pesquisável.


## Instalação e organização

**V6-001 — Instalação global, independente, com versão por projeto e Git próprio.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: installer; project config.

**V6-002 — Operação fora dos repos; documentação permanente dentro do produto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: project config; GitGate.

**V6-003 — Descoberta interativa e revisão inicial do projeto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Onboard-Project.ps1.

**V6-004 — Suportar mono/multirepo; entrega lógica única e uma PR por repo afetado.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: contract; worktrees.

**V6-005 — Core multiplataforma; Windows 11 prioritário.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Go builds; installer.

**V6-006 — LF Setup com skill de configuração e diagnóstico de projetos.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: roles; Onboard.


## Autonomia e segurança

**V6-007 — Início manual; processar lote elegível integralmente sem aprovação por Issue.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: run planning; next-task.

**V6-008 — Operações Git autorizadas por política; merge, main push e force push proibidos.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: GitGate; remote publication disabled.

**V6-009 — Resolver dúvidas técnicas via padrões; bloquear ambiguidades de negócio essenciais.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Tech Lead; BLOCKED.

**V6-010 — Recuperação limitada; terceira rodada escalar Maestro; bloquear persistência.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: recover; rules.

**V6-011 — Permissões por papel, não irrestritas.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: sandbox/allowlist real pendente.

**V6-012 — Camadas A fixtures, B leitura local comprovada, C escrita isolada.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: skills; suites mode unit/fixture.

**V6-013 — Saída de filtro reconciliada; preservar trabalho e PR; GET direto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Intake; store.

**V6-014 — Sem limite financeiro artificial; benchmark de assinatura e quotas.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: telemetry; policies.


## Arquitetura de agentes

**V6-015 — Oito papéis IA e seis componentes determinísticos.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: roles; code subsets.

**V6-016 — Maestro supervisor de exceções, não motor procedural.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: role; engine.

**V6-017 — Estações visuais fixas e sessões renováveis.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: canvas blueprint; real session binding pending.

**V6-018 — Reutilizar sessão por especialidade/Issue; revisar independentemente.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: roles; renewal pending.

**V6-019 — Skills FE/BE especializadas com contexto descoberto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: skills; onboarding.

**V6-020 — Documentador absorvido pelo Integrador; especialista opcional.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: roles.

**V6-021 — Provedor configurável por agente/projeto, fallback com checkpoint.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: CLI bindings and quota integration pending.


## Intake, PRDs e contratos

**V6-022 — ClickUp e Jira implementados desde V6.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: intake.py; fixtures.

**V6-023 — Sincronização periódica durante lote, última coleta antes de encerrar.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: sync; periodic scheduler pending.

**V6-024 — PRD proporcional ao risco e complexidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Tech Lead skill; contract.

**V6-025 — Skill escrever-prd-e-specs disponível e usada pelo Tech Lead.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: skills/escrever-prd-e-specs.

**V6-026 — Extração determinística e validação semântica, preservar descrição integral.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: intake; Tech Lead.

**V6-027 — Alteração durante execução: classificar impacto, preservar e replanejar.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: revision; stale gate; semantic replan pending.

**V6-028 — Contrato estruturado e Markdown derivado.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: contract.json; notes.

**V6-029 — Context Builder; briefing por arquivo e contexto seletivo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: BeginPlan; BeginTask.

**V6-030 — Onze Fichários com projeção estável por Issue.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: canvas blueprint; notes.

**V6-031 — Prioridade oficial, dependências, antiguidade, disponibilidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: store ordering; task locks.


## LF Engine

**V6-032 — Núcleo Go, reaproveitar Python e Node.js.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: Go; Python adapter; Orca Node pending.

**V6-033 — SQLite transacional e exportações JSON/Markdown.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: store.py; test_engine.

**V6-034 — Engine independente até encerrar lote.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: CLI; detached lifecycle pending.

**V6-035 — Estados Issue, subtarefa e tentativa.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: store.py; test_engine.

**V6-036 — Vagas configuráveis por agente; inicialmente uma por agente.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: unique active_role; configurabilidade pendente.

**V6-037 — Planejamento antecipado e pipeline contínuo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: manual independent claims; scheduler pending.

**V6-038 — Despacho e conclusão estruturados com evidências verificadas.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: BeginPlan/AcceptPlan; BeginTask/AcceptTask.

**V6-039 — Heartbeat, PID, checkpoints e sinais de processo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: recover durable results; heartbeat pending.

**V6-040 — Reconciliar automaticamente após interrupção.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: recover; unknown locks preserved.

**V6-041 — Timeout por atividade e progresso.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: suite timeout; planning wait; process tree pending.

**V6-042 — Painel Fichários e CLI, sem dashboard web.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: LF-STATUS; CLI; note UI pending.


## Worktrees, dependências e paralelismo

**V6-043 — Worktrees por Issue com cache inteligente.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: PrepareWorktree; cache pending.

**V6-044 — Root central com caminhos personalizados.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: worktree_root; test_engine.

**V6-045 — Chave estável por Issue e branches legíveis.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: worktree basename; branch scope.

**V6-046 — Cache por lockfile, runtime e plataforma.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: environment implementation pending.

**V6-047 — Preparação antecipada dos ambientes elegíveis.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: environment scheduler pending.

**V6-048 — FE/BE paralelos segundo dependências e contrato API.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: DAG; resource locks; fixture contract manual.

**V6-049 — Transferência exclusiva de worktree entre implementação/review.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: implementation locks; review transfer pending.

**V6-050 — Conflitos por arquivos, contratos, schemas e recursos.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: path/resource locks; deeper diff reconciliation pending.

**V6-051 — Base fixada por execução; atualizar checkpoints seguros.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: VerifyBases; rebase/integration pending.

**V6-052 — Gestão adaptativa CPU, memória, disco, portas.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: resource telemetry pending.

**V6-053 — Parar ambientes após PR; preservar worktree até merge.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: environment stop/observer pending.


## Docker e infraestrutura

**V6-054 — Adaptadores Orca, Docker Compose, processos locais.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: scripts/config real pending.

**V6-055 — Orca via scripts, sem depender do app aberto.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: scripts reais não disponíveis.

**V6-056 — Ciclo discover/prepare/start/verify/ready/stop/destroy idempotente.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: worktree prepare; service lifecycle pending.

**V6-057 — Serviços sob demanda conforme contrato.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: environment adapter pending.

**V6-058 — Parear FE/BE sem fallback silencioso.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: documentado; Orca real pendente.

**V6-059 — Gate determinístico de revisão, proxy, saúde, banco e identidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Git revision gate only; environment pending.

**V6-060 — Banco isolado provisionado automaticamente quando necessário.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: database verifier and provisioner pending.

**V6-061 — Catálogo reutilizável de fixtures e dados.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: templates; browser fixture harness pending.

**V6-062 — Portas dinâmicas com registro e integração Orca.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: actual allocator pending.

**V6-063 — Classificar e recuperar falhas de infraestrutura.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: BLOCKED; structured diagnosis pending.

**V6-064 — Catálogo de serviços e dependências por projeto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: environment_adapter flag; catalog pending.

**V6-065 — Detectar alteração de infraestrutura e reconfigurar seletivamente.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: drift detection pending.

**V6-066 — Evidências obrigatórias de saúde, startup e teardown.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: environment evidence pending.


## Testes automatizados e testes de tela

**V6-067 — Tech Lead define; implementadores criam; LF Tests executa.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: roles; Test; test_engine.

**V6-068 — TDD adaptativo em bugs/regras críticas.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: skills; policy.

**V6-069 — Todo CA tem estratégia de verificação.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: ValidatePlan; tests.

**V6-070 — Catálogo executor de testes por projeto.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: test_suites; Test.

**V6-071 — Armazenamento híbrido; sem CI no Git; Intranet testes locais.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: GitGate blocks CI; policy; local test storage integration pending.

**V6-072 — Playwright padrão e exploração por agentes.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: real Playwright/MCP unavailable.

**V6-073 — Selecionar camadas A/B/C por contrato.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: unit/fixture admitted; B/C blocked.

**V6-074 — Portal WebKit, Chrome DevTools MCP e Playwright complementares.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: roles; actual integration pending.

**V6-075 — Contextos de browser isolados por execução.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: browser lifecycle pending.

**V6-076 — Responsividade e regressão visual conforme escopo.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: visual harness pending.

**V6-077 — Validação rápida, impacto e entrega.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Test; quality retest; full integration pending.

**V6-078 — Baseline distinguir falha preexistente de regressão.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: baseline runner pending.

**V6-079 — Repetições limitadas e classificação de flaky.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: retry policy documented, engine pending.

**V6-080 — Login configurado no onboarding; credenciais protegidas e recuperáveis (DPAPI no Windows, não hash).** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Set-LF-Credential.ps1; login runner pending.

**V6-081 — Evidências por revisão, contrato, commits e run.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: TestResult; quality; review evidence pending.

**V6-082 — Quality Gate determinístico antes de Draft PR.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: GitGate; quality reports blockers; publication disabled.


## Reviews e ciclos de correção

**V6-083 — Quatro riscos R1–R4 e políticas adicionais.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: ValidatePlan; quality sensitive paths.

**V6-084 — Review Backend orientado ao risco e gatilhos.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: quality determines need; dispatch pending.

**V6-085 — Review visual obrigatório com impacto de UI, proporcional.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: quality conservatively requires FE review; integration pending.

**V6-086 — Revisor corrige pequenos problemas localizados.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: role policy; correction engine pending.

**V6-087 — Autovalidação simples com retestes; independência em alto risco.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: review gate pending.

**V6-088 — Preferir provedor diverso em revisão de alto risco.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: provider configuration pending.

**V6-089 — Classificar problemas S0–S4 e natureza.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: roles and documentation; enforcement pending.

**V6-090 — Rodadas configuráveis, inicial três; escalar Maestro.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: automatic correction loop pending.

**V6-091 — Re-review focalizado e impacto ampliado quando necessário.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: review loop pending.

**V6-092 — Melhorias fora de escopo registradas, não executadas.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: role; path gate.

**V6-093 — Secret scanning básico e análise ampliada conforme risco.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: GitGate regex; SAST/dependency scan pending.

**V6-094 — Correção de PR por comando ou status, prioridade absoluta.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: correction intake/queue pending.

**V6-095 — Resultado estruturado de review validado pelo Engine.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: review schema/gate pending.


## Git, integração e documentação

**V6-096 — Git determinístico; Integrador exceções e documentação.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: worktree, diff, tests; integration/publication pending.

**V6-097 — Branches adaptativas para mono/multirepo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: track branches; final adaptive integration pending.

**V6-098 — Commits atômicos e convenção do projeto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: roles; actual commit by agent; enforcement pending.

**V6-099 — Conflitos simples automáticos e semânticos por IA.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: integration conflict resolver pending.

**V6-100 — Git Safety Gate antes de commit/push; não tocar .gitignore.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: post-commit diff gate; precommit/push gate pending.

**V6-101 — Uma PR por repo/ciclo, reutilizar na correção.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: observer reads registered PR; creation/update pending.

**V6-102 — Ordem merge conforme dependências, merge humano.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: delivery coordinator pending.

**V6-103 — Descrição PR com critérios, testes, riscos, ordem.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: template pending; publication pending.

**V6-104 — Documentação permanente proporcional ao impacto.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: Integrator role; automation pending.

**V6-105 — Registro operacional separado dos repos.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: project directory; SQLite; evidence.

**V6-106 — Publicar somente SHAs finais aprovados.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: publication blocked in dev.1.

**V6-107 — GitHub único provedor Git remoto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: gh API observer only.

**V6-108 — Acionar Integrador IA conforme risco/complexidade.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: dispatcher pending.


## Observer, entregas e limpeza

**V6-109 — Observer agendamento SO e manual.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Register-Observer.ps1; Windows untested.

**V6-110 — Observer a cada hora.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: config; script schedule.

**V6-111 — Confirmar merge GitHub e branch remota, squash/rebase.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: GitHub reported merge; remote confirmation pending.

**V6-112 — Preservar tudo até todas PRs obrigatórias mergeadas.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: no deletion; coordinated delivery pending.

**V6-113 — Arquivar por projeto/ano/mês/Issue, índice.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: archive transaction pending.

**V6-114 — Notas com caminhos estáveis, independentes de arquivo operacional.** TESTADO OFFLINE (recorte). Componente / evidência / lacuna: Export stable names; UI binding pending.

**V6-115 — Matriz de limpeza de recursos próprios pós merge.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: no destructive cleanup in dev.1.

**V6-116 — Remoção branch local após merge; remota opcional desabilitada.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: no delete implemented.

**V6-117 — Cleanup Safety Gate obrigatório.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: destructive cleanup intentionally unavailable.

**V6-118 — Órfãos só remover com propriedade e segurança comprovadas.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: reconciliation and cleanup pending.

**V6-119 — PR fechada sem merge: preservar e registrar.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: observer classification only.

**V6-120 — Retenção diferenciada de logs e evidências.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: retention policy not enforced.

**V6-121 — Limpeza idempotente com checkpoints.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: cleanup pending.

**V6-122 — LF Maintenance, diagnóstico e backup preventivo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: doctor; SQLite backup; periodic maintenance pending.


## Maestri: Canvas, Partituras, Andares

**V6-123 — Workspace administrativo e um operacional por projeto.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: blueprint/manual; UI actual pending.

**V6-124 — Partitura oficial reutilizável, personalizar onboarding.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: blueprint not native format.

**V6-125 — Treze estações visíveis, IA e automação.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: canvas blueprint/manual; actual UI pending.

**V6-126 — Engine controla worktrees; Andares representam se suportado.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: local worktrees; floor binding pending.

**V6-127 — Térreo linha de produção, Andares por ambiente.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: canvas blueprint/manual.

**V6-128 — Renovar sessões preservando identidade visual.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: Maestri real help/binding pending.

**V6-129 — Priorizar conexões nativas Maestri para comunicação; Engine estado.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: roles; blueprint; ask planning only.

**V6-130 — Portal isolado por Issue em estação visual fixa.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: actual portal reset pending.

**V6-131 — Fichários conectados por responsabilidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: manual/blueprint; UI pending.

**V6-132 — Onboarding CLIs, contas, modelos, presets, fallback assinatura.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: actual auth/session integration pending.

**V6-133 — Iniciar por linguagem natural ou CLI.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: Maestro role; run planning only.

**V6-134 — Notificações seletivas: bloqueios, PRs, lote.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: notification adapter pending.

**V6-135 — Automatizar onboarding até limite Maestri; tutorial manual.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: installer/onboard/probe; native automation pending.


## Observabilidade e benchmark

**V6-136 — Benchmark cinco dimensões.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: timestamps/tests; other dimensions pending.

**V6-137 — Granularidade comando, tentativa, agente, Issue, lote, projeto, fábrica, provedor.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: jobs and tests; aggregations pending.

**V6-138 — Consumo observável assinaturas; não converter artificialmente API.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: N/D; provider telemetry pending.

**V6-139 — Rateio mensal opcional, claramente estimado.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: financial model pending.

**V6-140 — Comparar qualidade, velocidade, autonomia e consumo por complexidade.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: provider comparison pending.

**V6-141 — Recomendar modelo com aprovação de alteração permanente.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: analytics pending.

**V6-142 — Gargalos, espera, paralelismo e caminho crítico.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: critical path measurement pending.

**V6-143 — Indicadores obrigatórios de qualidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: test results; aggregation pending.

**V6-144 — Autonomia e causa de intervenção; merge humano separado.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: intervention capture pending.

**V6-145 — Erros estruturados: causa, hipótese, evidência, recuperação.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: events/reason; full taxonomy pending.

**V6-146 — Catálogo de falhas e recuperação segura.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: manual troubleshooting; automatic recipes pending.

**V6-147 — Relatórios especializados e painel executivo.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: LF-STATUS and LF-BENCHMARK; others pending.

**V6-148 — Relatório final de lote obrigatório.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: run stops after planning; batch report pending.

**V6-149 — Propostas de melhoria com aprovação humana.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: policy and role, workflow pending.

**V6-150 — Benchmark histórico por versão/projeto/modelo/perfil.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: analytics pending.

**V6-151 — Origem das métricas MEASURED/PROVIDER_REPORTED/DERIVED/ESTIMATED/AGENT_REPORTED/UNAVAILABLE.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: MEASURED/DERIVED/N/D; rest pending.


## Consolidação e distribuição

**V6-152 — Repositório único e versionado com código, skills, docs, instalador, testes.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: source package, user Git init pending.

**V6-153 — Instalação global multiversão e vínculo projeto.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: installer/launcher; Windows untested.

**V6-154 — Instalação limpa sem migração; preservar V5.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: separate home; no migration.

**V6-155 — Refatorar skills existentes, preservar referências.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: active roles/skills; V5 archived; deeper audit pending.

**V6-156 — Schemas versionados, validação, migrações de compatibilidade.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: 3 schema files, semantic validator; migrations pending.

**V6-157 — Implementação integral em único ciclo, validação final.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: escopo integral não atingido nesta entrega.

**V6-158 — Testes automatizados da fábrica e integração real Maestri.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: offline suite; Maestri not tested.

**V6-159 — Piloto diretamente Intranet, sem Lab separado.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: pilot blocked by local access/security.

**V6-160 — DoD exige implementação, offline, integração e piloto real.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: not satisfied.

**V6-161 — Rastreabilidade decisão/código/teste/evidência/status.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: matrix; evidence links limited to current tests.

**V6-162 — Pacote completo e distribuições especializadas, sem Lab após decisão 159.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: source/Windows/docs; native Partitura pending.

**V6-163 — Instalador preflight, diagnóstico, atualização/desinstalação segura.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: PowerShell scripts; update/Windows validation pending.

**V6-164 — Cinco volumes Markdown e PDF navegável.** IMPLEMENTADO NO ARQUIVO. Componente / evidência / lacuna: docs; review PDF output.

**V6-165 — SemVer, releases, changelog, migração e rollback.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: versioned launcher; migration/rollback workflow pending.

**V6-166 — Backup estruturado e exportação por projeto, sem segredos em claro.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: SQLite backup; full project export pending.

**V6-167 — Testes de segurança e falhas provocadas.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: offline tests; remaining failure modes pending.

**V6-168 — Autodesenvolvimento em repo/worktree isolada e release humana.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: policy; self-hosting pending.

**V6-169 — Escopo integral V6 sem MVP.** ESPECIFICADO MAS PENDENTE. Componente / evidência / lacuna: not achieved; approved target preserved.

**V6-170 — Processo de implementação aprovado.** PARCIAL — lacunas explícitas. Componente / evidência / lacuna: audit and offline slice; real integration pending.


## V6-DOC-001 — Manual técnico didático

Cinco volumes e apêndice, Markdown versionável e PDF navegável. Preserva estrutura da entrevista e diagramas. O manual distingue especificação aprovada e estado real de implementação.

## Evidências posteriores no Windows

**V6-007** Teste offline de autorização de lote por hash e reversão transacional. tests/test_gate.py

**V6-012** TESTADO OFFLINE para proteção SQLite e escrita em MySQL dedicado. A integração B/C com a aplicação permanece pendente.

**V6-033** SQLite temporário verificado no Windows. tests/test_local_db.py

**V6-049** Implementado na reserva de review usando o índice unique de vagas por especialidade, scripts/store.py.

**V6-054** audit_orca.py identificou a porta principal e a rede externa nos scripts fornecidos. Adaptador de ciclo completo pendente.

**V6-058** Fallback para 9080 identificado em setup-frontend-worktree.mjs. Pareamento real pendente.

**V6-060** MySQL dedicado com rede none e tmpfs criado e removido no Docker Desktop. docs/mysql-isolation-evidence.json. Vínculo da aplicação pendente.

**V6-075** Validação de captura PNG no resultado, internal/engine/review.go. Contexto de navegador real pendente.

**V6-082** quality verifica SHA de trabalho aceito, testes e parecer por trilha. Publicação bloqueada.

**V6-085** Protocolo exige PNG e identificador Chrome DevTools MCP. Procedência depende da sessão real.

**V6-095** start-review e accept-review validam revisão, SHA e critérios do contrato. internal/engine/review.go

**V6-096** integrate compõe branch da feature e reexecuta suítes. internal/engine/integrate.go

**V6-103** Corpo Markdown gerado após integração, com critérios, risco e testes. Coordenação multirepo pendente.

**V6-114** publish_issue_note.py registra reserva antes de importar e preserva ID incerto. Importação real depende do terminal Maestri.

**V6-124** Sintaxe oficial local de partitura documentada no tutorial. Captura nativa pendente.

**V6-158** Suíte do Engine executada no Windows. Sessão Maestri real pendente.

**V6-162** Gerador de três distribuições com manifesto, CRC e SHA-256 em scripts/package_release.py. Release final pendente.

**V6-166** Backup SQLite aprovado em base temporária local. Exportação integral pendente.
