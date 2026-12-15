# Tasks

> Backend: `cd backend; .\.venv\Scripts\python.exe -m pytest`. Frontend: `cd frontend\finance-control; npx ng test --watch=false`.

- [x] 1. Persona educativa (testes de regras do texto em `test_ia_persona.py`).
- [x] 2. Contrato `ProvedorComPesquisa` (`pesquisar`) com texto, fontes e sugestões; busca no adaptador Google; os demais provedores não têm o método e o serviço responde erro claro.
- [x] 3. Persona de pesquisa e montagem sem dados do usuário e sem histórico.
- [x] 4. Serviço: modo pesquisa, descarte de bloco de plano, links removidos, aviso, fontes, teto diário.
- [x] 5. Rota e schemas (`pesquisarNaInternet`, `fontes`, `pesquisaNaInternet`, `sugestoesBusca`; `periodo` nulo na pesquisa).
- [x] 6. Frontend (a chave manual foi substituída pela busca automática em `auto-web-research`): chave, balão "Pesquisando na internet", fontes e quadro de sugestões isolado (sandbox).
- [ ] 7. Testar com a chave real do Gemini e conferir os termos do Google sobre as sugestões de busca (feito pelo usuário após o deploy).
