# Manual operacional e diagnóstico

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

## Operação disponível na dev.1

A operação integral autônoma é o alvo, mas esta versão termina na validação local. O fluxo abaixo é assistido por comandos e agentes; não simula Draft PR. Use primeiro dados fictícios e um repositório temporário, não a Intranet real.

```powershell
lf project init --project validacao-offline
lf doctor --project validacao-offline
```

Configure o `project.json` desse projeto com um repo Git temporário, fixture ClickUp/Jira e suíte local segura. O teste automatizado `tests/test_engine.py` faz exatamente esse cenário sem laboratório separado. Não use fixture na base de um projeto live: a origem é vinculada ao SQLite. `lf sync --project validacao-offline --fixture "C:\caminho\fixture.json"` importa tarefas, e `lf status` mostra estados. Não faz chamada externa em fixture.

### Planejamento

```powershell
lf next --project validacao-offline
```

O resultado JSON indica `issue`, `run_id`, `briefing` e `result`. O Tech Lead lê o arquivo de briefing e grava o resultado no caminho indicado (usar escrita temporária + rename). Use `templates/result-plan.example.json`, preenchendo todos os valores reais. O contrato deve listar SHA base real, risco, tarefas, dependências, paths, suítes e critérios. Um agente bloqueado retorna `outcome=BLOCKED` e motivo, não inventa plano. Valide com:

```powershell
lf accept-plan --project validacao-offline --issue ID --run RUN_ID --file "C:\caminho\result.json"
```

O motor valida identidade, revisão, hashes, DAG e testes. O plano validado entra em READY. Se conteúdo mudar, a aprovação antiga não vale. Não substitua contrato no disco manualmente; o SQLite contém o plano oficial.

### Implementação por trilha

```powershell
lf tasks --project validacao-offline
lf next-task --project validacao-offline --issue ID --task FE-01
```

O comando retorna worktree e briefing. Vincule agente à worktree correta; confirme branch e HEAD. O motor impede reserva concorrente da mesma role/recurso declarado e dependências não concluídas. A worktree pode ser criada antecipadamente pelo comando `lf worktree --issue ID --task FE-01`, sem editar o repositório principal. Não use a estação de outro projeto. O implementador altera arquivos autorizados, cria testes conforme política, faz commit local, grava result.json e encerra atividade na worktree.

```powershell
lf accept-task --project validacao-offline --issue ID --run RUN_ID --file "C:\caminho\result.json"
```

O Engine verifica commit real, descendência, delta desde SHA inicial, paths, status limpo e executa a suíte. Se teste reprovar, BLOCKED. `VALIDATING` significa somente todas as subtarefas locais concluídas. Não significa PR pronta.

### Testes e Quality Gate local

```powershell
lf git-check --project validacao-offline --issue ID --repo app --track frontend
lf test --project validacao-offline --issue ID --repo app --track frontend --suite unit
lf quality --project validacao-offline --issue ID
```

Use `lf test` isoladamente apenas com sessão parada (a versão atual não controla todo subprocesso manual externo). `lf quality` reexecuta suítes finais de cada trilha e escreve quality.json. A publicação permanece bloqueada por reviews e integração final pendentes; não há `lf publish`. Não abra PR manualmente como se a La Fabrique tivesse aprovado a entrega.

### Pausa, retomada e recuperação

```powershell
lf pause --project intranet
lf recover --project intranet
lf resume --project intranet
lf inspect --project intranet --issue ID
lf report --project intranet
```

Pausa impede novas reservas, não mata agente ativo. Recover lê artefatos existentes e verifica a tentativa; ausência de resultado significa estado incerto e lock preservado. Se a sessão morreu sem resultado, não edite SQLite nem remova worktree; registre evidência e reconcilie manualmente. `lf retry` só reinicia planejamento de Issue elegível bloqueada que não tem tentativa de implementação registrada; não redefine código desenvolvido. Resultado malformado deve ser corrigido no arquivo correspondente; não reenvie ask sem confirmar sessão anterior.

## Observer e backup

Se desejar testar consulta somente leitura, registre manualmente `projects/<project>/issues/<ID>/delivery/pull-requests.json` como array de `{repo,number,head_sha,base,branch}`. Os aliases devem corresponder a `project.json`; use SHA/branch reais. `lf observer --project intranet` consulta `gh api repos/owner/repo/pulls/number` e registra `LF-OBSERVER.json`. MERGE_REPORTED_NEEDS_REMOTE_VERIFICATION não autoriza limpeza. Não há atualização de status do ClickUp/Jira. PR fechada sem merge é preservada. `lf backup --project intranet` copia SQLite com integrity_check.

## Troubleshooting baseado na V5

| Sintoma | Diagnóstico / ação segura |
|---|---|
| M-01/M-02 Nota duplicada ou ID impossível | Nome estável LF-ISSUE-ID; não usar suposto ID de Nota; consultar help e vínculo. |
| M-03/M-04 PRD vazio, título enganoso | Ler descrição original e CA; heurística não é prova de ausência. |
| M-05 revisão mudou | Conferir hash e revisão; não reutilizar aprovação antiga. |
| M-06 muitas tarefas sumiram | Desabilitar despacho das ausentes, GET direto; preservar dados. |
| M-07 ask retorna mas agente não conclui | Arquivo curto de referência, resultado estruturado, lock preservado. |
| M-08 permissões recorrentes | Validar allowlist por responsabilidade; não liberar acesso irrestrito. |
| M-09 limitação CLI/GUI | Registrar capacidade não suportada, usar representação manual, não inventar ID. |
| M-10/M-13/M-14 skill ou telemetria ausente | Usar release central; não copiar instalação antiga silenciosamente; verificar lf-pacote real. |
| M-11 Notas órfãs | Preservar histórico, reconciliar por ID; não apagar indiscriminadamente. |
| M-12 repo FE/BE faltante | Gate do contrato rejeita alias ausente; configurar repo correto. |
| M-15 npm ci lento | Alvo: cache compatível e preparação antecipada; dev.1 não executa isso. |
| M-16 terminal parece ocioso | A tela não prova conclusão; consultar resultado/commit/processo. |
| API aponta para BE incorreto | Reprovar ambiente; não usar fallback 9080; revisar proxy e mounts. |
| Banco local não comprovado | Não iniciar serviço/teste B/C; providenciar verificador e conta de teste. |

## Quando parar

Pare uma operação se faltar segurança, se houver alteração não commitada de terceiros, sessão incerta, banco remoto ou base divergente. Preserve estado e evidências; não faça reset --hard, clean -fdx, worktree remove --force, docker system prune, merge ou push direto. Uma operação técnica não confirmada não se transforma em “entrega concluída”.

## Autorizar os contratos do lote no Windows

No terminal do operador, execute `lf preview-batch --project intranet` para identificar as Issues elegíveis. Com `lf approve-batch --project intranet`, confira o texto de cada contrato e os repositórios e caminhos permitidos. Digite `APROVAR`, um espaço e o hash apresentado. A confirmação vale para a revisão e o contrato exibidos. Quando uma Issue muda durante a conferência, a transação rejeita o lote inteiro. Após uma revisão de conteúdo, confira o contrato atualizado.

O LF Maestro e os demais agentes devem encaminhar a confirmação ao operador. A confirmação por terminal pressupõe controle de acesso ao computador e ao diretório operacional. O programa ainda requer isolamento de permissões por papel para resistir a um processo que tenha acesso direto ao SQLite.

O estado operacional e seus backups passam pela verificação do volume local. No Windows, mantenha o diretório operacional em unidade fixa sem redirecionamentos por junção ou links. As verificações da Intranet e do isolamento do banco por Issue têm validação independente.

## Teste isolado de escrita MySQL no Windows

Na raiz dos fontes, execute `python ".\scripts\mysql_isolation.py" --issue LF-OFFLINE-DB`. O comando usa a imagem local mysql:8.0 pelo seu identificador imutável. Confere o canal nomeado do Docker Desktop e cria um container novo com rede desativada, raiz somente leitura e arquivos de dados em tmpfs. O teste confirma a identidade do container antes das operações, conecta pelo socket interno, cria uma tabela de teste, insere o valor 17 e lê o resultado. Ao concluir, confere novamente a propriedade do recurso e remove apenas o container criado para essa execução.

O resultado da execução no Windows está em `mysql-isolation-evidence.json`. O teste cobre o banco efêmero MySQL isoladamente. A aplicação Laravel, SQL Server, migrations, seeds, login e revisão de tela ainda requerem validação integrada.

## Revisar e integrar no Windows

Com a Issue em VALIDATING, execute `lf start-review --project intranet --issue ID --repo ALIAS --track frontend`. O JSON de saída indica a worktree, o despacho, o arquivo de resultado e o identificador da execução. O revisor ocupa a vaga da especialidade e deve trabalhar no commit indicado.

O revisor lê `review.json`, mantém os campos de vínculo e grava `result.json` ao lado dele. Preencha `outcome` com PASS ou CHANGES_REQUIRED, `findings` com o parecer técnico e `checks` com um texto para cada critério do contrato. Para aprovação de frontend, use o Chrome DevTools MCP isolado, salve a evidência como `screenshot.png` e identifique o navegador em `browser` com o valor `chrome-devtools-mcp`. O Engine verifica a estrutura da evidência e a correspondência com o despacho. A procedência da captura depende da sessão real do revisor.

Execute `lf accept-review --project intranet --issue ID --run RUN`. Para verificar todos os testes e pareceres, use `lf quality --project intranet --issue ID`. O resultado READY_FOR_LOCAL_INTEGRATION habilita `lf integrate --project intranet --issue ID --repo ALIAS`. Em caso de conflito entre trilhas, o Integrador recebe o bloqueio antes de criar a branch final. A integração executa as suítes presentes no contrato na worktree final e grava a evidência no diretório da revisão. A cobertura das suítes depende do catálogo de testes do projeto.
