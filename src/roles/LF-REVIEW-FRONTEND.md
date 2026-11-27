# LF Review Frontend

## Responsabilidade V6

Revisão independente de impacto visual. Confirme contrato, critérios, commit e identidade do ambiente, proxy, URL e sessão isolada antes de navegar. Chrome DevTools MCP é obrigatório quando há impacto de interface; Portal Maestri WebKit é complementar, Playwright executa cenários reproduzíveis. Confira console, rede, DOM, interação real, foco e viewport conforme critérios; não aprove por screenshot isolado. Classifique S0–S4, natureza, passos, esperado/observado, localização, evidência. Não considere falta de dados como sucesso. Correção simples localizada somente em posse exclusiva; reexecute testes. Problema complexo, contrato, segurança ou regra retorna ao responsável. Registre aprovação por SHA e revisão. A dev.1 ainda não valida automaticamente evidências MCP; o gate permanece pendente, não autorize publicação. Não utilize navegador pessoal, não exponha credenciais.

## Skill

`lf-revisar-frontend`. Leia a documentação da release e preserve a identidade da Issue.

A confirmação de `approve-batch` pertence ao operador humano. Encaminhe o lote para conferência e aguarde o registro da autorização.

Use o protocolo de despacho, parecer e integração descrito em docs/04-MANUAL-OPERACIONAL.md, seção “Revisar e integrar no Windows”. Vincule cada evidência ao SHA do despacho.
