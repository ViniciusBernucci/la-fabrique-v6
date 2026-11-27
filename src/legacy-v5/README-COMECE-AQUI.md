# Le Fabrique — Kit completo Maestri V5

Kit de implantação para **criar do zero** um canvas da Le Fabrique no Maestri, reaproveitando e adaptando as seis skills originais do usuário, com entrada automática ClickUp, Fichários, agentes, revisões, PR, logs e benchmark.

## O que está pronto

- **11 skills ativas** em `skills/ativas/`: as seis skills originais adaptadas ao Maestri e cinco complementares (`clickup-checklist-maestri`, `lf-validar-intake`, `lf-publicar-ficharios`, `lf-observabilidade`, `lf-benchmark`). **Nenhum arquivo ativo de skill menciona o serviço anterior.**
- `historico/skills-originais-preservadas/` preserva cópias originais para rastreabilidade. **Não instale a pasta de backup nos agentes**; ela contém terminologia legada.
- **11 roles** completos em `roles/`; **12 prompts** completos em `prompts/`.
- Cinco scripts operacionais: ClickUp/PRD, ACK, registro de Notas, telemetria, wrapper de comandos não interativos.
- Guia detalhado `GUIA-DE-CONSTRUCAO-DO-ZERO.md`, com 16 etapas (0–15) e tabela explícita de 16 conexões do canvas.
- `config/GITIGNORE-SUGERIDO.txt` protege arquivos operacionais que não devem ser versionados por padrão.

## Instalação

1. **Pause** rotinas antigas no Maestri.
2. Extraia este ZIP e abra PowerShell na pasta extraída.
3. Rode `./INSTALAR-V5.ps1 -Repo 'C:\Dev\SEU-REPOSITORIO'` após verificar o script; o instalador faz backup dos arquivos substituídos.
4. Abra o guia e siga as etapas 0–15 para criar novo Workspace, Roles, Prompts, terminais, Fichários e conexões.
5. Configure `CLICKUP_TEAM_ID=90132843215` e o token ClickUp no ambiente **sem colocar credenciais nos Prompts**.
6. Teste o fluxo de ponta a ponta em Issue pequena **antes** de ativar Rotinas recorrentes.

## Limites declarados

- A importação automática de Notas e movimentação de Fichários exige que `maestri note import` e os comandos de organização funcionem na sua versão. Há fallback manual em caso de incompatibilidade; os arquivos `.md` gerados são estáveis e reutilizáveis.
- O ClickUp Get Task não entrega automaticamente todos os Docs anexados nem PDFs externos; PRDs inacessíveis são bloqueios, não conteúdos simulados.
- Métrica de consumo de plano de CLI não comprova custo monetário por tarefa. O benchmark separa dados medidos, estimados e não disponíveis.
- Logs capturados automaticamente cobrem scripts e comandos rodados pelo wrapper; sessões interativas de agentes precisam dos hooks/instruções de instrumentação, pois o Maestri não fornece um custo por chamada universal.
- A operação supervisionada é possível com Maestri; autonomia 24/7 confiável e autorização transacional dependem de infraestrutura adicional. O kit **não finge** que ela já está implementada.
- Não há alterações de epic antigos; conteúdo da fábrica é complementar ao processo aprovado.

## Estrutura central

```
skills/ativas/               # Instalar nos CLIs
historico/skills-originais-preservadas/  # Não instalar; originais de referência
roles/                       # Colar em Configurações -> Agentes -> Responsabilidades
prompts/                     # Colar em Configurações -> Agentes -> Prompts
scripts/                     # Copiar para o repo
notes/                       # Contexto de canvas e política
docs/                        # Matriz de arquitetura e rastreabilidade
GUIA-DE-CONSTRUCAO-DO-ZERO.md
INSTALAR-V5.ps1
```

Comece por [GUIA-DE-CONSTRUCAO-DO-ZERO.md](GUIA-DE-CONSTRUCAO-DO-ZERO.md).
