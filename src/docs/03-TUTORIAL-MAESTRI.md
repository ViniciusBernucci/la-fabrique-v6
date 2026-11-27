# Tutorial de montagem do Maestri

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

## Organização visual

![Blueprint de estações](diagrams/canvas.png){width=85%}

Use um workspace de administração e um operacional por projeto. A nomenclatura da UI pode variar conforme a versão. As instruções a seguir são montagem manual apoiada na documentação oficial; não são execução já validada na sua máquina. O arquivo `templates/canvas-blueprint.json` não é uma Partitura importável.

## Workspace de administração

1. Crie um workspace chamado **La Fabrique — Administração** no diretório global da fábrica, sem apontá-lo para um repositório corporativo por engano.
2. Crie um terminal pelo instrumento Terminal do canvas. Selecione uma CLI já instalada e autenticada por assinatura. Nomeie LF Setup.
3. Abra as configurações de agentes/responsabilidades, cadastre o conteúdo integral de `roles/LF-SETUP.md`; associe a responsabilidade ao terminal. Reinicie a sessão se a versão exigir para carregar alterações.
4. Conecte a Nota de configuração, os manuais e o relatório de saúde; evite conectar credenciais ou arquivos DPAPI.

## Workspace operacional

Crie **La Fabrique — Intranet** apontando para o ambiente Windows local correto. Se a raiz de workspace for um repo, a autoridade de worktrees continua no LF Engine; não crie novo checkout no mesmo nome. Monte os 13 terminais abaixo. Os componentes determinísticos podem ser terminais shell que exibem comandos/logs; não são LLMs separados nem motores concorrentes.

| Estação | Responsabilidade / ação |
|---|---|
| LF Maestro | `roles/LF-MAESTRO.md`; habilitar Modo Maestro se disponível |
| LF Engine | Terminal shell; `lf status`, `lf recover`, `lf run` (somente planejamento dev.1) |
| LF Intake | Shell; `lf sync` |
| LF Tech Lead | `roles/LF-TECH-LEAD.md` |
| LF Frontend | `roles/LF-FRONTEND.md` |
| LF Backend | `roles/LF-BACKEND.md` |
| LF Review Frontend | `roles/LF-REVIEW-FRONTEND.md` |
| LF Review Backend | `roles/LF-REVIEW-BACKEND.md` |
| LF Environment | Shell; diagnóstico; não iniciar Orca não auditado |
| LF Tests | Shell; `lf test`, `lf quality` |
| LF Integrador | `roles/LF-INTEGRADOR.md` |
| LF Git | Shell; `lf git-check`, `lf worktree` |
| LF Observer | Shell; `lf observer` (consulta somente) |

Para cada agente IA, crie terminal na posição desejada, escolha preset da CLI autenticada, atribua nome estável, selecione responsabilidade e confira a skill. As skills ficam na release central; a injeção automática para CLIs/worktrees não está implementada. Aponte o agente para o caminho absoluto da skill correspondente, ou configure o mecanismo oficial de skills da CLI após verificar sua documentação. Não copie `.claude`/`.agents` indiscriminadamente para repositórios versionados. Não use conta de API paga como fallback silencioso.

## Conexões nativas — prioridade de comunicação

Selecione um terminal, use a ferramenta Conexão (documentação descreve também Ctrl+L) e clique no destino. Confirme visualmente o par. A skill nativa é instalada pela plataforma em terminais conectados; se não carregar, reinicie e siga o diagnóstico oficial. Conexão não concede autorização de escrita no código nem substitui o Engine.

| Origem | Destino | Motivo |
|---|---|---|
| Maestro | Tech Lead | Exceções e planejamento |
| Maestro | Integrador | Entrega e conflitos |
| Tech Lead | Frontend | Contratos e requisitos |
| Tech Lead | Backend | Contratos e requisitos |
| Frontend | Backend | Compatibilidade e dúvidas de API |
| Frontend | Review Frontend | Handoff e achados |
| Backend | Review Backend | Handoff e achados |
| Review Frontend | Integrador | Evidências e riscos |
| Review Backend | Integrador | Evidências e riscos |
| Integrador | Tech Lead | Conflitos semânticos |

Conecte Maestro aos agentes quando necessário para exceção; evite malha indiscriminada. O Engine entrega briefings por arquivo, não depende da posição do nó. Um agente não inicia subtarefa sem reserva. Para shell, use conexão somente se a versão suportar comunicação útil; caso contrário, use o painel e arquivos.

## Fichários e Notas

Crie 11 Fichários com os nomes abaixo. Conecte cada um aos agentes relevantes, usando a ferramenta Conexão. A importação/vinculação de arquivo externo depende da UI real; prefira vincular em vez de duplicar conteúdo. Não tente renomear Notas vinculadas ao arquivo por API; o relatório V5 mostrou que o nome segue o filename.

| Fichário | Conectar |
|---|---|
| 01 — Inbox | Intake, Maestro, Tech Lead |
| 02 — Planejamento | Tech Lead, Maestro |
| 03 — Fila de execução | Engine, Maestro |
| 04 — Em desenvolvimento | Frontend, Backend |
| 05 — Testes e reviews | Reviews, Tests |
| 06 — Aguardando merge | Git, Integrador, Observer |
| 07 — Entregas | Observer, Maestro |
| 08 — Bloqueadas | Maestro, Tech Lead |
| 09 — Histórico | Maestro |
| 10 — Observabilidade | Maestro, Engine |
| 11 — Configuração | Setup, Maestro |

Execute `lf report` e localize `projects/intranet/notes/LF-STATUS.md`, `LF-BENCHMARK.md` e `LF-ISSUE-<ID>.md`. Vincule cada Nota por caminho estável, uma única vez por ID. A dev.1 não move Notas automaticamente. Quando a UI permitir movimentação, não recrie a Nota nem mova arquivo vinculado. Registre divergências como pendência de interface, não de estado.

## Andares, worktrees e Portais

Use Térreo como linha de produção. Não permita que Maestri crie outra worktree para uma Issue já gerenciada pelo Engine. A associação de Andar a checkout existente ainda precisa ser comprovada; até lá use terminal com cwd explícito da worktree retornada por `lf next-task`. Antes de editar, execute `git rev-parse --show-toplevel` e `git rev-parse HEAD` e compare com o briefing. Não use terminal reutilizado sem confirmar cwd e sessão.

Crie Portal pelo instrumento correspondente, conecte ao Review Frontend e use somente URL local comprovada. Portal é complementar; review obrigatório em Chrome DevTools MCP isolado, com Playwright para cenários. Não abrir aplicação real se banco e proxy não estiverem verificados. Se não for possível limpar sessão do Portal, crie contexto novo e encerre o anterior com segurança.

## Partitura e presets

Após montar o arranjo, selecione os nós e utilize o recurso de Partitura conforme menu da versão instalada. Salve com nome `La Fabrique V6 — blueprint`. Abra em workspace descartável sem repositório corporativo para validar o que foi preservado. Personalize caminhos e contas por projeto. Não exporte credenciais nem presuma que toda configuração operacional está na Partitura. O pacote não inclui Partitura nativa porque seu formato/importação não foram verificados.

## Testar comunicação sem alterar código

1. No LF Maestro, confirme `maestri --help` e `maestri ask --help`; use Probe-Maestri.ps1.
2. Conecte LF Maestro a LF Tech Lead. Envie uma mensagem curta pedindo apenas confirmação de leitura de um arquivo de briefing fictício. Confirme resultado em arquivo, não só a tela ou exit code.
3. Verifique acesso ao mesmo caminho, role, CLI e conta. Não habilite execução automática se não houver comprovação de binding/cwd. O único despacho implementado pelo core é `maestri ask <planner> <mensagem curta>`, cuja compatibilidade deve ser verificada localmente.
4. Teste recuperação interrompendo uma execução não destrutiva; `lf recover` não libera lock se não houver resultado.

## Referências oficiais consultadas

- [Conexões](https://www.themaestri.app/pt-br/docs/connections) — comunicação por cabos, conexões entre workspaces e com Portais/Notas.
- [Terminais e Agentes](https://www.themaestri.app/en/docs/terminals) — presets, contas, uso e substituição de conta. A existência de `recruit --replace` não prova troca de diretório.
- [Portais](https://www.themaestri.app/pt-br/docs/portals) e [Notas](https://www.themaestri.app/en/docs/notes).
- [Introdução](https://www.themaestri.app/en/docs/intro) e [Ambientes](https://www.themaestri.app/en/docs/environments).

Data da consulta: 27/11/2026. Para comandos que alterem o canvas, a autoridade final é a versão instalada e o respectivo help, não este blueprint.

## Salvar a Partitura pelo próprio Maestri

No terminal do LF Maestro em Modo Maestro, confira o Andar atual e as estações conectadas com `maestri list`. O comando de criação captura a equipe alcançável nesse Andar. Revise a lista antes de prosseguir. Use `maestri partitura list` para conferir os nomes existentes.

Depois que o canvas estiver validado, execute `maestri partitura create "La Fabrique V6" --scope current --commands off --note-text off --chat-history off`. Essa configuração conserva a disposição e evita incluir histórico, comandos ou texto das notas na cópia. Confira o nome com `maestri partitura list`. Para reutilizar a disposição, escolha o workspace e o Andar de destino e execute `maestri partitura insert "La Fabrique V6"` no Modo Maestro. A inserção inicia os agentes. Faça essa etapa uma vez por canvas.

A sintaxe consta do diagnóstico da instalação fornecida. A criação e a inserção dependem de uma sessão Maestro conectada ao canvas.

## Vincular a Nota de uma Issue pelo ID

No terminal LF Maestro do workspace operacional, execute `python ".\scripts\publish_issue_note.py" --project-dir "$env:LF_HOME\projects\intranet" --issue ID_DA_ISSUE` a partir da raiz do pacote. O arquivo Markdown da Issue deve ter sido gerado pelo Engine. O comando importa o arquivo vinculado. As sincronizações seguintes atualizam o mesmo caminho.

A primeira importação reserva o ID antes de chamar o Maestri e registra o sucesso ao receber o retorno do aplicativo. Se o processo fechar durante a chamada, o registro fica pendente. Confira a Nota no canvas e seu caminho de origem antes de qualquer reconciliação. Use `maestri list` para verificar o nome e `maestri note stack "Nome exato da Nota" "01 — Inbox"` para organizá-la. O registro pertence ao projeto e pressupõe o mesmo workspace operacional.
