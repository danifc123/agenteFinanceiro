import { ComponentFixture, TestBed } from '@angular/core/testing';
import { MarkdownComponent } from './markdown.component';

describe('MarkdownComponent', () => {
  let fixture: ComponentFixture<MarkdownComponent>;

  function exibir(texto: string): HTMLElement {
    fixture = TestBed.createComponent(MarkdownComponent);
    fixture.componentRef.setInput('texto', texto);
    fixture.detectChanges();
    return fixture.nativeElement as HTMLElement;
  }

  beforeEach(() => TestBed.configureTestingModule({ imports: [MarkdownComponent] }));

  it('mostra negrito e lista sem os símbolos do markdown', () => {
    const el = exibir('**Reserva de emergência**\n\n- Tesouro Selic\n- CDB com liquidez');

    expect(el.querySelector('strong')?.textContent).toBe('Reserva de emergência');
    expect(Array.from(el.querySelectorAll('li')).map((li) => li.textContent?.trim())).toEqual([
      'Tesouro Selic',
      'CDB com liquidez',
    ]);
    expect(el.textContent).not.toContain('**');
  });

  it('lista numerada vira ol e sublista fica dentro do item', () => {
    const el = exibir('1. Primeiro\n   - detalhe\n2. Segundo');

    expect(el.querySelectorAll('ol > li')).toHaveLength(2);
    expect(el.querySelector('ol > li > ul > li')?.textContent?.trim()).toBe('detalhe');
  });

  it('títulos viram h3 a h5, abaixo do h1 da página', () => {
    const el = exibir('# A\n## B\n### C');

    expect(el.querySelector('h3')?.textContent).toBe('A');
    expect(el.querySelector('h4')?.textContent).toBe('B');
    expect(el.querySelector('h5')?.textContent).toBe('C');
    expect(el.querySelector('h1, h2')).toBeNull();
  });

  it('tabela tem cabeçalho e linhas', () => {
    const el = exibir('| Tipo | Risco |\n|---|---|\n| CDB | baixo |\n| Ações | alto |');

    expect(Array.from(el.querySelectorAll('th')).map((c) => c.textContent?.trim())).toEqual(['Tipo', 'Risco']);
    expect(el.querySelectorAll('tbody tr')).toHaveLength(2);
    expect(el.querySelector('.tabela-rolagem')?.getAttribute('tabindex')).toBe('0');
  });

  it('citação e bloco de código', () => {
    const el = exibir('> atenção\n\n```\nx = 1 < 2\n```');

    expect(el.querySelector('blockquote')?.textContent).toContain('atenção');
    expect(el.querySelector('pre code')?.textContent).toBe('x = 1 < 2');
  });

  it('link http abre em nova aba sem expor a página de origem', () => {
    const a = exibir('[Banco Central](https://www.bcb.gov.br/)').querySelector('a');

    expect(a?.getAttribute('href')).toBe('https://www.bcb.gov.br/');
    expect(a?.getAttribute('target')).toBe('_blank');
    expect(a?.getAttribute('rel')).toBe('noopener noreferrer nofollow');
  });

  it('link javascript: não vira link', () => {
    const el = exibir('[clique](javascript:alert(1))');

    expect(el.querySelector('a')).toBeNull();
    expect(el.textContent).toContain('clique');
  });

  it('HTML bruto aparece como texto e nenhum elemento é criado', () => {
    const el = exibir('<script>alert(1)</script> e <img src=x onerror=alert(1)>');

    expect(el.querySelector('script')).toBeNull();
    expect(el.querySelector('img')).toBeNull();
    expect(el.textContent).toContain('<script>alert(1)</script>');
    expect(el.textContent).toContain('<img src=x onerror=alert(1)>');
  });

  it('imagem em markdown não cria img e só mostra o texto alternativo', () => {
    const el = exibir('![gráfico](https://evil.example/p.png?d=segredo)');

    expect(el.querySelector('img')).toBeNull();
    expect(el.textContent).toContain('gráfico');
    expect(el.textContent).not.toContain('evil.example');
  });

  it('marcação quebrada não gera erro nem perde texto', () => {
    const el = exibir('**sem fechar e [link (quebrado');

    expect(el.textContent).toContain('**sem fechar e [link (quebrado');
  });

  it('atualiza quando o texto muda', () => {
    const el = exibir('um');
    fixture.componentRef.setInput('texto', '**dois**');
    fixture.detectChanges();

    expect(el.querySelector('strong')?.textContent).toBe('dois');
  });
});
