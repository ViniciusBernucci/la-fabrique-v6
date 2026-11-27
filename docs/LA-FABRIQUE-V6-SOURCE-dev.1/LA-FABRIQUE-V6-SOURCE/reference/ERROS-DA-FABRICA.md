# Erros de execução da Le Fabrique

**Gerado em UTC:** 2026-11-26T21:09:26+00:00  
**Eventos de erro registrados:** 6

| Evento | Quando (UTC) | Issue | Agente | Etapa | Código | Descrição | Causa confirmada | Hipótese | Evidência |
|---|---|---|---|---|---|---|---|---|---|
| LF-20261126T200522-376510c0 | 2026-11-26T20:05:22+00:00 |  | Intake | publicar-ficharios | 1 | Falhas de leitura inicial e inicializacao do Python no sandbox; consulta pending recuperada com execucao autorizada. | Caminho legado D: ausente; python.exe WindowsApps inacessivel dentro do sandbox. |  | Get-Content -Raw rejeitado; ReadAllText em D: DirectoryNotFound; python NativeCommandFailed. Repeticao autorizada retornou 12 pendencias e exit 0. |
| LF-20261126T205330-590b3783 | 2026-11-26T20:53:30+00:00 |  | Intake | ficharios_preflight | 1 | Leitura inicial de regras falhou; recuperada pelo caminho real do projeto | Parametro Raw recusado pelo runtime; atalho C:/Users/vinicius.silva/.intranet-ia/CLAUDE.md ausente |  |  |
| LF-20261126T205331-1fbb971e | 2026-11-26T20:53:31+00:00 |  | Intake | ficharios_preflight | 1 | Python indisponivel dentro da sandbox; recuperado fora dela | Runtime retornou acesso ao python.exe negado dentro da sandbox |  |  |
| LF-20261126T205519-c301b772 | 2026-11-26T20:55:19+00:00 |  | Intake | ficharios_publicacao | 1 | CLI recusou renomear nota vinculada externa | CLI: note is a file outside Maestri, so its name is the files; rename the file instead |  |  |
| LF-20261126T205720-4484d92f | 2026-11-26T20:57:20+00:00 |  | Intake | ficharios_limitacao |  | LIMITACAO DE DESIGN: todas as notas externas se chamam MAESTRI-NOTA porque o nome acompanha o arquivo vinculado | CLI nao permite nome independente para notas ancoradas em arquivo externo |  |  |
| LF-20261126T205914-b67b0a52 | 2026-11-26T20:59:14+00:00 |  | Intake | ficharios_bloqueio |  | LIMITACAO: note stack resolve o primeiro homonimo; nota nova continua fora do fichario apesar do retorno de sucesso | Comando por nome atingiu nota 86ahy5zx3 ja arquivada; wdx6zexzd7 nao pertence ao fichario apos comando |  | Canvas persistido: 86ahy5zx3=97b11a1a-3d37-4373-8f35-bf36384cacd0 arquivada; wdx6zexzd7=4cf02a42-8a83-4665-aec0-3fa913cf67ea fora do fichario. CLI nao expoe ess |
