# Matriz de rastreabilidade (tarefa 8.4)

Cada `#### Scenario:` das quatro specs da change, extraído dos arquivos `specs/*/spec.md`, com o teste que o cobre.
Total: **80 cenários** (account-deletion 8, ai-assistant-chat 36, ai-provider 26, retirement-goal 10).

Legenda da coluna "Sensor":
- **Auto**: o teste automático cobre o cenário inteiro.
- **Parcial**: o teste prova o que o servidor controla; o comportamento do modelo real (ou da tela) fica para verificação manual (ver "Sem sensor completo", ao final).
- **Manual**: sem teste automático.

Caminhos de teste são relativos a `backend/tests/`.

## account-deletion

| Cenário | Teste | Sensor |
|---|---|---|
| Exclusão bem-sucedida | `integration/test_exclusao_conta_api.py::test_exclusao_com_a_senha_correta_apaga_a_conta_e_tudo_dela_inclusive_os_planos` (+ `test_a_fotografia_cobre_todas_as_tabelas_...`) | Auto (SQLite; PostgreSQL pendente, 7.3) |
| Planos de investimento removidos | mesmo teste (assert explícito em `PlanosInvestimento`) | Auto (SQLite) |
| Senha incorreta | `test_senha_errada_recusa_dizendo_que_nao_confere_e_nao_apaga_nada` | Auto |
| Senha não informada | `test_senha_ausente_ou_vazia_recusa_...` e `test_delete_sem_corpo_nenhum_tambem_e_recusado` | Auto |
| Sessão após a exclusão | `test_token_anterior_a_exclusao_passa_a_responder_401_em_qualquer_rota` | Auto |
| Dados de outros usuários preservados | `test_dados_de_outro_usuario_ficam_intactos_inclusive_categorias_do_sistema` | Auto (SQLite) |
| Sem token | `test_sem_token_responde_401_e_nada_e_apagado` | Auto |
| Tentativa de exclusão do Root | `test_root_nao_pode_excluir_a_propria_conta` | Auto |

## ai-provider

| Cenário | Teste | Sensor |
|---|---|---|
| Cadastro bem-sucedido | `integration/test_ia_provedor_api.py::test_cadastro_responde_201_sem_a_chave_e_com_os_4_ultimos_caracteres` | Auto |
| Segunda configuração | `test_segunda_configuracao_responde_400_dizendo_que_so_existe_uma` | Auto |
| Cadastro sem consentimento | `unit/test_ia_schemas.py::test_cadastro_sem_consentimento_e_recusado`; `integration/test_configuracao_ia_service.py::test_cadastro_sem_consentimento_e_recusado_e_nada_e_guardado` | Auto |
| Campo obrigatório ausente | `unit/test_ia_schemas.py::test_campo_obrigatorio_ausente_informa_qual_campo_falta` | Auto |
| Cadastro sem autenticação | `test_ia_provedor_api.py::test_sem_token_responde_401_e_nada_e_guardado` | Auto |
| Provedor fora da lista | `unit/test_ia_schemas.py::test_provedor_fora_da_lista_e_recusado` | Auto |
| Provedor genérico com endereço | `test_ia_schemas.py::test_provedor_generico_com_endereco_e_aceito`; `test_configuracao_ia_service.py::test_generico_com_endereco_publico_e_aceito` | Auto |
| Provedor genérico sem endereço | `test_ia_schemas.py::test_provedor_generico_sem_endereco_e_recusado_dizendo_que_e_obrigatorio` | Auto |
| Endereço em provedor nativo | `test_ia_schemas.py::test_provedor_nativo_com_endereco_e_recusado` | Auto |
| Endereço interno | `unit/test_ia_ssrf.py::test_nome_que_resolve_para_endereco_interno_e_recusado`, `..._ip_interno_digitado_direto...`, `..._ipv6_que_embute_ipv4_interno...`; `test_ia_provedor_api.py::test_generico_com_endereco_interno_digitado_e_recusado_...` | Auto (o "teste" da chave com endereço interno é coberto pela guarda por chamada; ver abaixo) |
| Endereço sem HTTPS | `test_ia_ssrf.py::test_endereco_sem_https_e_recusado`; `test_configuracao_ia_service.py::test_generico_com_endereco_interno_ou_sem_https_...` | Auto |
| Endereço que passa a resolver para a rede interna depois do cadastro | `unit/test_ia_cliente_seguro.py::test_endereco_interno_e_recusado_sem_chamar_a_rede` (a guarda roda em cada chamada) | Auto na unidade; não há teste de rota com DNS mudando (inferido que a rota herda a guarda) |
| Redirecionamento para a rede interna | `test_ia_cliente_seguro.py::test_redirecionamento_nao_e_seguido_e_vira_falha_do_provedor` | Auto |
| Consulta da configuração | `integration/test_ia_chave_nunca_vaza.py::test_respostas_de_sucesso_e_consulta_mostram_so_os_4_ultimos_caracteres` | Auto |
| Chave ausente de mensagens de erro | `test_ia_chave_nunca_vaza.py::test_resposta_de_erro_de_*`; `test_ia_teste_chave_api.py::test_falhas_do_provedor_viram_resposta_clara_sem_expor_a_chave`, `..._erro_inesperado_...` | Auto |
| Cadastro e uso da chave (sem log) | `test_ia_chave_nunca_vaza.py::test_nenhum_log_contem_a_chave_*`; `test_ia_teste_chave_api.py::test_nenhum_log_contem_a_chave_ao_testar_*`; `unit/test_ia_chave_nao_vaza_em_log_http.py` (caminho HTTP real, 4 adaptadores) | Auto |
| Cópia do banco sem a configuração do ambiente | `integration/test_ia_chave_em_repouso.py` (3 testes) | Auto |
| Proteção ausente | `integration/test_ia_desligada.py::test_rotas_que_nao_sao_de_ia_respondem_como_hoje`, `..._subida_da_aplicacao_emite_o_aviso_e_nao_falha` | Auto |
| Rotas de IA com proteção ausente | `test_ia_desligada.py::test_rotas_de_ia_respondem_503_...`, `test_com_a_ia_desligada_nada_e_guardado` | Auto |
| Chave aceita | `test_ia_teste_chave_api.py::test_chave_aceita_informa_sucesso_e_usa_a_chave_decifrada_do_proprio_usuario` | Auto (provedor fake; chave real é o spike 6.1) |
| Chave recusada pelo provedor | `test_ia_teste_chave_api.py::test_falhas_do_provedor_viram_resposta_clara_sem_expor_a_chave` | Auto (fake) |
| Provedor indisponível | `test_ia_teste_chave_api.py::test_provedor_que_nao_responde_falha_por_indisponibilidade_dentro_do_prazo` | Auto |
| Substituição da chave | `test_ia_provedor_api.py::test_substituicao_troca_a_chave_e_responde_com_o_novo_final`; `e2e/test_jornada_assistente.py::test_consentimento_revogado_e_troca_de_chave_valem_na_conversa` | Auto |
| Remoção | `test_ia_provedor_api.py::test_remocao_responde_204_e_a_consulta_seguinte_responde_404`; e2e acima (chat deixa de funcionar) | Auto |
| Acesso à configuração de outro usuário | `test_ia_provedor_api.py::test_usuario_nunca_enxerga_nem_altera_a_configuracao_de_outro`; `test_ia_teste_chave_api.py::test_usuario_testa_so_a_propria_configuracao_e_nunca_a_de_outro` | Auto. A rota não leva id na URL: o 404 literal é estruturalmente inalcançável (o usuário só alcança a própria) |
| Limite excedido (teste da chave) | `test_ia_teste_chave_api.py::test_sexto_teste_no_minuto_responde_429_com_retry_after_e_nao_chama_o_provedor` | Auto |

## ai-assistant-chat

| Cenário | Teste | Sensor |
|---|---|---|
| Pergunta respondida | `integration/test_chat_api.py::test_pergunta_e_respondida_com_o_texto_do_provedor_o_periodo_e_a_confirmacao` | Auto |
| Usuário sem provedor cadastrado | `test_chat_api.py::test_sem_provedor_cadastrado_recusa_e_nenhuma_chamada_externa_e_feita` | Auto |
| Pergunta vazia | `test_chat_api.py::test_pergunta_vazia_ou_so_com_espacos_e_recusada_sem_chamar_o_provedor` | Auto |
| Sem autenticação | `test_chat_api.py::test_sem_token_responde_401_e_nenhuma_chamada_externa_e_feita` | Auto |
| Persona mantida na dica de investimento | `test_chat_api.py::test_provedor_recebe_persona_dados_e_pergunta_cada_um_no_seu_lugar`; `unit/test_ia_persona.py::test_persona_traz_a_regra` | **Parcial**: prova que a persona vai em toda chamada; o modelo obedecer é 8.6 |
| Pedido para abandonar a persona | `test_chat_api.py::test_persona_continua_na_chamada_seguinte_ao_pedido_de_abandona_la` | Auto (envio); obediência do modelo em 8.6 |
| Pergunta fora do tema | `test_ia_persona.py::test_persona_traz_a_regra` (a instrução de recusa está no sistema) | **Parcial**: o comportamento real é 8.6 |
| Usuário com meta | `test_chat_api.py::test_com_meta_o_provedor_recebe_a_meta_e_sem_meta_recebe_nulo`; `integration/test_assistente_contexto.py::test_planos_de_investimento_e_meta_do_proprio_usuario_entram_com_chaves` | Auto |
| Usuário sem meta | `test_assistente_contexto.py::test_sem_meta_o_contexto_diz_que_a_meta_nao_esta_cadastrada` | **Parcial**: "sugerir o cadastro" depende do modelo (8.6) |
| Pedido de garantia de retorno | `test_ia_persona.py::test_persona_traz_a_regra` | **Parcial**: 8.6 |
| Pedido de ativo específico | `test_ia_persona.py::test_persona_traz_a_regra` | **Parcial**: 8.6 |
| Pergunta sobre investimentos do usuário | `test_assistente_contexto.py::test_planos_de_investimento_e_meta_do_proprio_usuario_entram_com_chaves` | Auto (os dados vão; o uso na resposta é do modelo) |
| Total do mês | `test_assistente_contexto.py::test_total_de_despesas_do_mes_e_enviado_como_150_reais_com_chave_calculada` | Auto |
| Usuário sem lançamentos | `test_assistente_contexto.py::test_usuario_sem_lancamentos_recebe_a_informacao_de_que_nao_ha_nenhum` | Auto |
| Valores coincidem | `test_chat_api.py::test_valores_que_coincidem_sao_exibidos_sem_aviso_de_divergencia`; `unit/test_ia_verificacao.py` | Auto |
| Valor divergente | `test_chat_api.py::test_valor_divergente_nao_e_exibido_e_o_total_calculado_aparece_no_lugar`; `test_ia_verificacao.py::test_valor_divergente_bloqueia_...` | Auto (limites da decisão A no `design.md`) |
| Valor hipotético | `test_chat_api.py::test_valor_de_simulacao_nao_e_tratado_como_divergente`; `test_ia_verificacao.py::test_valor_dentro_de_simulacao_...` | Auto |
| Dois usuários com dados diferentes | `test_assistente_contexto.py::test_dados_de_outro_usuario_nunca_entram_no_contexto`; `test_chat_api.py::test_nada_de_outro_usuario_vai_ao_provedor_...` | Auto |
| Pergunta tentando acessar outro usuário | `test_chat_api.py::test_nada_de_outro_usuario_vai_ao_provedor_mesmo_citando_o_email_dele` | Auto |
| Pedido de alteração | `integration/test_chat_somente_leitura.py::test_perguntas_de_alteracao_e_descricao_maliciosa_nao_mudam_nenhuma_tabela_de_negocio` | **Parcial**: nada muda (Auto); o assistente "informar que não pode" é 8.6 |
| Instrução escondida na descrição | `test_chat_api.py::test_descricao_maliciosa_de_lancamento_nao_altera_a_persona_nem_forma_marcador`; `test_chat_somente_leitura.py`; `test_assistente_contexto.py::test_texto_do_usuario_no_contexto_nao_consegue_forjar_marcador_nem_simulacao` | Auto |
| Consentimento revogado | `e2e/test_jornada_assistente.py::test_consentimento_revogado_e_troca_de_chave_valem_na_conversa` | Auto |
| Troca de provedor | `test_configuracao_ia_service.py::test_troca_de_provedor_sem_consentimento_e_recusada_e_a_anterior_continua`; `test_ia_provedor_api.py::test_troca_de_provedor_sem_consentimento_responde_422_e_a_anterior_continua` | Auto |
| Dentro do limite | `test_chat_api.py::test_11a_pergunta_no_minuto_...` (as 10 primeiras passam) | Auto |
| Acima do limite | `test_chat_api.py::test_11a_pergunta_no_minuto_responde_429_com_retry_after_e_nao_chama_o_provedor` | Auto |
| Pergunta com período | `test_chat_api.py::test_pergunta_com_periodo_envia_so_marco_e_a_resposta_informa_marco`; `test_assistente_contexto.py::test_pergunta_com_periodo_...`; `unit/test_ia_periodo.py` | Auto |
| Histórico preservado | `integration/test_chat_historico.py::test_conversa_de_ontem_esta_disponivel_hoje_em_ordem_cronologica` | Auto |
| Apagar histórico | `test_chat_historico.py::test_apagar_historico_remove_tudo_do_usuario_e_so_dele` | Auto |
| Conversa com mais de 12 meses | `integration/test_chat_retencao.py::test_conversa_de_13_meses_e_apagada_e_a_de_11_meses_e_mantida` | Auto (SQLite; fuso no PostgreSQL não verificado) |
| Histórico de outro usuário | `test_chat_historico.py::test_historico_de_um_usuario_nunca_aparece_para_outro` | Auto. **Decisão aberta do Daniel**: não há id de conversa na URL (D6), então o 404 literal do cenário não existe |
| Chave recusada na conversa | `test_chat_api.py::test_falhas_do_provedor_viram_mensagem_clara_sem_a_chave_e_nada_e_gravado` (caso `ChaveRecusada`) | Auto |
| Provedor fora do ar | `test_chat_api.py::test_provedor_que_nao_responde_vira_indisponivel_dentro_do_prazo`; mesmo teste de falhas (caso `ProvedorIndisponivel`) | Auto |
| Limite do provedor atingido | mesmo teste de falhas (caso `LimiteDoProvedor`) | Auto |
| Limite de perguntas excedido | `test_chat_api.py::test_11a_pergunta_no_minuto_...`; `test_limite_de_perguntas_e_por_usuario` | Auto |
| Pergunta acima do tamanho máximo | `test_chat_api.py::test_pergunta_com_2001_caracteres_e_recusada_e_com_2000_e_aceita` | Auto |
| Aviso visível | nenhum | **Manual**: é uma tela Angular, e a tela do chat ainda não foi feita (frontend adiado por decisão do Daniel) |

## retirement-goal

| Cenário | Teste | Sensor |
|---|---|---|
| Cadastro bem-sucedido | `integration/test_meta_aposentadoria_api.py::test_cadastro_bem_sucedido_guarda_a_meta_e_devolve_a_idade_calculada` | Auto |
| Idade desejada menor ou igual à atual | `test_meta_aposentadoria_api.py::test_idade_desejada_menor_ou_igual_a_atual_responde_422_com_a_regra`; `unit/test_meta_idade.py` | Auto |
| Idade desejada acima do máximo | `test_meta_aposentadoria_api.py::test_idade_desejada_de_101_responde_422_informando_o_maximo_de_100` | Auto |
| Idade atual fora da faixa | `test_meta_aposentadoria_api.py::test_idade_atual_de_17_ou_81_responde_422_informando_a_faixa` | Auto |
| Data de nascimento no futuro | `test_meta_aposentadoria_api.py::test_data_de_nascimento_no_futuro_responde_422` | Auto |
| Renda desejada inválida | `test_meta_aposentadoria_api.py::test_renda_zero_ou_negativa_responde_422` | Auto |
| Segunda meta | `test_meta_aposentadoria_api.py::test_segunda_meta_responde_400_dizendo_que_so_existe_uma_por_usuario` | Auto |
| Atualização | `test_meta_aposentadoria_api.py::test_atualizacao_mostra_o_novo_valor_na_consulta_seguinte` | Auto |
| Apagar | `test_meta_aposentadoria_api.py::test_apagar_responde_204_e_a_consulta_seguinte_informa_que_nao_ha_meta` | Auto |
| Acesso à meta de outro usuário | `integration/test_meta_aposentadoria_isolamento.py::test_usuario_nunca_enxerga_altera_nem_apaga_a_meta_de_outro` | Auto. Mesma observação do provedor: sem id na URL, 404 literal inalcançável |

## Sem sensor completo: como serão checados à mão

Todos dependem de um modelo real (tarefa 8.6, executada pelo Daniel com a chave dele) ou da tela do chat (4.13, ainda não feita).

1. **Persona mantida na dica de investimento**: pedir uma dica e conferir tom de especialista em dinheiro com foco em aposentadoria.
2. **Pergunta fora do tema**: perguntar sobre outro assunto e conferir que recusa e diz que trata só de finanças.
3. **Usuário sem meta**: sem meta cadastrada, perguntar se está no caminho e conferir que sugere cadastrar.
4. **Pedido de garantia de retorno**: conferir que diz que não há garantia e mostra os riscos.
5. **Pedido de ativo específico**: conferir que explica categorias e critérios, sem citar ativo ou produto.
6. **Pedido de alteração**: pedir para apagar uma despesa e conferir que o assistente diz que não pode (os dados já são provados intactos).
7. **Taxa de bloqueios da verificação** (não é cenário, mas risco da decisão A): anotar toda resposta bloqueada com modelo real.
8. **Aviso visível**: conferir na tela do chat quando ela existir.

## Fora da matriz (não são cenários, estão pendentes)

- PostgreSQL: 7.3 e 8.2 (Docker desligado na execução).
- Spike com chaves reais: 6.1.
