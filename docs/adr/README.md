# Decisões de arquitetura (ADR)

> **Origem:** estas ADRs foram **reconstruídas** a partir do código, do `CLAUDE.md`, do `DEPLOY.md` e dos `design.md` / `proposal.md` em `openspec/changes/`.
> O projeto não tinha ADRs escritas; cada registro cita as evidências. Onde o repositório não decide, o texto diz "a definir".

| # | Decisão | Status |
|:-:|---|---|
| 0001 | [Camadas router → service → repository → model](0001-camadas-router-service-repository-model.md) | aceita |
| 0002 | [Chave de IA do próprio usuário, cifrada em repouso](0002-chave-de-ia-do-usuario-cifrada.md) | aceita |
| 0003 | [Verificação de valores em R$ com falha fechada](0003-verificacao-de-valores-falha-fechada.md) | aceita |
| 0004 | [Consentimento antes de enviar dados à IA](0004-consentimento-para-enviar-dados-a-ia.md) | aceita |
| 0005 | [Pesquisa na internet decidida pela IA, controlada pelo servidor](0005-pesquisa-na-internet-decidida-pela-ia.md) | aceita |
| 0006 | [PDF como corpo cru, prévia sem estado, confirmação atômica](0006-pdf-como-corpo-cru-e-previa-sem-estado.md) | na `main`, não validada com dado real |
| 0007 | [Limitadores de uso em memória, por processo](0007-limitadores-de-uso-em-memoria.md) | aceita, com limitação |
| 0008 | [Migrations e seeds aplicados na subida da API](0008-migrations-aplicadas-na-subida.md) | aceita |
