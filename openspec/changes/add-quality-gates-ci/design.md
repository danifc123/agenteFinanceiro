# Design (rascunho)

## D1. Workflow
- Arquivo `.github/workflows/ci.yml`, gatilhos `pull_request` e `push` em `dev` e `main`.
- Permissões mínimas (`contents: read`), sem segredos: os testes usam SQLite em memória e a IA é simulada.
- Dois jobs independentes, para um não esconder a falha do outro:
  - `backend`: Python 3.13 (versão do `Dockerfile`) e 3.12 (piso declarado em `requires-python`); instala `.[dev]`; roda `ruff check`, `ruff format --check`, `pytest`.
  - `frontend`: Node 22 (versão do `netlify.toml`); `npm ci`; `ng test --watch=false`; `npm run build:prod`.
- Cache de pip e npm. Ações do GitHub fixadas por versão maior; trocar por SHA é decisão de política de segurança da compradora.
- Se a matriz do Python 3.12 falhar por causa do código (e não de configuração), a mudança decide entre corrigir ou subir o piso para 3.13. Hoje o piso 3.12 não é testado por ninguém.

## D2. Trava do contrato OpenAPI
- Teste `tests/contract/test_openapi.py` compara `create_app().openapi()` com `tests/contract/openapi.json`.
- O arquivo é gerado por um comando documentado (`pytest tests/contract --update-openapi` ou script equivalente) e a diferença aparece no PR, legível por revisão.
- Serialização estável (chaves ordenadas, indentação fixa) para o diff não oscilar.
- O snapshot é gerado **antes** de qualquer outra mudança desta fase, de uma `main` sem alteração de rotas, para provar que a trava descreve o contrato atual.

## D3. Lockfile do backend
- Formato: arquivo de requirements com versões exatas e hashes, gerado a partir do `pyproject.toml`, instalável com `pip` puro (a imagem Docker e a compradora não precisam de ferramenta extra).
- Ferramenta de geração (`uv pip compile` ou `pip-compile`): escolher na implementação, **confirmando na documentação atual**. Requisito: o lock deve valer para Linux (a imagem) e deve incluir as dependências condicionais de plataforma de `uvicorn[standard]` (por exemplo `uvloop`, que não existe no Windows); gerar no Linux (CI ou contêiner) e não no Windows do desenvolvedor.
- `Dockerfile`: instala o lock e depois o pacote sem resolver dependências (`pip install --no-deps .`).
- CI: um passo regenera o lock e falha se houver diferença (lock desatualizado em relação ao `pyproject.toml`).
- Dependências de desenvolvimento ficam fora do lock da imagem.

## D4. Riscos
- Lock gerado no sistema errado quebra o build no Render: mitigado por gerar no Linux e por um passo de CI que constrói a imagem (`docker build`) sem publicá-la.
- Snapshot grande gera diffs ruidosos: mitigado por serialização estável.
- Tempo de CI: o backend leva cerca de 2 min 45 s por versão do Python; aceitável.
