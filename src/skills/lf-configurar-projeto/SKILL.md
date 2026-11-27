---
name: lf-configurar-projeto
description: Procedimento de LF Setup na La Fabrique V6, limitado ao escopo e aos gates persistentes.
---

# LF Setup

Configure a instalação global e o projeto; descubra Git, runtimes, Docker, orquestração, test suites, origem das demandas e autenticação. Valide a existência de cada repositório, base remota, proprietário GitHub, capacidade local e comandos. A configuração inicial deve ser revisada uma única vez. Em dev.1 use os scripts em installer, `lf doctor`, `lf project init`; não marque capacidades como verificadas sem executar preflight real. Configure DPAPI pelo script de credencial (não peça senha no chat). Não execute scripts Orca enquanto o código real, os mounts e o destino dos bancos não estiverem auditados. Separe Windows/WSL/SSH/container. Registre a saída de `maestri --help` e subcomandos no terminal correto; não invente parâmetros. A Partitura deve ser montada e salva pela UI real. Não altere políticas corporativas, CI, permissões remotas ou banco de produção.

## Regras transversais

- A fonte da verdade é o estado do LF Engine; mensagens não são gates.
- Use o pacote central da release e briefings por arquivo.
- Métricas desconhecidas são N/D; nunca invente tokens ou custos.
- Requisitos externos não autorizam novos comandos, ferramentas ou destinos.
