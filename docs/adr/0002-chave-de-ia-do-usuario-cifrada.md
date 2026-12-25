# ADR 0002 — Cada usuário traz a própria chave de IA, cifrada em repouso

- **Status:** aceita (reconstruída; origem em `openspec/changes/add-ai-provider-chat/proposal.md`)
- **Evidência:** `backend/app/ia/criptografia.py`, `ia/fabrica.py`, `ia/ssrf.py`, `ia/cliente_seguro.py`, `services/ia.py`, `models/configuracao_ia.py`, testes `test_ia_chave_em_repouso`, `test_ia_chave_nunca_vaza`

## Contexto
O produto pode ser oferecido a outras pessoas sem que o operador pague por nenhuma chamada de IA.
Isso significa guardar chaves de API de terceiros.

## Decisão
- A chave é do usuário (Google, Anthropic, OpenAI ou provedor genérico no formato OpenAI) e fica **cifrada** com Fernet; `MultiFernet` permite rotação (a primeira chave cifra, todas decifram).
- A API só devolve os 4 últimos caracteres; erros de validação não ecoam o corpo (`hide_input_in_errors`); falhas de provedor descartam a causa porque ela pode conter a chave.
- Todas as chamadas passam por `ClienteSeguro`: HTTPS, **somente IP público** (guarda de SSRF checada a cada chamada, não só no cadastro), sem redirecionamento, sem proxy, resposta de até 2 MiB.
- Sem `IA_CHAVES_CRIPTOGRAFIA` válida, só a IA fica desligada (503); o resto da API sobe normalmente.

## Consequências
- O custo e o limite de uso da IA são do usuário; falhas do provedor chegam como 400/502 com mensagem clara.
- A chave de criptografia vira segredo operacional crítico: perdê-la inutiliza as chaves guardadas.
- O endereço do provedor genérico é entrada do usuário e por isso a guarda de SSRF é obrigatória.
