# Instalação e onboarding

> **Cópia de desenvolvimento em Windows.** O relatório RELATORIO-VALIDACAO.md e a coluna “Evidência da continuação no Windows” da matriz registram as verificações posteriores à dev.1. A homologação ponta a ponta segue pendente.

> **Edição de desenvolvimento 6.0.0-dev.1 — 27/11/2026.** Este manual preserva o desenho aprovado (170 decisões), mas não declara toda a arquitetura implementada. O núcleo disponível é um recorte executável e testável offline. Não utilizar como autorização para publicar PRs, apagar worktrees ou acessar bancos. As capacidades do Maestri, Orca e CLIs instaladas exigem comprovação no Windows.

**Como ler:** “Alvo V6” descreve a especificação. “Dev.1” identifica o que o código entrega agora. Os estados de validação aparecem na matriz. Configuração comprovada pelo usuário e piloto real não foram realizados nesta entrega.

## Pré-requisitos e limites

- Windows 11 x64; Python 3.10+ com `sqlite3`; Git. O binário Go compilado para Windows não requer Go instalado, mas requer Python para a ponte SQLite.
- Para operações futuras reais: GitHub CLI autenticada, Maestri e CLIs autenticadas por assinatura, Docker Desktop, Node e Playwright conforme projeto. Não instalar automaticamente sem aprovação corporativa.
- Instalação limpa, sem migrar dados V5. Preserve trabalhos antigos e PRs abertas. Não executar V5 e V6 concorrentes sobre as mesmas worktrees. Não apagar `.lefabrique` antiga.
- Conferir o manifesto SHA-256 do ZIP, extrair numa pasta nova e verificar permissões de usuário. Não alterar a ExecutionPolicy global.

## Instalar no Windows (PowerShell local)

Abra PowerShell no diretório **extraído** do pacote Windows; não em WSL, SSH ou dentro de container. Use caminhos com espaços entre aspas.

```powershell
Set-Location "C:\caminho\LA-FABRIQUE-V6-WINDOWS"
.\installer\Install-LaFabrique.ps1 -AddToPath
lf version
lf doctor --project intranet
```

Se a política da empresa impedir scripts, peça o procedimento autorizado ao TI; não contorne políticas. Sem `-AddToPath`, chame `& "$env:USERPROFILE\.lafabrique\bin\lf.ps1" ...`. O instalador verifica Python/SQLite, copia release em staging, inicia `lf.exe version` e publica a pasta de versão. Não executa nenhum projeto. O script foi escrito, mas não testado em PowerShell/Windows neste ambiente.

## Onboarding da Intranet

```powershell
$release = "$env:USERPROFILE\.lafabrique\versions\6.0.0-dev.1"
& "$release\installer\Onboard-Project.ps1" -Project intranet
```

Escolha ClickUp, workspace `90132843215`, ID numérico confirmado do responsável, status literal `EM PROGRESSO`. O caminho Backend informado é `C:\Users\vinicius.silva\Documents\Documentos\00 - Dev\docker-intranet\app`; confira a existência local antes de fornecer. Para o Frontend, use o caminho **real** de `intranetNova`, não deduza a pasta. Informe base e remote efetivos; o script usa `git rev-parse --show-toplevel` e não altera Git. Monorepo deve usar um alias único para ambas trilhas. Use root de worktrees externo e não compartilhado com tarefas ativas da V5.

Configure o arquivo `%USERPROFILE%\.lafabrique\projects\intranet\project.json`. `templates/project.example.json` é apenas modelo. A inicialização usa JSON, não YAML, porque o core trabalha sem dependências externas. `factory_version` tem de corresponder ao binário. `live_enabled`, `maestri.verified`, `environment_verified`, `allow_remote_publication` e `allow_remote_delete` permanecem falsos até validação. Não use fixture no projeto de produção: crie outro ID temporário para teste offline, pois a origem fica vinculada à base SQLite.

### Credenciais externas

ClickUp: forneça `CLICKUP_API_TOKEN` ou `CLICKUP_TOKEN` via mecanismo de credenciais autorizado na sessão que rodará o Intake, nunca em arquivo de configuração ou prompt. Jira: `JIRA_EMAIL` e `JIRA_API_TOKEN`, site HTTPS `*.atlassian.net`, JQL explícita. O adaptador realiza leitura apenas. GitHub: sessão `gh` autenticada com acesso mínimo. Não cole segredos na conversa. O processo de testes recebe ambiente restrito e não deve acessar cofres ou rede indevida; isolamento OS ainda necessário.

### Credenciais de login do produto

```powershell
& "$release\installer\Set-LF-Credential.ps1" -Project intranet -Profile default
```

Digite usuário e senha de teste no prompt seguro. A cifra DPAPI é vinculada ao usuário Windows; não é hash e não deve ser compartilhada. Use conta de teste, não pessoal. O runner de login ainda não consome esse cofre nesta dev.1. Não há autenticação automática comprovada.

### Catálogo de testes

Preencha `test_suites` somente após confirmar os comandos reais. Exemplo sintético (não comando da Intranet):

```json
{"frontend-unit":{"repo":"frontend","argv":["node","test-unit.js"],"timeout_seconds":300,"verified_local_safe":true,"mode":"unit"}}
```

`argv` é uma lista de executável e argumentos; não inserir shell encadeado. O flag significa revisão humana do comando, não prova criptográfica de isolamento. Não marcar true se a suíte puder acessar banco real. B/C são proibidas na dev.1. Confirme o comportamento em sandbox de rede e dados sintéticos.

## Preflight do Maestri

Dentro do terminal LF Maestro na UI, execute:

```powershell
& "$release\installer\Probe-Maestri.ps1"
```

Revise a saída de help; o script não altera flags. Verifique se os terminais têm mesmo ambiente de arquivos (Windows local, WSL ou remoto), caminhos absolutos acessíveis e capacidade de enviar mensagem por arquivo. Verifique sessões, troca de cwd, responsabilidade, nomes e conexões. Se falhar, mantenha `maestri.verified=false`; a dev.1 suporta o protocolo manual sem inventar sintaxe de recrutamento.

## Verificar a instalação

`lf doctor --project intranet` localiza ferramentas, abre SQLite e lê flags; localizar executável não comprova autenticação. `lf sync --project intranet` só depois de conferir origem e permissões. Não executar `lf run` com produção ainda: nesta versão só planejamento por Maestri, não lote completo. Use manual IV para a validação local.

## Agendamento e desativação

Observer dev.1 é somente consulta de PRs registradas; se for desejado testar a consulta horária, execute `Register-Observer.ps1 -Project intranet` após confirmar gh e o agendador. Não foi testado aqui e não limpa recursos. Em repos corporativos sem administração, deixe exclusão remota falsa.

`Uninstall-LaFabrique.ps1 -WhatIf` pré-visualiza desativação de tarefas e retirada do PATH; sem `-WhatIf`, desativa acesso, mas preserva releases, projetos, histórico e worktrees. Não remove V5 nem trabalho do produto. `lf backup` gera backup consistente da base; backup de arquivos e restauração completa ainda exigem procedimento assistido.
