# Proposal

## Why

O assistente de IA hoje só responde perguntas: quem quer um plano de investimento precisa conversar com ele e depois refazer tudo na tela de Investir. Além disso, a persona atual é genérica (gestão do dinheiro e investimentos) e não cobre contabilidade nem conduz a conversa para descobrir objetivos, prazo, aporte e perfil.

O objetivo é que o usuário converse sobre os objetivos dele e receba uma **proposta de plano** pronta, que ele revisa e só então salva. O usuário continua sendo quem decide e quem estuda; o assistente educa e organiza.

## What Changes

- **Persona melhorada**: especialista em finanças pessoais e contabilidade, didático, que pergunta o que falta (objetivo, valor inicial, aporte, prazo, perfil de risco) antes de propor, compara cenários e explica riscos. Mantém os limites atuais: não indica ativo ou produto específico e não promete nem garante rentabilidade.
- **Proposta de plano**: quando já tem as informações, o assistente pode anexar à resposta uma proposta estruturada (nome, objetivo, perfil de risco, prazo, valor inicial, aporte mensal e taxa anual hipotética). O servidor valida a proposta e a devolve à parte do texto. A tela do chat mostra um cartão com os valores e dois botões: **Salvar plano** e **Descartar**.
- **Salvar é ação do usuário**: o plano só é criado quando o usuário clica em Salvar, pelo endpoint que já existe (`POST /api/planos-investimento`). O assistente continua sem poder criar, alterar ou apagar dados.

**Não inclui** (ficam para outras mudanças):
- Panorama de mercado com busca na internet (fase 3).
- Ativos ou produtos específicos, rankings de "melhores investimentos" e qualquer promessa de retorno.
- Edição de plano salvo, ou o assistente criando plano sem confirmação.
- Guardar a proposta no histórico: só o texto da conversa é guardado.
