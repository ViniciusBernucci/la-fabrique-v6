# Autonomia do fluxo Le Fabrique — diagnóstico e proposta

> Relatório do LF Maestro, 2026-11-27. Base factual: a entrega `wdx6zfbnen` de ponta a ponta
> (backend `901414f7`, frontend `d4e3211`), a telemetria de `.lefabrique/observabilidade/` e a
> inspeção direta do ambiente desta máquina. Complementa `MELHORIAS-PENDENTES.md` (M-01..M-16);
> não repete o que já está lá, referencia.
>
> **Nada aqui é para aplicar automaticamente.** Cada onda precisa da sua decisão.

---

## 1. O achado que muda o diagnóstico

A fábrica parou hoje por falta de ambiente para o teste de tela. Fui atrás da causa e encontrei
isto:

**A infraestrutura que resolve o problema já existe nesta máquina, pronta, testada e em uso — e o
fluxo Le Fabrique não sabe que ela existe.**

`docker-intranet/orca-worktrees/` contém:

| Arquivo | O que faz |
| --- | --- |
| `setup-backend-worktree.mjs` | sobe um stack Docker dedicado para a worktree de backend |
| `setup-frontend-worktree.mjs` | aloca porta, acha a worktree de backend irmã, gera `proxy.conf.json` apontando para ela e sobe o `ng serve` |
| `docker-compose.worktree.yml` | `intranet-<chave>-app` + `intranet-<chave>-web`, isolados, na rede do stack principal |
| `lib/ports.mjs` + `ports-registry.json` | pool de portas (frontend 4201-4210, backend 9081-9090), uma por worktree |
| `lib/discover-pair.mjs` | parear frontend ↔ backend **pelo nome da pasta da worktree** |
| `start-ng-serve.ps1` | sobe o dev server em background, com log em arquivo e PID registrado |
| `teardown-worktree.mjs` | derruba o ambiente ao fim |

Seis ambientes de branch já estão registrados em `ports-registry.json` (`feat-co-tabela-precos` na
4201/9082, `fix-co-comercial-obras` na 4202/9081, e mais quatro).

E as duas worktrees da tarefa de hoje existem, com a **mesma chave**, exatamente como o pareamento
exige:

```
orca/app/wdx6zfbnen-valor-final           901414f7  feat/wdx6zfbnen-change-order-valor-final
orca/intranetNova/wdx6zfbnen-valor-final  d4e3211   feat/wdx6zfbnen-change-order-valor-final
```

Ou seja: **um comando** resolveria tudo que faltou.

```bash
node "docker-intranet/orca-worktrees/setup-frontend-worktree.mjs" --key wdx6zfbnen-valor-final
```

Ele subiria o backend da branch certa numa porta própria, geraria o proxy do frontend apontando
para esse backend, e subiria o `ng serve` da worktree. O que eu reportei como bloqueio — "o
container monta o checkout principal, que está em outra branch" — é um problema que esta máquina
já resolveu há várias branches.

Pior: `start-ng-serve.ps1` tem no comentário, por escrito, a armadilha do `src/app/version.ts`
gerado e gitignored — **a mesma que fez o executor `FE-wdx6zfbnen` falhar o primeiro build hoje**.
A solução estava documentada a dois diretórios de distância.

**Conclusão do diagnóstico.** A barreira principal para autonomia não é capacidade técnica nem
ferramenta faltante. É que a fábrica Le Fabrique foi construída **ao lado** da infraestrutura do
projeto, sem conhecê-la. Antes de escrever qualquer automação nova, o ganho maior está em conectar
o que já existe.

---

## 2. Onde o humano foi exigido nesta tarefa, e por quê

Inventário honesto das intervenções de hoje, cada uma com a causa e se é eliminável.

| # | Intervenção humana | Causa | Eliminável? |
| --- | --- | --- | --- |
| 1 | Retomar a sessão do Maestro ("continue de onde parou") | o estado vivia na conversa, não em arquivo de fila | **Sim** — §5.1 |
| 2 | Aprovar o contrato de execução | gate de produto | **Não, e não deve ser** — §6 |
| 3 | Reempurrar o executor FE, que parou antes de validar e commitar | nenhum sinal de "execução incompleta"; `maestri ask` retorna sucesso mesmo com despacho perdido (M-07) | **Sim** — §5.2 |
| 4 | Subir o ambiente para o teste de tela | o fluxo não conhece `orca-worktrees/` | **Sim** — §3 |
| 5 | Diagnosticar que o ambiente subido era o errado | ninguém verifica se o backend servido é o da branch da tarefa | **Sim** — §3.3 |
| 6 | Executar o próprio teste de tela | não existe teste de tela automatizado | **Sim, majoritariamente** — §4 |
| 7 | Decidir o destino das Notas órfãs (M-11) | operação destrutiva | **Não** — §6 |

Cinco das sete são elimináveis. As duas que restam são exatamente as que **devem** exigir
julgamento humano.

---

## 3. Onda 1 — Gate de ambiente (a que destrava o teste de tela)

Sem ambiente correto de pé, teste de tela não roda — nem manual, nem automático. Esta onda é
pré-requisito de tudo em §4.

### 3.1 A criação de worktree passa a usar `orca-worktrees`

O `FROTA.md` hoje manda criar worktree com `git worktree add` + `lf_pacote.py instalar`. Faltam dois
passos. O procedimento completo passa a ser:

```bash
# 1. as duas worktrees, MESMA CHAVE nos dois repositórios  ← o pareamento depende disso
git -C <backend>  worktree add -b feat/<chave> "…/orca/app/<chave>"           main
git -C <frontend> worktree add -b feat/<chave> "…/orca/intranetNova/<chave>"  main

# 2. fábrica (skills + scripts) nas duas
python lf_pacote.py instalar --destino "…/orca/app/<chave>"
python lf_pacote.py instalar --destino "…/orca/intranetNova/<chave>"

# 3. dependências do frontend  ← M-15: foi aqui que se perdeu meia hora
#    (ver 3.2: a decisão entre `npm ci` e reuso de node_modules ainda é sua)

# 4. ambiente de pé, isolado, com proxy correto  ← o passo que faltava por completo
node "…/docker-intranet/orca-worktrees/setup-frontend-worktree.mjs" --key <chave>
```

A chave da worktree **não deve ser** `<task_id>-<assunto>` livre como hoje
(`wdx6zfbnen-valor-final`). Funcionou por sorte — a mesma string foi usada nos dois repositórios.
Proponho fixar a regra: **a chave é o `task_id` puro**. É único por construção, é o que já
identifica a Nota (`LF-ISSUE-<task_id>`), o contrato e a avaliação. Uma chave só, do ClickUp ao
container.

### 3.2 Resolver `node_modules` de uma vez (M-15)

`npm ci` numa worktree nova custou mais que implementar a tarefa inteira. Três saídas, em ordem de
preferência minha:

1. **Pool de worktrees de longa duração** (`fe-01`..`fe-04`), com `node_modules` já instalado,
   alugadas por tarefa e devolvidas com `git switch`. Elimina o custo por completo. Exige um
   arquivo de aluguel para não dar colisão — é o mesmo padrão do `ports-registry.json`, que já
   funciona.
2. **Hardlink/junction** do `node_modules` do checkout principal. Barato, mas frágil no Windows e
   quebra quando `package-lock.json` diverge entre branches.
3. **Manter `npm ci`**, mas disparado no passo 1, em background, antes de recrutar o executor. Não
   elimina o custo; só tira o agente da espera.

Eu recomendo a 1. A 3 é o mínimo aceitável.

### 3.3 Trava de ambiente — o erro de hoje nunca mais passa calado

Isto é o item mais barato e de maior retorno do relatório inteiro.

Antes de qualquer teste de tela, o fluxo **prova** que o ambiente é o da tarefa. Hoje eu só
descobri a divergência porque fui ler `Change::listar()` dentro do container. Isso tem que ser um
comando, não um ato de atenção.

Proposta: `orca-worktrees/verificar-ambiente.mjs --key <chave>`, que falha com saída diferente de
zero se qualquer item não bater:

- o container `intranet-<chave>-app` existe e está `running`;
- o `git rev-parse HEAD` **dentro do container** é igual ao HEAD da branch da tarefa no backend;
- o frontend responde HTTP 200 na porta alocada;
- o `proxy.conf.json` da worktree aponta para a porta de backend registrada para **essa** chave;
- uma requisição real ao endpoint da tarefa atravessa o proxy e volta com o contrato esperado.

O último item merece destaque. Para `wdx6zfbnen`, bastaria:

```
GET http://localhost:<porta-fe>/api/change-order  →  o primeiro item contém a chave "valorFinal"
```

Essa única asserção teria pegado o problema de hoje em dois segundos, em vez de depois de um
revisor reprovar sete critérios de aceite por falso negativo. **O contrato de execução passa a
declarar essa asserção**, e ela vira a condição de entrada da etapa de review.

Enquanto `verificar-ambiente` não passar, o Maestro não despacha revisão — e, principalmente, **não
pede ambiente ao humano sem antes tentar subir sozinho**.

---

## 4. Onda 2 — Testes de tela automáticos

Este é o pedido central. Vou separar o que dá para automatizar com segurança do que não dá, porque
tratar os dois como a mesma coisa é como se perde a confiança no resultado.

### 4.1 O problema real não é o navegador — é o dado

O Chrome DevTools MCP já está configurado nesta máquina (`chrome-devtools` no `~/.claude.json`), e
a skill `lf-revisar-frontend` já sabe dirigi-lo. Dirigir o navegador **não é o gargalo**.

O gargalo é que uma revisão visual dirigida por agente contra dados reais não é verificação: é
observação. O agente olha a tela, vê números, e conclui. Se a lista não tiver nenhuma CO com
`valorFinal` nulo, RN-03 simplesmente não é testada — e o relatório vai dizer "aprovado" do mesmo
jeito. Não é desatenção do agente; é ausência de controle sobre o dado.

E tem a trava de `banco.md`, que é séria: **`sqlsrv_NEW_CRM` e `sqlsrv_CRM` resolvem para o mesmo
banco físico nesta máquina**. Teste de tela que cria, aprova ou cancela Change Order para montar
cenário está escrevendo no banco que a regra protege. Isso não é negociável e não é contornável com
cuidado — é contornável com arquitetura.

Daí a proposta em duas camadas.

### 4.2 Camada A — Teste de tela com rede interceptada (autônomo, determinístico, seguro)

**O que é.** Playwright abre a aplicação real, servida da worktree da tarefa, mas **toda chamada a
`/api/**` é interceptada e respondida por fixture**. Nenhum byte sai para o SQL Server. O Angular
é o de verdade: roteamento, template, pipes, ordenação, `@if`, CSS — tudo real.

**Por que isso resolve de fato.** Os critérios de aceite da Le Fabrique são, na enorme maioria,
afirmações sobre renderização a partir de um estado conhecido. Exatamente o que esta camada testa,
e com cenário escolhido em vez de sorteado. Os CA de `wdx6zfbnen` viram isto:

| CA | Fixture | Asserção na tela |
| --- | --- | --- |
| CA-01 | CO com `valorFinal: 125000` | KPI de Visualizar tem rótulo "Valor" e texto `R$ 125.000,00` |
| CA-02 | idem | o card Impacto Financeiro **não** contém "Valor Delta"; contém "Valor Original" e "Valor Final" |
| CA-03 | lista de 3 COs | cabeçalho da coluna é "Valor"; as células batem com `valorFinal` |
| CA-04 | lista com `valorFinal` embaralhado | clicar no cabeçalho ordena por `valorFinal`, não por `valorDelta` |
| CA-05 | CO com `valorFinal: null` | KPI e célula mostram "—" |
| CA-06 | idem, viewport mobile | o card **omite** a linha de valor |
| CA-07 | item em Aprovações | mostra `valorFinal`; omite quando nulo |
| CA-09 | tela `nova` | regressão: screenshot idêntico à base |

Note CA-05 e CA-06: são os que a revisão com dados reais provavelmente **não** testaria, porque
dependem de existir uma CO sem valor final no banco naquele momento.

**Propriedades.** Roda em CI local sem banco, sem Docker de backend, em segundos. É determinístico
— mesma entrada, mesmo resultado, sempre. Pode rodar no gate do executor, antes do commit, não só
depois.

**Limite, dito com todas as letras.** Esta camada **não prova integração**. Se o backend devolver
`valorFinal` como string `"125000.00"` em vez de número, a fixture não pega — é precisamente o
risco que o próprio registro de entrega de hoje levantou sobre o `toLocaleString` com decimal do
`sqlsrv`. Quem pega isso é a Camada B.

**Custo.** Playwright não está instalado (`package.json` tem só `vitest ^4.0.8`). Entra como
devDependency **do `testes-locais/`, fora do Git**, coerente com `codigo.md` — teste não entra no
repositório. Estimo 1 dia para o harness + helpers de fixture, e depois ~30 min por tarefa para
escrever os specs dos CA.

### 4.3 Camada B — Verificação de contrato read-only (autônoma, sem tocar em escrita)

**O que é.** Contra o ambiente real da worktree (o de §3), apenas `GET`, apenas leitura. Valida o
que a fixture não pode validar: que o endpoint responde, que o campo existe, e **que o tipo é o
esperado**.

```
GET /api/change-order
  → 200
  → body[0] tem a chave "valorFinal"
  → typeof body[0].valorFinal ∈ {number, null}     ← pega o decimal-como-string
  → o contrato em .claude/context/api-contracts/change-order-listar.md bate com a resposta
```

**Trava de banco, explícita.** Só verbo `GET`. A suíte falha antes de executar se o spec contiver
`POST`/`PUT`/`PATCH`/`DELETE` — mesma mecânica da `travaDeAmbiente()` que o `testes-locais/rodar.sh`
do frontend já aplica aos specs de unidade. O padrão existe e funciona; é só estendê-lo.

**Fluxos de escrita ficam de fora.** Criar CO, aprovar, cancelar — nada disso é automatizado
enquanto o banco local for fisicamente o mesmo do `sqlsrv_CRM`. Automatizar escrita aqui seria
trocar autonomia por risco de dado real, e isso é um mau negócio. Se um dia houver um SQL Server de
teste de verdade, separado, essa decisão se reabre. Hoje, não.

### 4.4 O que sobra para o Chrome DevTools MCP

Não é descartar a skill `lf-revisar-frontend` — é dar a ela o trabalho que só ela faz:

- **julgamento visual**: alinhamento, truncamento, contraste, quebra de layout em larguras reais;
- **exploração**: o que um teste escrito não previu;
- **triagem de falha**: quando a Camada A reprova, abrir a tela e explicar o porquê.

Isso é revisão de verdade, feita sobre um resultado já verificado, e não a verificação em si.

### 4.5 A mudança de processo que sustenta as duas camadas

Hoje o tech-lead escreve CA em prosa ("o KPI deve mostrar o Valor Final"). O revisor interpreta.
Interpretação é onde a autonomia morre.

**Proposta:** o contrato de execução passa a trazer, para cada CA, três campos fechados:

```yaml
CA-05:
  descricao: "valorFinal nulo exibe travessão no KPI e na coluna"
  camada: A                                   # A=fixture | B=contrato | H=humano
  fixture: co-valor-final-nulo
  assercao: 'kpi("Valor").texto == "—"'
```

Quem escreve o CA declara **como ele será verificado**. CA que não couber em A nem em B é marcado
`H` e vai para a fila do humano — explicitamente, em vez de silenciosamente. Com isso o executor
gera os specs direto do contrato, e o gate deixa de depender de alguém lembrar de olhar.

---

## 5. Onda 3 — Fechar o loop do orquestrador

Ambiente e testes resolvidos, o que ainda exige humano é a costura entre agentes.

### 5.1 A fila vira arquivo, não conversa

Hoje o estado de execução mora na minha conversa. Você teve que me dizer "continue de onde parou", e
eu reconstruí tudo lendo `git status` e timestamps de arquivo. Funcionou, mas é frágil e caro.

Proposta: `.lefabrique/fila/<task_id>.json`, append-only, com a máquina de estados explícita:

```
AVALIADA → CONTRATO_PUBLICADO → AUTORIZADA → EXECUTANDO_BE → EXECUTANDO_FE
         → AMBIENTE_OK → TESTES_A_OK → TESTES_B_OK → REVISAO_VISUAL → CONCLUIDA
```

Cada transição carrega `run_id`, timestamp e **o artefato que a prova** (sha de commit, caminho de
log, código de saída). Qualquer sessão nova lê o arquivo e sabe onde está, sem arqueologia. É o
mesmo princípio do `ports-registry.json`, que já provou funcionar aqui.

### 5.2 Conclusão se prova por artefato, nunca por tela (consolida M-07 e M-16)

Dois incidentes desta sessão têm a mesma raiz:

- M-16: li a tela do `FE-wdx6zfbnen`, concluí que estava ocioso, reportei errado — ele rodava
  `npm ci`;
- hoje: o executor parou antes de validar e commitar, e `maestri ask` voltou sucesso. Ninguém
  percebeu até eu abrir o `git log` da worktree.

Regra: **o Maestro nunca conclui etapa por leitura de tela nem por retorno de `ask`.** Conclui por
artefato — commit novo, arquivo de evidência gravado, código de saída registrado. O `ask` serve
para disparar; a prova é sempre o arquivo. Combinado com a fila de §5.1, dá um verificador simples
que roda em laço e empurra a tarefa sozinho:

```
a cada N minutos:
  para cada tarefa em EXECUTANDO_*:
    se o artefato esperado existe  → avança o estado, dispara a próxima etapa
    se passou do tempo limite      → registra ERROR com evidência e chama o humano
```

Isso elimina a intervenção #3 da tabela de §2 — a mais irritante das sete, porque é pura babá.

### 5.3 Despacho por arquivo, sempre (M-07)

Já foi adotado como contorno e funcionou nas duas vezes. Vira regra: todo despacho não trivial é um
arquivo de briefing, e o `ask` só aponta para ele. `maestri ask` truncar prompt longo em silêncio é
um modo de falha conhecido — não se contorna com prompt mais curto, se contorna não dependendo dele.

### 5.4 Allowlist dos terminais (M-08)

~8 pedidos de permissão num único run transformam o Maestro em operador de diálogo. Liberar o que é
comprovadamente não destrutivo: `lf_telemetry.py`, `lf_note_registry.py`, `maestri list`,
`maestri note read`, `git status/diff/log/show`, `verificar-ambiente.mjs`, `npx ng build`,
`npx ng test`, `npx playwright test`. Mantém aprovação: `note delete`, `note write`,
`clickup_maestri_intake.py`, qualquer `git` que escreva, qualquer `docker` que derrube serviço,
qualquer coisa que toque ClickUp ou banco.

---

## 6. O que eu recomendo **não** automatizar

Autonomia tem um limite saudável, e passar dele é como se perde a confiança no sistema inteiro.

- **Aprovação do contrato de execução.** É decisão de produto. Agente nenhum deve se autoautorizar,
  e `READY_FOR_GATE` de uma skill não é aprovação — já está escrito no papel do Maestro.
- **Push, PR e merge.** `git.md` proíbe, e a proibição é boa.
- **Escrita no banco por teste automatizado.** Enquanto `sqlsrv_NEW_CRM` e `sqlsrv_CRM` apontarem
  para o mesmo banco físico, não. §4.3.
- **Mudar status, descrição ou comentário no ClickUp.** O ClickUp é fonte não confiável de entrada e
  não deve virar destino automático de saída.
- **Apagar ou mover Nota do canvas** (M-11). Destrutivo e irreversível; confirmação humana única por
  lote, nunca automático.
- **Julgamento visual de qualidade.** Um agente pode afirmar que o texto é "—"; dizer que a tela
  está bonita e legível é outra coisa.

---

## 7. Ordem de execução proposta

| Onda | Itens | Esforço | Intervenção humana que remove |
| --- | --- | --- | --- |
| **1** | §3.1 chave única e `orca-worktrees` no `FROTA.md` · §3.3 `verificar-ambiente.mjs` | ~1 dia | #4 e #5 — subir e conferir ambiente |
| **2** | §4.2 Camada A (Playwright + fixtures) · §4.5 CA com campo de verificação | ~2 dias + 30 min/tarefa | #6 — executar o teste de tela |
| **3** | §5.1 fila em arquivo · §5.2 conclusão por artefato | ~1 dia | #1 e #3 — retomar sessão e empurrar executor |
| **4** | §3.2 `node_modules` · §4.3 Camada B · §5.3 · §5.4 | ~1 dia | custo e atrito, não intervenção |

A Onda 1 sozinha já paga o relatório: é o que faltou hoje, e é majoritariamente **configuração de
algo que já existe**, não código novo.

A ordem importa. Camada A sem a Onda 1 testa contra um ambiente que pode ser o errado — foi assim
que a tarefa de hoje quase recebeu sete reprovações falsas.

---

## 8. Como saber se funcionou

Medir, não achar. Quatro números por tarefa, registrados pela telemetria que já existe:

1. **Intervenções humanas por tarefa.** Hoje: 7 em `wdx6zfbnen`. Meta após a Onda 3: 2 (aprovar
   contrato, revisar visual).
2. **Tempo de parede entre contrato aprovado e `CONCLUIDA`**, separando trabalho de espera por
   humano. Hoje a espera domina.
3. **Falsos negativos de review** — reprovações causadas por ambiente, não por código. Hoje seriam
   7 CA, se eu não tivesse checado o container. Meta: zero, pela trava de §3.3.
4. **Cobertura de CA por camada.** Quantos CA são `A`, `B`, `H`. Se `H` não cair ao longo das
   tarefas, a Onda 2 não está entregando o que promete.

O item 3 é o mais importante. Um agente que reprova entrega boa por ambiente errado destrói a
confiança no fluxo mais rápido do que a autonomia a constrói.

---

## 9. Ressalvas

Coisas que eu não verifiquei e que podem mudar o plano:

- **Não rodei `setup-frontend-worktree.mjs`.** Li o código e o `ports-registry.json`, e os
  containers do `fix-co-comercial-obras` na 9081 são evidência de que funcionou antes. Mas não o
  executei para `wdx6zfbnen-valor-final`, e não vou executar sem sua autorização — ele sobe
  containers e dispara processo em background.
- **Os seis ambientes do `ports-registry.json` estão com PID de `ng serve` registrado, mas nenhuma
  das portas 4201-4205 foi testada.** Pode haver registro órfão de sessão antiga. O
  `verificar-ambiente.mjs` de §3.3 resolveria isso também.
- **Não medi o custo de agente de nada disso.** Todos os "esforços" da tabela de §7 são estimativa
  minha, não medição. Vale o que vale.
- **Playwright no Windows com Angular 21 e `@angular/build`** — não validei a integração. É padrão
  de mercado, mas "padrão" não é "testado aqui".
- **A escolha entre pool de worktrees e `npm ci`** (§3.2) depende de quanto disco você aceita gastar.
  Não tenho esse número.
