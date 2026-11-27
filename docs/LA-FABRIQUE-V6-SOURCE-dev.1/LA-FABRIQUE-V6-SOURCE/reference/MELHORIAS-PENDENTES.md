# Melhorias pendentes

> Propostas revisadas pelo LF Maestro; não aplicar automaticamente.

## Sessão 2026-11-26 — runs `LF-20261126T204705-bdd02dfe`, `LF-20261126T210710-94e8536f`, `LF-20261126T212608-fb223dbe`

Problemas observados em execução real, não em hipótese. Cada item traz o que aconteceu, o custo
que gerou e a correção proposta. Ordenados por impacto no fluxo.

### M-01 · Nome de Nota colidia entre tarefas — CORRIGIDO nesta sessão

- **O que aconteceu:** o gerador escrevia `issues/<ID>/MAESTRI-NOTA.md` para toda tarefa. A Nota do
  Maestri herda o nome do arquivo e a CLI endereça Nota por nome, então `note stack` reencontrava
  sempre a primeira. A publicação travou em 1 de 12 na primeira tentativa e em 2 de 12 na segunda.
- **Custo:** dois runs, cinco eventos de erro, ~25 min de agente.
- **Correção aplicada:** `LF-ISSUE-<ID>.md` em `clickup_maestri_intake.py`, `lf_note_registry.py` e
  nas quatro SKILL.md. Evidência: `docs/historico/entregas/2026-11-26-lf-intake-nota-nome-unico-backend.md`.
- **Resíduo:** as Notas antigas `MAESTRI-NOTA` continuam no canvas e os `MAESTRI-NOTA.md` antigos em
  disco. Falta rotina de migração.

### M-02 · Registry exigia um identificador que a CLI não tem — CORRIGIDO nesta sessão

- **O que aconteceu:** `lf_note_registry.py register` exigia `--note-id` "verdadeiro, retornado pela
  CLI Maestri". A CLI do Maestri **não tem conceito de ID de Nota**: `list`, `import`, `create`,
  `stack` e `read` operam e imprimem apenas nomes. A trava era insatisfazível por construção, e o
  Intake parou corretamente em vez de inventar um ID.
- **Correção aplicada:** `--note-name`, aceitando somente o nome estável `LF-ISSUE-<task_id>`.
- **Lição para o fluxo:** toda trava de integração precisa ser testada contra a CLI real antes de
  entrar na skill. Uma trava que ninguém consegue satisfazer vira um bloqueio permanente que parece
  erro de agente.

### M-03 · Intake marca "PRD não recuperado" com o PRD inteiro na descrição

- **O que aconteceu:** as duas tarefas ativas trazem PRD + especificação técnica completos colados
  na descrição do ClickUp (502 e 146 linhas, com CA-01..CA-10, contratos, tarefas e matriz de
  rastreabilidade). Mesmo assim o Intake gravou `PRD.md` vazio e os avisos "PRD não recuperado" e
  "Critérios de aceite não identificados textualmente".
- **Custo:** o aviso induz a `BLOCKED` por falta de PRD. Eu mesmo previ `BLOCKED` para as duas antes
  de abrir os arquivos; só não errei o parecer porque li a descrição inteira. Um agente que confie
  no aviso bloqueia tarefa pronta.
- **Proposta:** a heurística de `record_for` deve reconhecer PRD embutido — cabeçalho `# ... PRD`,
  presença de tabela de critérios de aceite (`CA-\d+`), seções numeradas de requisitos — e só então
  declarar ausência. Enquanto não houver, o aviso deveria dizer "PRD não identificado pela
  heurística; conferir a descrição" em vez de "não recuperado".

### M-04 · Título do ClickUp não descreve o escopo real

- **O que aconteceu:** "Select Unidades" é, na verdade, uma mudança de cascata em duas telas e duas
  camadas, com service novo e três contratos. "Retirar Campos do demonstrativo" é a substituição de
  `valorDelta` por `valorFinal` em quatro pontos, mais mudança de contrato no backend; a palavra
  "demonstrativo" não aparece no documento.
- **Custo:** priorização e dimensionamento errados por quem lê só o Inbox. O `MAESTRO-INBOX.md`
  mostra apenas o título.
- **Proposta:** o brief deveria extrair o título do documento embutido (primeiro `# ` da descrição)
  e exibi-lo ao lado do título do ClickUp quando diferirem.

### M-05 · Vínculo PRD ↔ tarefa é só uma colagem

- **O que aconteceu:** os dois PRDs declaram "solicitação do usuário em 2026-11-26 (sem tarefa no
  ClickUp)". Foram escritos fora e colados na descrição. O `source_hash` muda a cada reedição da
  descrição, o que invalida parecer e ACK anteriores.
- **Risco concreto:** os hashes das duas tarefas mudaram entre 19:55 e 21:09 desta mesma sessão.
  Parecer emitido às 19:55 estaria morto às 21:09 sem ninguém perceber.
- **Proposta:** o Inbox deve destacar mudança de `content_sha256` em tarefa já avaliada como evento
  de primeira classe ("REVISÃO SUPERSEDIDA"), não como simples `updated_id`.

### M-06 · Escopo mudou 12 → 2 sem nenhum sinal no fluxo

- **O que aconteceu:** dez tarefas saíram de `EM PROGRESSO` entre dois runs separados por ~1h. O
  pipeline só percebeu na ressincronização, e a primeira leitura parecia falha de sincronização.
- **Custo:** foi preciso um `GET /api/v2/task/{id}` direto, sem filtro, em três tarefas, para
  separar saída real de artefato de paginação. Sem essa verificação o risco era arquivar dez
  tarefas vivas.
- **Proposta:** tornar essa verificação parte do procedimento. Quando `left_active` passar de um
  limiar (ex.: metade do lote), o Intake deve confirmar por `GET` direto uma amostra **antes** de
  gravar as saídas, e registrar a confirmação na evidência.

### M-07 · `maestri ask` trunca prompt longo em silêncio

- **O que aconteceu:** dois despachos ao Intake com prompt multilinha longo não chegaram: um ficou
  como texto solto na caixa de entrada do terminal (`› MAES`), outro não executou nada. Nenhum erro
  foi reportado — o comando retornou normalmente.
- **Custo:** um despacho perdido sem sinal; só foi detectado porque conferi o arquivo de saída.
- **Contorno adotado:** escrever o briefing em arquivo e mandar um prompt curto apontando para ele
  (`LF-20261126T210710-94e8536f-briefing-intake.md`). Funcionou nas duas vezes.
- **Proposta:** adotar o briefing-em-arquivo como padrão do fluxo para qualquer despacho não
  trivial, e sempre confirmar execução por artefato, nunca pelo retorno do `ask`.

### M-08 · Despacho não roda desassistido

- **O que aconteceu:** o Intake (Codex) pediu aprovação interativa em praticamente todo comando,
  inclusive `--help` e leituras. Foram ~8 interrupções num único run.
- **Custo:** o Maestro vira operador de prompt de permissão; um run de 12 min exigiu presença
  contínua.
- **Proposta:** acertar o allowlist do terminal do Intake para os comandos recorrentes e
  comprovadamente não destrutivos (`python scripts/lf_telemetry.py`, `python scripts/lf_note_registry.py`,
  `maestri list`, `maestri note read`). Manter aprovação para `note delete`, `note write`,
  `clickup_maestri_intake.py` e qualquer coisa que toque ClickUp.

### M-09 · Escalada indevida para computer-use

- **O que aconteceu:** ao esbarrar na limitação de renomear Nota, o Intake começou a ler a
  documentação de computer-use, caminhando para resolver por GUI. Interrompi e redirecionei.
- **Proposta:** a proibição de GUI/computer-use precisa estar escrita na própria SKILL das etapas de
  publicação, não só no briefing do Maestro. Agente bloqueado tende a escalar de ferramenta em vez
  de reportar.

### M-10 · Infra da fábrica fora do Git

- **O que aconteceu:** `scripts/` e `.lefabrique/` estão no `.gitignore` (linhas 32-33). As duas
  correções desta sessão (M-01 e M-02) não são versionadas; só o registro de entrega é.
- **Consequência:** a correção não viaja. Outra máquina que rode o pipeline reencontra os dois
  bloqueios e não tem como saber que já foram resolvidos.
- **Proposta:** decidir explicitamente. Ou a infra entra no Git, ou passa a ter um pacote de
  distribuição próprio com versão. Hoje ela está num terceiro estado, que é o pior: compartilhada de
  fato, mas sem controle de versão.

### M-11 · Nenhum destino para Nota de tarefa que saiu do filtro

- **O que aconteceu:** as 10 tarefas que saíram deixaram Notas e arquivos órfãos. A skill prevê
  mover para `LF — Histórico`, mas o fichário não existe e não há comando que faça isso em lote.
- **Proposta:** criar o fichário `LF — Histórico` e um comando de arquivamento em lote a partir do
  registry, com confirmação humana única em vez de uma por Nota.

### M-10, M-13 e M-14 — RESOLVIDOS em 2026-11-26 pelo `lf-pacote` 1.0.0

A infra da fábrica virou pacote com versão: `docker-intranet/lf-pacote/`, fonte canônica fora dos
dois repositórios (docker-intranet não é Git), manifesto com `sha256` por arquivo, e
`instalar` / `verificar` / `empacotar`.

- **Distribuição:** 10 skills `lf-*` e 5 scripts, instalados em `docker-intranet/app`,
  `intranetNova` e na worktree `orca/intranetNova/wdx6zfbnen-valor-final`. Os três verificam `OK`.
- **Invisível para o Git:** os caminhos instalados entram no `.git/info/exclude` de cada
  repositório, que é local e nunca viaja num commit. O `.gitignore` versionado não foi tocado.
  Depois da instalação, as skills `lf-*` sumiram do `git status` do backend e nunca apareceram no
  do frontend.
- **Fim da divergência de espelhos:** `.claude/skills/` e `.agents/skills/` passam a sair da mesma
  fonte. Antes eram duas cópias editadas à mão.
- **Frontend passa a ter fábrica:** antes do pacote, `intranetNova` não tinha nenhuma skill `lf-*`.

**Novo passo obrigatório:** toda worktree criada precisa de
`python lf_pacote.py instalar --destino <caminho>` logo após o `git worktree add`. Sem isso o
problema volta, porque `git worktree add` continua materializando só o que é rastreado.

**Regra que passa a valer:** nunca editar skill `lf-*` instalada — a próxima instalação sobrescreve.
Editar em `lf-pacote/conteudo/`, rodar `empacotar` com versão nova, reinstalar. `verificar` acusa
destino divergente.

Registro original dos três problemas, mantido para histórico:

### M-13 · Worktree nasce sem as skills da fábrica

- **O que aconteceu:** o executor `BE-wdx6zfbnen`, recrutado numa worktree criada a partir de
  `main`, reportou "skill `lf-implementar-tarefa` indisponível nesta sessão" e seguiu o despacho
  manualmente. A entrega saiu correta, mas sem a skill.
- **Causa:** as skills da Le Fabrique estão em `.claude/skills/lf-*`, **não rastreadas** pelo Git
  (M-10). `git worktree add` só materializa o que está versionado, então toda worktree nova nasce
  sem elas. Qualquer agente despachado para worktree perde as skills do fluxo.
- **Consequência:** o fluxo programado depende de skills que o isolamento por worktree remove. Hoje
  isso é mascarado pela qualidade do despacho escrito; num despacho menos detalhado, o executor
  improvisa.
- **Proposta:** consequência direta de M-10. Enquanto a infra não for versionada ou distribuída,
  o procedimento de criação de worktree precisa copiar `.claude/skills/` e `scripts/` para dentro
  dela, e o despacho deve conferir a disponibilidade da skill antes de iniciar.

### M-14 · Executor não tem como registrar telemetria na worktree

- **O que aconteceu:** `scripts/lf_telemetry.py` também é não rastreado, então não existe na
  worktree. O executor não registrou `run_id` próprio; a telemetria desta execução ficou só com o
  evento do Maestro.
- **Proposta:** mesma raiz de M-10 e M-13. Ou a worktree recebe `scripts/`, ou o executor reporta
  medidas ao Maestro e o Maestro registra — mas isso precisa estar escrito no fluxo, não
  improvisado.

### M-15 · Worktree de frontend nasce sem `node_modules`

- **O que aconteceu:** o executor `FE-wdx6zfbnen` fez as cinco edições em poucos minutos e depois
  gastou mais de 30 minutos em `npm ci`, porque `node_modules/` não é versionado e a worktree nova
  não o herda. O custo de instalar dependências superou de longe o custo de implementar.
- **Proposta:** incluir a preparação de dependências no procedimento de criação de worktree de
  frontend, antes de recrutar o executor — ou reusar uma worktree de frontend de longa duração em
  vez de criar uma por tarefa. Decidir qual, e escrever no `FROTA.md`.
- **Relacionado:** mesma família de M-13 (o que não é rastreado não viaja para a worktree), mas o
  `lf-pacote` não resolve este caso: `node_modules` não cabe num pacote de skills.

### M-16 · Detecção de "agente ocioso" por leitura de tela é pouco confiável

- **O que aconteceu:** meu monitor interpretou a tela do `FE-wdx6zfbnen` como ociosa enquanto ele
  rodava `npm ci` em segundo plano. Reportei ao usuário que o agente tinha parado sem commitar.
  Estava errado: ele seguia trabalhando.
- **Causa:** `maestri check` devolve a tela do terminal, e a tela muda de forma durante comandos em
  background; qualquer heurística de texto erra.
- **Proposta:** não usar leitura de tela como sinal de conclusão. O sinal confiável é o **artefato**
  — commit novo na branch da tarefa, arquivo de evidência gravado, ou a mensagem de volta do
  próprio agente. Leitura de tela serve só para responder pedido de permissão.

### M-12 · Gate de recurso não cobre entrega que cruza camadas

- **O que aconteceu:** as duas tarefas prontas exigem backend **e** frontend. Nesta sessão só o
  repositório backend está aberto; `intranetNova` não é acessível. Não há como despachar a trilha FE.
- **Consequência:** nenhuma das duas pode ser entregue por inteiro aqui, só as fatias backend.
- **Proposta:** o contrato de execução deve declarar as camadas exigidas e o Maestro deve recusar o
  despacho quando faltar repositório, em vez de descobrir isso no meio do planejamento.
