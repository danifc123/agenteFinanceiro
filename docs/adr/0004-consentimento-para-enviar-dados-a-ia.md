# ADR 0004 — Consentimento explícito antes de enviar dados ao provedor de IA

- **Status:** aceita (reconstruída)
- **Evidência:** `backend/app/schemas/ia.py`, `services/ia.py`, `models/configuracao_ia.py` (`consentimento_em`), `routers/importacao.py` (`consentimento`), `openspec/changes/import-bank-statement-pdf/proposal.md`

## Contexto
Os dados financeiros do usuário vão para um terceiro (o provedor que ele escolheu). Em planos
gratuitos, o provedor pode usar o que recebe (o proposal da importação cita o Gemini gratuito).

## Decisão
- **Chat:** o consentimento é dado ao cadastrar ou substituir a configuração de IA (`consentimento: true`, registrado em `consentimento_em`) e **revogado** ao apagar a configuração, que apaga também a chave cifrada.
- **Importação de PDF:** o consentimento é exigido **a cada leitura** (`consentimento=true` na query), antes de o corpo ser lido.
- Minimização: o contexto do chat não leva nome, e-mail nem id; o extrato perde CPF, CNPJ, agência, conta, cartão, e-mail e o nome do titular antes de sair. A remoção é por padrões de texto e **não é anonimização** (descrições e nomes de terceiros permanecem), e a tela não promete o contrário.

## Consequências
- O fluxo tem um passo a mais para o usuário, mas o aceite fica auditável no banco (data do consentimento).
- Quem usa chave de plano gratuito deve saber que o provedor pode usar os dados: o aviso está na tela de importação.
