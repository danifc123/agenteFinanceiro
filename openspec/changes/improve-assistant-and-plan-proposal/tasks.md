# Tasks

> Em cada tarefa de comportamento: escrever o teste primeiro e vê-lo falhar pelo motivo certo. Backend: `cd backend; .\.venv\Scripts\python.exe -m pytest`. Frontend: `cd frontend\finance-control; npx ng test --watch=false`. Linha de base: 727 e 67 testes passando.

## 1. Persona

- [x] 1.1 Testes da persona: contém especialista em finanças e contabilidade, perguntar o que falta antes de propor, decisão e estudo são do usuário, e mantém os limites (sem ativo específico, sem garantia). Atualizar `app/ia/persona.py`; verificar que os testes passam e que os de persona existentes continuam passando.
- [x] 1.2 Acrescentar à persona o formato do bloco `<plano>` (campos, quando usar, taxa hipotética, no máximo um) e que a proposta é só dado, nunca ação.

## 2. Proposta no backend

- [x] 2.1 Extrator e validador (`app/ia/proposta.py`): testes cobrindo bloco válido, sem bloco, JSON inválido, campo ausente ou extra, enum inexistente, prazo 0 e 80, taxa 31, valores negativos, zero e zero, dois blocos e bloco dentro de `<simulacao>`; implementar; verificar que passam.
- [x] 2.2 Integrar ao `AssistenteService.perguntar`: extrair antes da verificação, remover o bloco do texto e do histórico, devolver `propostaPlano` só com resposta verificada, acrescentar o aviso ao descartar; testes de integração com o provedor falso.
- [x] 2.3 Schema: `PropostaPlanoResponse` e campo opcional `proposta_plano` em `RespostaChatResponse` (camelCase); teste do contrato com e sem proposta.
- [x] 2.4 Teste de segurança: bloco `<plano>` na descrição de um lançamento chega neutralizado ao provedor e não gera proposta; conferir que nenhum plano é criado pelo chat.

## 3. Frontend

- [x] 3.1 `chat.service`: tipar `propostaPlano` e adicionar a chamada de criar plano; testes do serviço.
- [x] 3.2 Cartão da proposta no chat (acessível, nos dois temas, 375 px): valores, rótulo da taxa hipotética, Salvar e Descartar, estados de carregando, sucesso e erro, e bloqueio de duplo salvamento; testes do componente.
- [x] 3.3 Conferir visualmente no navegador (claro e escuro, mobile e desktop).

## 4. Fechamento

- [x] 4.1 Suítes completas (backend e frontend), ruff, build de produção; atualizar a contagem de testes no `CLAUDE.md`.
- [x] 4.2 Teste manual de ponta a ponta com um provedor real: conversar, receber proposta, salvar e ver o plano em Planos de investimento.
