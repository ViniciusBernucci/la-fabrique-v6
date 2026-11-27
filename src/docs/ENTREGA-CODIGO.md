# Entrega de código para homologação pelo operador

Esta distribuição preserva os fontes locais da V6, os scripts PowerShell e Python, as skills, as roles, os prompts, os schemas, os cinco manuais e o apêndice de 170 decisões. Os relatórios de testes anteriores permanecem como evidência histórica. As alterações deste último ciclo foram entregues sem novos testes a pedido do operador.

## Compilar e instalar

No PowerShell 7, na raiz extraída dos fontes:

```powershell
go build -o bin/lf.exe ./cmd/lf
.\installer\Install-LaFabrique.ps1 -PythonExecutable (Get-Command python).Source
```

Se Python não estiver no PATH, passe o caminho absoluto de seu executável. Consulte os cinco volumes em `docs` para configuração e operação do projeto.

## Rodada de correção de review

Após o parecer `CHANGES_REQUIRED`, o operador pode autorizar a retomada da subtarefa, desde que o parecer corresponda ao commit e à revisão vigentes:

```powershell
lf request-correction --project intranet --issue ID --task ID_SUBTAREFA
lf next-task --project intranet --issue ID --task ID_SUBTAREFA
```

O mecanismo preserva a worktree e os registros anteriores, restringe a retomada a uma subtarefa concluída e limita as solicitações a três por Issue. O resultado entra novamente na verificação de commit e suítes antes de novo review. A recuperação também reconhece resultados persistidos de review.

## Limites atuais

O ciclo de correção é acionado pelo operador. O isolamento integrado da Intranet e do SQL Server, a coordenação completa do canvas, a publicação GitHub e a limpeza após merge permanecem pendentes de implementação integral. O código inclui o protocolo de integração local e evidência de teste do MySQL isolado. Não configure o Orca legado com o backend principal como destino de testes de escrita. Nenhuma aprovação de release é inferida da existência dos arquivos.
