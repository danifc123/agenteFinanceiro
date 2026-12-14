# Spec Delta

## Purpose

Dá ao Finance Control aparência e comportamento de aplicativo no celular, instalável na tela inicial do iPhone.

## ADDED Requirements

### Requirement: Navegação de aplicativo no celular
Em telas de até 899 px, o sistema SHALL mostrar uma barra de abas fixa embaixo com no máximo 5 destinos, cada um com ícone e rótulo, destacando o atual. Destinos secundários SHALL ficar na tela "Mais". Em telas maiores, SHALL mostrar a barra lateral.

#### Scenario: Navegar pelas abas
- **GIVEN** o usuário logado em tela de 375 px
- **WHEN** ele toca em "Despesas"
- **THEN** a tela de despesas abre e a aba "Despesas" fica destacada

#### Scenario: Destinos secundários
- **GIVEN** o usuário em tela de 375 px
- **WHEN** ele abre "Mais"
- **THEN** vê assistente, assistente de IA, planos de investimento, minha conta, tema e sair

#### Scenario: Conteúdo não fica sob a barra
- **GIVEN** uma lista longa
- **WHEN** o usuário rola até o fim
- **THEN** o último item aparece inteiro acima da barra e da área segura do iPhone

### Requirement: Alvos de toque e acessibilidade
Todo controle interativo SHALL ter ao menos 44×44 px de área de toque, foco visível por teclado e nome acessível; o movimento SHALL ser reduzido quando o sistema pedir (`prefers-reduced-motion`); o texto SHALL ter contraste mínimo de 4,5:1 nos dois temas.

#### Scenario: Movimento reduzido
- **GIVEN** o sistema com "reduzir movimento"
- **WHEN** uma tela abre
- **THEN** não há animações de entrada

### Requirement: Instalação como aplicativo
O sistema SHALL expor manifest e ícones (180, 192 e 512 px, inclusive máscara) e as meta tags do iOS, para ser adicionado à tela inicial e abrir em tela cheia, sem a barra do navegador, respeitando as áreas seguras.

#### Scenario: Adicionar à tela inicial
- **GIVEN** o app aberto no Safari do iPhone
- **WHEN** o usuário escolhe "Adicionar à Tela de Início"
- **THEN** o ícone do Finance Control aparece e abre o app em tela cheia

### Requirement: Valores em reais
O sistema SHALL mostrar valores monetários como `R$ 1.234,56`.

#### Scenario: Formato brasileiro
- **GIVEN** uma despesa de 4203,2
- **WHEN** ela aparece em qualquer tela
- **THEN** o valor é exibido como `R$ 4.203,20`
