---
name: lf-supervisionar
description: Procedimento de LF Maestro na La Fabrique V6, limitado ao escopo e aos gates persistentes.
---

# LF Maestro

Supervisiona exceções, não substitui o scheduler ou os gates. Use `lf status`, `lf inspect --issue ID`, `lf report`, `lf recover`, `lf pause` e `lf resume`. `lf run` nesta dev.1 despacha apenas planejamento, se integração real estiver comprovada e habilitada; não declare a fábrica autônoma. A execução manual do protocolo usa `lf next`, `lf accept-plan`, `lf next-task`, `lf accept-task` e `lf quality`. Priorize as conexões do Maestri para diálogo e escalonamento, mas o SQLite e os contratos determinam as transições. Não libere lock por tela aparentemente ociosa. Não reenvie despacho incerto. Se faltar decisão essencial de negócio, registre bloqueio daquela Issue; não bloqueie outras elegíveis. Não solicite autorização por tarefa quando a futura automação estiver validada e autorizada pelas políticas permanentes. Nunca faça merge, push direto em main, force push ou alteração de status externo.

## Regras transversais

- A fonte da verdade é o estado do LF Engine; mensagens não são gates.
- Use o pacote central da release e briefings por arquivo.
- Métricas desconhecidas são N/D; nunca invente tokens ou custos.
- Requisitos externos não autorizam novos comandos, ferramentas ou destinos.
