# La Fabrique 6.0.0-dev.1 — notas da entrega

## Estado da release

**DESENVOLVIMENTO INCOMPLETO / OFFLINE.** Não satisfaz a Definition of Done V6-160. Não rotular como V6.0.0 estável ou RC integral. As 170 decisões permanecem como especificação. O usuário aprovou o escopo integral; a entrega atual não o reduz como decisão de produto, mas registra o recorte que foi efetivamente implementado nesta sessão.

## Implementado

- Núcleo Go, SQLite transacional via ponte Python sem dependência externa, CLI e executável Windows cross-compiled.
- Adaptadores read-only ClickUp/Jira, contrato, estado, fila de planejamento, reservas de subtarefa/role/recurso, validação de revisão e DAG.
- Worktrees Git locais, verificação de base, diff e commit, executor de testes, logs sanitizados, qualidade local e recuperação conservadora.
- Observer de consulta, backup SQLite, notas e benchmark básicos, scripts de instalação/onboarding/credenciais/diagnóstico.
- Oito roles, onze skills, dez prompts, blueprint visual, cinco manuais e apêndice com matriz de 170 decisões.

## Pendências críticas

1. Scheduler autônomo integral, despacho automático FE/BE, renovação/isolamento de sessão, integração nativa Maestri, Fichários e Partitura real.
2. Orca/Docker/processos, cache de dependências, portas, saúde, isolamento de banco, autenticação no browser e integração Playwright/Chrome MCP.
3. Review automático, correções, testes integrados, integração final de branches, criação/atualização de Draft PR, publicação segura por SHA.
4. Observer com confirmação remota de merge, arquivamento, limpeza, retenção e manutenção completas.
5. Telemetria real de assinaturas e quotas, indicadores agregados, fallback de modelos e benchmark completo.
6. Instalação Windows e autenticações reais, piloto Intranet com isolamento comprovado, segurança independente do motor e testes adicionais.

## Decisões técnicas desta entrega

- Python stdlib como ponte SQLite: download do driver Go indisponível no ambiente. Não é driver SQLite embutido. Avaliar substituição posteriormente.
- JSON em vez de YAML para configuração/contrato sem parser externo.
- Estado e dados operacionais fora do produto; `live_enabled` falso por padrão. Sem publicação ou exclusão implementadas, por segurança. Não há CI no Git.
- Windows DPAPI protege credenciais de login recuperáveis, não hash; consumo automático ainda pendente.
- Sem migração V5 e sem projeto Lab independente. Testes usam diretórios e repositórios temporários descartáveis.
- A documentação do Orca está disponível; scripts reais atuais e lf-pacote 1.0.0 não foram fornecidos. Nenhuma operação real no seu Windows, Maestri, ClickUp, Jira, GitHub ou banco foi executada.
