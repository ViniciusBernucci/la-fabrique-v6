---
name: lf-publicar-ficharios
description: Reconcilia arquivos Markdown de tarefas com Notas vinculadas e Fichários do Maestri, sem duplicar nós por task_id.
---
# LF — Publicar Notas e Fichários

## Objetivo
Expor documentação do ClickUp como páginas navegáveis dentro do Maestri: `LF — Controle ClickUp`, `LF — Issues em progresso`, `LF — Observabilidade`.

## Procedimento
1. Ler `.lefabrique/intake/manifest.json`, `issues/<ID>/MAESTRI-NOTA.md` e `.lefabrique/maestri-note-registry.json`.
2. Verificar `maestri --help`, `maestri note --help`, `maestri note import --help` **na versão instalada**; nunca inventar opções.
3. Para um `(workspace, task_id)` sem Nota, **antes de importar** reconciliar notas existentes pelo caminho e nome estável `LF-ISSUE-<ID>` para prevenir duplicação depois de um crash.
4. Importar o `.md` como Nota **vinculada** por comando suportado ou por importação manual; mover para Fichário `LF — Issues em progresso` somente com comandos suportados, ou solicitar operação visual ao administrador.
5. Confirmar no canvas a referência real antes de registrar mapping task_id→nota; uma Nota pertence a um Fichário por vez.
6. Para ID já mapeado, **não importar novamente**: atualização do arquivo Markdown vinculado basta.
7. Para ID que saiu de `EM PROGRESSO`, mover a Nota para `LF — Histórico` quando a UI/CLI permitir e o estado externo estiver reconciliado. Não apagar docs sem aprovação.
8. Publicar também Notas vinculadas `ISSUES-ATIVAS.md`, `MAESTRO-INBOX.md`, `ERROS-DA-FABRICA.md`, `BENCHMARK-DA-FABRICA.md`.
9. Relatar limitações do runtime Maestri e registrar erro quando a importação falhar. Nunca afirmar que uma Nota foi criada sem confirmação.

## Saída
`NOTAS_EXISTENTES`, `NOTAS_CRIADAS`, `NOTAS_PENDENTES`, `FICHARIOS`, `MAPEAMENTOS_CONFIRMADOS`, `ERROS`.
