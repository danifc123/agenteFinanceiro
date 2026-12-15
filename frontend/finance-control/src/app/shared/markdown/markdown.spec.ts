import { describe, expect, it } from 'vitest';
import { analisarMarkdown, analisarTrechos, Bloco } from './markdown';

const txt = (texto: string) => ({ texto });

describe('analisarTrechos (inline)', () => {
  it('mantém texto simples', () => {
    expect(analisarTrechos('Olá mundo')).toEqual([txt('Olá mundo')]);
  });

  it('negrito com ** e itálico com * ou _', () => {
    expect(analisarTrechos('a **b** c')).toEqual([txt('a '), { texto: 'b', negrito: true }, txt(' c')]);
    expect(analisarTrechos('*i*')).toEqual([{ texto: 'i', italico: true }]);
    expect(analisarTrechos('_i_')).toEqual([{ texto: 'i', italico: true }]);
  });

  it('não confunde snake_case com itálico', () => {
    expect(analisarTrechos('taxa_anual_fixa')).toEqual([txt('taxa_anual_fixa')]);
  });

  it('código em linha', () => {
    expect(analisarTrechos('use `Selic` aqui')).toEqual([
      txt('use '),
      { texto: 'Selic', codigo: true },
      txt(' aqui'),
    ]);
  });

  it('combina negrito e itálico aninhados', () => {
    expect(analisarTrechos('**a *b* c**')).toEqual([
      { texto: 'a ', negrito: true },
      { texto: 'b', negrito: true, italico: true },
      { texto: ' c', negrito: true },
    ]);
  });

  it('link http e https viram link', () => {
    expect(analisarTrechos('[site](https://exemplo.com/a?b=1)')).toEqual([
      { texto: 'site', href: 'https://exemplo.com/a?b=1' },
    ]);
    expect(analisarTrechos('[s](http://exemplo.com)')).toEqual([{ texto: 's', href: 'http://exemplo.com' }]);
  });

  it('link com esquema perigoso vira só texto, sem href', () => {
    for (const alvo of ['javascript:alert(1)', 'data:text/html,x', 'vbscript:x', 'file:///c:/x']) {
      const trechos = analisarTrechos(`[clique](${alvo})`);
      expect(trechos.every((t) => t.href === undefined)).toBe(true);
      expect(trechos.map((t) => t.texto).join('')).toContain('clique');
    }
  });

  it('imagem não é carregada: só o texto alternativo aparece', () => {
    const trechos = analisarTrechos('![gráfico](https://evil.com/p.png?d=segredo)');
    expect(trechos.every((t) => t.href === undefined)).toBe(true);
    expect(trechos.map((t) => t.texto).join('')).toBe('gráfico');
  });

  it('HTML bruto continua como texto literal', () => {
    const trechos = analisarTrechos('<img src=x onerror=alert(1)> e <script>x</script>');
    expect(trechos.map((t) => t.texto).join('')).toBe('<img src=x onerror=alert(1)> e <script>x</script>');
  });

  it('marcação sem fechar fica literal e não perde conteúdo', () => {
    expect(analisarTrechos('**sem fechar')).toEqual([txt('**sem fechar')]);
    expect(analisarTrechos('um `código aberto')).toEqual([txt('um `código aberto')]);
    expect(analisarTrechos('[texto](https://x.com')).toEqual([txt('[texto](https://x.com')]);
  });

  it('barra invertida escapa o caractere', () => {
    expect(analisarTrechos('\\*não\\*')).toEqual([txt('*não*')]);
  });

  it('asterisco usado como multiplicação não vira itálico', () => {
    expect(analisarTrechos('2 * 3 * 4')).toEqual([txt('2 * 3 * 4')]);
  });
});

describe('analisarMarkdown (blocos)', () => {
  it('texto vazio não gera blocos', () => {
    expect(analisarMarkdown('')).toEqual([]);
    expect(analisarMarkdown('  \n\n ')).toEqual([]);
  });

  it('separa parágrafos por linha em branco e mantém quebra simples', () => {
    const blocos = analisarMarkdown('linha 1\nlinha 2\n\nsegundo');

    expect(blocos).toEqual([
      { tipo: 'paragrafo', trechos: [txt('linha 1\nlinha 2')] },
      { tipo: 'paragrafo', trechos: [txt('segundo')] },
    ]);
  });

  it('aceita fim de linha do Windows', () => {
    expect(analisarMarkdown('a\r\n\r\nb')).toHaveLength(2);
  });

  it('títulos de 1 a 6 # viram níveis 1 a 3', () => {
    const blocos = analisarMarkdown('# A\n## B\n### C\n#### D\n###### E');

    expect(blocos.map((b) => (b.tipo === 'titulo' ? b.nivel : 0))).toEqual([1, 2, 3, 3, 3]);
  });

  it('# sem espaço não é título', () => {
    expect(analisarMarkdown('#semespaco')[0].tipo).toBe('paragrafo');
  });

  it('lista com marcadores - * e +', () => {
    for (const marca of ['-', '*', '+']) {
      const [lista] = analisarMarkdown(`${marca} um\n${marca} dois`);
      expect(lista.tipo).toBe('lista');
      if (lista.tipo === 'lista') {
        expect(lista.ordenada).toBe(false);
        expect(lista.itens.map((i) => i.trechos[0].texto)).toEqual(['um', 'dois']);
      }
    }
  });

  it('lista ordenada com 1. e 1)', () => {
    const [a] = analisarMarkdown('1. um\n2. dois');
    const [b] = analisarMarkdown('1) um\n2) dois');

    expect(a.tipo === 'lista' && a.ordenada).toBe(true);
    expect(b.tipo === 'lista' && b.ordenada).toBe(true);
  });

  it('sublistas por indentação', () => {
    const [lista] = analisarMarkdown('- a\n  - b\n  - c\n- d');

    if (lista.tipo !== 'lista') throw new Error('esperava lista');
    expect(lista.itens).toHaveLength(2);
    expect(lista.itens[0].sub?.itens.map((i) => i.trechos[0].texto)).toEqual(['b', 'c']);
    expect(lista.itens[1].sub).toBeNull();
  });

  it('linha de continuação entra no item anterior', () => {
    const [lista] = analisarMarkdown('- primeiro item\n  continua aqui\n- segundo');

    if (lista.tipo !== 'lista') throw new Error('esperava lista');
    expect(lista.itens[0].trechos.map((t) => t.texto).join('')).toBe('primeiro item continua aqui');
  });

  it('negrito dentro de item de lista', () => {
    const [lista] = analisarMarkdown('- **Tesouro Selic**: baixo risco');

    if (lista.tipo !== 'lista') throw new Error('esperava lista');
    expect(lista.itens[0].trechos[0]).toEqual({ texto: 'Tesouro Selic', negrito: true });
  });

  it('citação', () => {
    const [bloco] = analisarMarkdown('> atenção\n> importante');

    expect(bloco.tipo).toBe('citacao');
  });

  it('bloco de código com cerca', () => {
    const [bloco] = analisarMarkdown('```\nx = 1\n<b>y</b>\n```');

    expect(bloco).toEqual({ tipo: 'codigo', texto: 'x = 1\n<b>y</b>' });
  });

  it('cerca de código sem fechar mostra o que veio', () => {
    const [bloco] = analisarMarkdown('```\nsem fim');

    expect(bloco).toEqual({ tipo: 'codigo', texto: 'sem fim' });
  });

  it('divisor', () => {
    expect(analisarMarkdown('---')).toEqual([{ tipo: 'divisor' }]);
  });

  it('tabela com cabeçalho e linhas, inclusive inline dentro das células', () => {
    const [tabela] = analisarMarkdown('| Tipo | Risco |\n|---|:---:|\n| CDB | **baixo** |\n| Ações | alto |');

    if (tabela.tipo !== 'tabela') throw new Error('esperava tabela');
    expect(tabela.cabecalho.map((c) => c[0].texto)).toEqual(['Tipo', 'Risco']);
    expect(tabela.linhas).toHaveLength(2);
    expect(tabela.linhas[0][1][0]).toEqual({ texto: 'baixo', negrito: true });
  });

  it('linha de tabela com menos células é completada', () => {
    const [tabela] = analisarMarkdown('| a | b | c |\n|---|---|---|\n| 1 | 2 |');

    if (tabela.tipo !== 'tabela') throw new Error('esperava tabela');
    expect(tabela.linhas[0]).toHaveLength(3);
  });

  it('barras sem linha separadora não formam tabela', () => {
    const blocos: Bloco[] = analisarMarkdown('| a | b |\n| 1 | 2 |');

    expect(blocos.every((b) => b.tipo === 'paragrafo')).toBe(true);
  });

  it('mistura de blocos mantém a ordem', () => {
    const blocos = analisarMarkdown('# T\n\ntexto\n\n- a\n- b\n\n> q');

    expect(blocos.map((b) => b.tipo)).toEqual(['titulo', 'paragrafo', 'lista', 'citacao']);
  });

  it('entrada muito grande e malformada termina sem erro', () => {
    const lixo = '**'.repeat(5000) + '[' .repeat(2000) + '|'.repeat(2000);

    expect(() => analisarMarkdown(lixo)).not.toThrow();
  });
});
