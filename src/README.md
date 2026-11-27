# La Fabrique V6

**Versão: 6.0.0-dev.1 — edição de desenvolvimento, 27/11/2026.**

Plataforma de engenharia de software multiagente com Maestri como interface e núcleo Go/SQLite como autoridade de execução. Esta entrega é um recorte funcional da arquitetura integral de 170 decisões. Não é a V6 estável, nem uma release candidata integral. Não operar autonomamente sobre a Intranet de produção com esta versão.

## Comece por aqui

1. Leia `RELEASE.md` e `docs/RELATORIO-VALIDACAO.md`, que distinguem o executável real das funcionalidades pendentes.
2. Consulte `docs/pdf/01-MANUAL-TECNICO.pdf` para a arquitetura e `docs/pdf/06-APENDICE-DECISOES.pdf` para todas as 170 decisões. A matriz CSV está em `docs/MATRIZ-RASTREABILIDADE.csv`.
3. No Windows, extraia o pacote Windows em pasta nova. Leia o manual II. A partir da raiz extraída, execute o comando de instalação do bloco abaixo. Não apagar V5 nem adotar recursos existentes sem reconciliação.
4. O instalador e executável Windows são preparados, mas ainda não executados em Windows real. Comece pelo diagnóstico e por dados/repos temporários; não pelo projeto corporativo real.

```powershell
.\installer\Install-LaFabrique.ps1 -AddToPath
lf version
lf doctor --project intranet
```

## Recorte funcional

- CLI Go compilada para Linux e Windows x64; ponte SQLite por Python 3.10+ stdlib.
- Intake read-only ClickUp e Jira Cloud com fixtures, snapshots, hashes de conteúdo/metadados e revisão. Sem mudança de status externo.
- Persistência transacional, contratos JSON, DAG, locks por role e recurso, briefings por arquivo, criação de worktrees, verificação de commits e execução de testes locais configurados.
- `lf quality` retesta trilhas, enumera gates faltantes e não libera publicação. `lf recover` preserva locks incertos; `lf observer` consulta PRs registradas, sem limpeza. Backup SQLite consistente.
- Oito responsabilidades, onze skills ativas, dez prompts e blueprint do canvas. O blueprint não é Partitura nativa.

## Comandos disponíveis

`lf help` lista a interface real. O fluxo assistido é `sync → next → accept-plan → next-task → accept-task → quality`. `lf run` nesta versão apenas despacha planejamento mediante configuração verificada; não implementa o lote autônomo completo.

## Build da fonte

```bash
go test ./...
go vet ./...
go build -o bin/lf ./cmd/lf
python3 -S -m unittest discover -s tests -v
GOOS=windows GOARCH=amd64 CGO_ENABLED=0 go build -trimpath -o bin/lf.exe ./cmd/lf
```

No Windows use `go build -o bin/lf.exe ./cmd/lf` e `python -S -m unittest discover -s tests -v`.

## Segurança

Sem GitHub Actions/CI criado, sem merge, sem push automático, sem exclusão de branches/worktrees/containers e sem escrita em banco. Suítes unit/fixture são configuradas somente após comprovar segurança no projeto. A aplicação ainda não é um sandbox de OS ou de rede. Não habilite flags de integração real sem preflight. A criação de worktree é operação local; preserve toda alteração não entregue.

## Histórico

`legacy-v5/` é referência de código e conhecimento, não instalação ativa; `reference/` contém relatórios históricos fornecidos. Não reutilize instruções V5 que contradigam decisões V6. Instalação limpa e nenhuma migração automática. O Orca e lf-pacote 1.0.0 reais precisam ser obtidos antes da integração.
