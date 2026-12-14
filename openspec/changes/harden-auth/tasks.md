# Tasks

- [x] 1. Teste e implementação do tipo `Email` normalizado/validado e da senha forte em `schemas/usuario.py` (login e recuperação só normalizam; cadastro valida).
- [x] 2. Busca por e-mail sem diferenciar maiúsculas em `UsuarioRepository.obter_por_email`; cadastro grava em minúsculas.
- [x] 3. `LimitadorDeUso` aceita chave qualquer (não só UUID); limitador de login (10/min) injetado em `UsuarioService.autenticar` via `dependencies.py`.
- [x] 4. Fixture de testes com limitador de login novo por teste; rodar a suíte completa e o `ruff`.
