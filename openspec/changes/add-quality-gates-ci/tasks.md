# Tasks (aguardando aprovação)

> Ordem importa: o snapshot do contrato é gerado antes de mexer em qualquer outra coisa.

- [x] 1. Gerar `tests/contract/openapi.json` a partir da `main` atual e o teste que o compara; documentar o comando de atualização. Conferir: 26 caminhos, 44 operações.
- [x] 2. Rodar `ruff format` em `backend/app/repositories/financeiro.py`; o `git diff` deve conter só formatação.
- [x] 3. Escolher a ferramenta do lock confirmando na documentação atual; gerar o lock no Linux; ajustar o `Dockerfile` (`pip install` do lock + `pip install --no-deps .`).
- [x] 4. Construir a imagem localmente e conferir que sobe e que `/health` responde.
- [x] 5. Criar `.github/workflows/ci.yml` (jobs `backend` em 3.12 e 3.13, `frontend`, verificação do lock, `docker build` sem publicar).
- [x] 6. Se o Python 3.12 falhar por causa do código, decidir com o dono entre corrigir e subir o piso.
- [ ] 7. Provar o CI com três PRs de teste descartáveis: formato errado (falha), mudança de campo da API (falha) e PR limpo (passa). Fechar os de teste sem merge.
- [x] 8. Atualizar `backend/README.md` com os comandos locais de cada verificação.
- [ ] 9. Dono: ativar a proteção de branch exigindo os jobs verdes em `main` e `dev` (configuração no GitHub).

> Nota (2026-12-20): 4 verificado até importar o app na imagem (26 rotas); o /health real depende de um banco e fica para o primeiro deploy. 6: Python 3.12 passou nos 1010 testes, o piso 3.12 foi mantido. 5: o workflow ainda não rodou no GitHub.
